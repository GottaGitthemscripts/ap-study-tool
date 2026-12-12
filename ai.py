# Import ollama, the library that lets Python talk to the model running on your computer
import ollama
# Import pydantic tools: BaseModel defines the shape of data, Field adds rules to it
from pydantic import BaseModel, Field

# The name of the local model to use (later you can try "qwen3:8b" and compare the quizzes)
MODEL_NAME = "llama3.1:8b"
# How many questions each quiz should have
NUM_QUESTIONS = 5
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
    # Which choice is correct, as a position from 0 to 3 (ge = greater or equal, le = less or equal)
    answer_index: int = Field(ge=0, le=3)
    # A short topic label that we'll use in Stage 7 to find the student's weak areas
    topic: str


# Describe the whole quiz: a list of questions
class Quiz(BaseModel):
    # The list of Question objects
    questions: list[Question]


# Build the instructions we send to the model; extra_warning is added on retries
def build_prompt(notes, exam, extra_warning=""):
    # Join the lines below into one string, where each line is one instruction
    return (
        f"{extra_warning}"  # Empty on the first try, a stricter reminder on retries
        f"You are an {exam} tutor. Write a {NUM_QUESTIONS}-question multiple-choice practice quiz.\n"  # The task
        "Rules:\n"  # Start of the rules list
        "- Base every question ONLY on the student's notes below.\n"  # Stops the model from inventing facts
        "- Each question has exactly 4 choices and exactly 1 correct answer.\n"  # Enforces the format
        "- answer_index is the position of the correct choice: 0, 1, 2, or 3.\n"  # Explains the answer field
        "- topic is a short label (2 to 5 words) for what the question tests.\n"  # Explains the topic field
        "- Write in the style of real AP exam questions.\n"  # Sets the difficulty and tone
        f"\nStudent's notes:\n{notes}"  # Finally, include the notes the student pasted
    )


# The main function: takes notes and an exam name, returns a validated Quiz object
def generate_quiz(notes, exam):
    # Remember the most recent problem so we can report it if every attempt fails
    last_problem = "unknown problem"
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
            # Everything checked out, so hand the finished quiz back to the caller
            return quiz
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
            # Save the problem for the final error message
            last_problem = str(e)
            # Print to the terminal so YOU can see what went wrong while developing
            print(f"Attempt {attempt + 1} failed: {last_problem}")
    # If the loop finishes, every attempt failed, so tell the user to try again
    raise QuizError("The AI couldn't produce a valid quiz this time. Please try again.")