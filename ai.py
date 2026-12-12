# Import ollama, the library that lets Python talk to the model running on your computer
import ollama
# Import pydantic tools: BaseModel defines the shape of data, Field adds rules to it
from pydantic import BaseModel, Field

# The name of the local model to use (later you can try "qwen3:8b" and compare the quizzes)
MODEL_NAME = "llama3.1:8b"
# How many questions we ask the AI to write for each quiz
NUM_QUESTIONS = 5
# The fewest verified questions we accept; below this we throw the quiz away and try again
MIN_GOOD_QUESTIONS = 4
# How many times we try again if the model gives us broken output
MAX_ATTEMPTS = 3


# A custom error type so app.py can catch quiz problems and show a friendly message
class QuizError(Exception):
    # "pass" means the class needs no extra code; it exists just to have its own name
    pass


# Describe what ONE question must look like
class Question(BaseModel):
    # The question text itself
    question: str
    # Exactly 4 answer choices (min_length and max_length enforce that)
    choices: list[str] = Field(min_length=4, max_length=4)
    # One sentence of reasoning; it comes BEFORE answer_index so the model thinks first and answers second
    explanation: str
    # Which choice is correct, as a position from 0 to 3 (ge = greater or equal, le = less or equal)
    answer_index: int = Field(ge=0, le=3)
    # A short topic label that we use to find the student's weak areas
    topic: str


# Describe the whole quiz: a list of questions
class Quiz(BaseModel):
    # The list of Question objects
    questions: list[Question]


# Describe the reply we expect when the model answers a question as a test (just one number)
class AnswerCheck(BaseModel):
    # The position of the choice the model thinks is correct
    answer_index: int = Field(ge=0, le=3)


# Build the instructions we send to the model; extra_warning is added on retries
def build_prompt(notes, exam, extra_warning=""):
    # Join the lines below into one string, where each line is one instruction
    return (
        f"{extra_warning}"  # Empty on the first try, a stricter reminder on retries
        f"You are an {exam} tutor. Write a {NUM_QUESTIONS}-question multiple-choice practice quiz.\n"  # The task
        "Rules:\n"  # Start of the rules list
        "- Base every question ONLY on the student's notes below.\n"  # Stops the model from inventing facts
        "- Each question has exactly 4 choices. Exactly 1 is correct and the other 3 must be clearly wrong.\n"  # Enforces the format
        "- Never write a question where two choices could both be correct.\n"  # Prevents ambiguous questions
        "- explanation is one sentence saying why the correct choice is right. Write it before answer_index.\n"  # Makes the model reason first
        "- answer_index is the position of the correct choice: 0, 1, 2, or 3.\n"  # Explains the answer field
        "- topic is a short label (2 to 5 words) for what the question tests.\n"  # Explains the topic field
        "- Write in the style of real AP exam questions.\n"  # Sets the difficulty and tone
        f"\nStudent's notes:\n{notes}"  # Finally, include the notes the student pasted
    )


# Ask the model to answer one question as a test, WITHOUT showing it our answer key; returns its chosen position
def verify_question(question, exam):
    # Turn the choices into numbered lines like "0: first choice"
    choice_lines = "\n".join(f"{i}: {c}" for i, c in enumerate(question.choices))
    # Build a short prompt that contains only the question and choices
    prompt = (
        f"Answer this {exam} multiple-choice question. Pick the single best answer.\n"  # The task
        f"Question: {question.question}\n"  # The question text
        f"Choices:\n{choice_lines}\n"  # The numbered choices
        "Reply with the number of the correct choice."  # Tell it what to return
    )
    # Send the prompt to the model; temperature 0 makes it as consistent and careful as possible
    response = ollama.chat(
        model=MODEL_NAME,  # Which model to use
        messages=[{"role": "user", "content": prompt}],  # Our prompt as a chat message
        format=AnswerCheck.model_json_schema(),  # Force the reply to be JSON with an answer_index
        options={"temperature": 0},  # No randomness for the check
    )
    # Validate the reply and return just the number the model chose
    return AnswerCheck.model_validate_json(response["message"]["content"]).answer_index


