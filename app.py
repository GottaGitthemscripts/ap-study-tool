# Import uuid, which creates random unique IDs (we use one to label each quiz)
import uuid
# Import Flask plus helpers: render_template shows HTML, request reads form data, redirect/url_for send the browser to another page, abort stops with an error page
from flask import Flask, render_template, request, redirect, url_for, abort
# Import our quiz and feedback functions, plus the custom error, from ai.py
from ai import generate_quiz, generate_feedback, QuizError
# Import the grading function from grading.py
from grading import grade_quiz

# Create the app object; __name__ tells Flask where to find templates and static files for this project
app = Flask(__name__)

# The list of AP exams that will appear in the dropdown (add more whenever you want)
AP_EXAMS = ["AP US History", "AP Biology", "AP Psychology", "AP Chemistry"]
# The fewest characters of notes we allow, because tiny notes make bad quizzes
MIN_NOTES_CHARS = 200
# The most characters of notes we allow, which keeps requests small and fast
MAX_NOTES_CHARS = 8000
# The most quizzes we keep in memory at once, so memory use can't grow forever
MAX_SAVED_QUIZZES = 50

# A dictionary that remembers every quiz, using the quiz ID as the key (it resets when the server restarts)
QUIZZES = {}


# A helper function so we don't repeat the same render_template line several times
def render_form(error=None):
    # Show index.html and pass it the values the page needs (exam list, character limit, optional error message)
    return render_template("index.html", exams=AP_EXAMS, max_chars=MAX_NOTES_CHARS, error=error)


# When someone visits the home page ("/"), run the function below
@app.route("/")
# Define the function for the home page
def home():
    # Show the empty form with no error message
    return render_form()


# Handle the form submission; methods=["POST"] means this route only accepts submitted forms
@app.route("/generate", methods=["POST"])
# Define the function that runs when the form is submitted
def generate():
    # Read the chosen exam from the form; the "" is a fallback if the field is missing
    exam = request.form.get("exam", "")
    # Read the pasted notes; .strip() removes extra spaces and blank lines at the start and end
    notes = request.form.get("notes", "").strip()

    # Never trust the browser: check the exam is one of the options we actually offer
    if exam not in AP_EXAMS:
        # Send the form back with an error message
        return render_form(error="Please choose an AP exam from the list.")
    # Check that the notes box isn't empty
    if not notes:
        # Send the form back with an error message
        return render_form(error="Please paste some notes first.")
    # Check that the notes are long enough to make a decent quiz
    if len(notes) < MIN_NOTES_CHARS:
        # Send the form back with an error telling the user the minimum
        return render_form(error=f"Please paste at least {MIN_NOTES_CHARS} characters of notes so the quiz has enough to work with.")
    # Check that the notes aren't longer than our limit
    if len(notes) > MAX_NOTES_CHARS:
        # Send the form back with an error telling the user the limit
        return render_form(error=f"Notes are too long. Please keep them under {MAX_NOTES_CHARS} characters.")

    # Try to generate the quiz; "try" lets us catch problems instead of crashing
    try:
        # Ask the AI for a quiz based on the notes and exam
        quiz = generate_quiz(notes, exam)
    # If generate_quiz raised our custom error, handle it here
    except QuizError as e:
        # Show the form again with the friendly error message
        return render_form(error=str(e))

    # If we're already holding the maximum number of quizzes...
    if len(QUIZZES) >= MAX_SAVED_QUIZZES:
        # ...delete the oldest one (dictionaries remember insertion order, so the first key is the oldest)
        QUIZZES.pop(next(iter(QUIZZES)))
    # Make a random unique ID for this quiz (uuid4().hex is a long random string of letters and numbers)
    quiz_id = uuid.uuid4().hex
    # Save the exam name and the full quiz (including correct answers) on the server under that ID
    QUIZZES[quiz_id] = {"exam": exam, "quiz": quiz}
    # Send the browser to the quiz page for this ID
    return redirect(url_for("show_quiz", quiz_id=quiz_id))


# A page for each quiz; <quiz_id> in the address becomes the quiz_id variable
@app.route("/quiz/<quiz_id>")
# Define the function that shows one quiz
def show_quiz(quiz_id):
    # Look up the saved quiz; .get returns None if the ID doesn't exist
    entry = QUIZZES.get(quiz_id)
    # If we have no quiz with that ID (wrong link, or the server restarted)...
    if entry is None:
        # ...show the "404 Not Found" page
        abort(404)
    # Show quiz.html, passing the quiz ID, exam name, and the list of questions
    return render_template("quiz.html", quiz_id=quiz_id, exam=entry["exam"], questions=entry["quiz"].questions)


# Receive the student's answers and grade them
@app.route("/submit/<quiz_id>", methods=["POST"])
# Define the function that runs when the quiz form is submitted
def submit(quiz_id):
    # Look up the saved quiz so we can compare against its correct answers
    entry = QUIZZES.get(quiz_id)
    # If the quiz doesn't exist...
    if entry is None:
        # ...show the "404 Not Found" page
        abort(404)
    # Grade the quiz using the saved questions and the submitted form
    grade = grade_quiz(entry["quiz"].questions, request.form)
    # Start with no AI advice (it stays None if they got everything right or the AI fails)
    feedback = None
    # Only ask the AI for advice if the student actually missed something
    if grade["missed"]:
        # Ask the AI for a short study plan based on the missed questions
        feedback = generate_feedback(entry["exam"], grade["missed"])
    # Show the results page with the grade details and the optional AI advice
    return render_template("results.html", exam=entry["exam"], grade=grade, feedback=feedback)


# Run this function whenever any page raises a 404 error
@app.errorhandler(404)
# Define the function that builds our friendly 404 page
def not_found(error):
    # Show 404.html and send the 404 status code along with it
    return render_template("404.html"), 404


# Only start the server when this file is run directly (not when imported)
if __name__ == "__main__":
    # Start the dev server; debug=True auto-reloads on changes and shows helpful errors
    app.run(debug=True)