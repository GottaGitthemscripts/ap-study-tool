# Import Flask plus helpers: render_template shows HTML files, request reads form data, jsonify turns data into JSON
from flask import Flask, render_template, request, jsonify
# Import our quiz function and its custom error from ai.py
from ai import generate_quiz, QuizError

# Create the app object; __name__ tells Flask where to find templates for this project
app = Flask(__name__)

# The list of AP exams that will appear in the dropdown (add more whenever you want)
AP_EXAMS = ["AP US History", "AP Biology", "AP Psychology", "AP Chemistry"]
# The most characters of notes we allow, which keeps requests small and fast
MAX_NOTES_CHARS = 8000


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
    # Temporarily show the raw quiz data in the browser; in Stage 6 we'll build a real quiz page
    return jsonify(quiz.model_dump())


# Only start the server when this file is run directly (not when imported)
if __name__ == "__main__":
    # Start the dev server; debug=True auto-reloads on changes and shows helpful errors
    app.run(debug=True)