# The main function: takes notes and an exam name, returns a validated and verified Quiz object
def generate_quiz(notes, exam):
    # Loop once per attempt (attempt counts 0, 1, 2)
    for attempt in range(MAX_ATTEMPTS):
        # On the first attempt add nothing; on retries add a stricter reminder
        warning = "" if attempt == 0 else "Your previous answer was invalid. Follow the format exactly.\n"
        # "try" runs risky code; if an error happens, the "except" blocks below handle it
        try:
            # Send the prompt to the local model and wait for its reply
            response = ollama.chat(
                model=MODEL_NAME,  # Which model to use
                messages=[{"role": "user", "content": build_prompt(notes, exam, warning)}],  # Our prompt as a chat message
                format=Quiz.model_json_schema(),  # Force the model to reply as JSON matching our Quiz shape
                options={"temperature": 0.3},  # Low temperature = more focused, less random answers
            )
            # Check the reply against our rules; this raises an error if anything is wrong or missing
            quiz = Quiz.model_validate_json(response["message"]["content"])
            # Make sure the model wrote the number of questions we asked for
            if len(quiz.questions) != NUM_QUESTIONS:
                # Raise an error so the retry logic below treats this as a failed attempt
                raise ValueError(f"Expected {NUM_QUESTIONS} questions but got {len(quiz.questions)}")
            # Start a list for the questions that pass the verification check
            good_questions = []
            # Check every question one at a time
            for q in quiz.questions:
                # Ask the model to answer this question without seeing our key
                checked_answer = verify_question(q, exam)
                # If its independent answer matches our key, keep the question
                if checked_answer == q.answer_index:
                    # Add the question to the verified list
                    good_questions.append(q)
                # Otherwise the key and the check disagree, so the question is probably broken
                else:
                    # Print to the terminal so you can see which questions got thrown out
                    print(f"Dropped a question (key said {q.answer_index}, check said {checked_answer}): {q.question}")
            # If too many questions were dropped, treat this attempt as failed so we retry
            if len(good_questions) < MIN_GOOD_QUESTIONS:
                # Raise an error so the retry logic below handles it
                raise ValueError(f"Only {len(good_questions)} questions passed verification")
            # Everything checked out, so hand back a quiz containing only the verified questions
            return Quiz(questions=good_questions)
        # This error means Ollama isn't running at all, so retrying won't help
        except ConnectionError:
            # Stop immediately and tell the user what to do
            raise QuizError("Can't reach Ollama. Make sure it's running (check the system tray).")
        # This error means Ollama answered but something was wrong (for example, the model isn't downloaded)
        except ollama.ResponseError as e:
            # Stop immediately, because retrying won't fix it
            raise QuizError(f"Ollama error: {e}. Did you run 'ollama pull {MODEL_NAME}'?")
        # ValueError also covers pydantic's ValidationError, which means the reply was broken or didn't match our rules
        except ValueError as e:
            # Print to the terminal so YOU can see what went wrong while developing
            print(f"Attempt {attempt + 1} failed: {e}")
    # If the loop finishes, every attempt failed, so tell the user to try again
    raise QuizError("The AI couldn't produce a valid quiz this time. Please try again.")


# Ask the AI for a short study plan based on the questions the student missed; returns text, or None if something goes wrong
def generate_feedback(exam, missed):
    # Turn each missed question into a few lines of text for the prompt
    lines = [
        # One block per missed question, listing the topic, the question, what they chose, and the right answer
        f"- Topic: {m['topic']}\n  Question: {m['question']}\n  Student answered: {m['your_answer']}\n  Correct answer: {m['correct_answer']}"
        # Repeat for every missed question
        for m in missed
    ]
    # Build the instructions for the model
    prompt = (
        f"A student just took an {exam} practice quiz and missed the questions below.\n"  # Set the scene
        "Write a short, encouraging study plan with 3 to 4 bullet points.\n"  # Ask for a short plan
        "Each bullet should name a specific topic to review and say what to focus on.\n"  # Make it specific
        "Use plain text only: no headings and no bold formatting.\n\n"  # Keep the formatting simple
        "Missed questions:\n" + "\n".join(lines)  # Add the missed questions, one block per line
    )
    # "try" because anything can go wrong when talking to the model, and this feature is optional
    try:
        # Send the prompt to the local model and wait for its reply
        response = ollama.chat(
            model=MODEL_NAME,  # Use the same model as the quiz
            messages=[{"role": "user", "content": prompt}],  # Our prompt as a chat message
            options={"temperature": 0.4},  # Slightly more natural wording than the quiz generator
        )
        # Pull the text out of the reply and trim extra whitespace
        return response["message"]["content"].strip()
    # If anything at all goes wrong, don't crash the results page
    except Exception as e:
        # Print the problem in the terminal so you can see it while developing
        print(f"Feedback generation failed: {e}")
        # Return None so the page knows to skip the AI advice
        return None