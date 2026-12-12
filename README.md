

# AP Study Tool

Paste your class notes, pick an AP exam, and get a practice quiz. After you answer, the app grades it, breaks your results down by topic, and writes a short study plan for your weak spots.

<!-- A clickable image: the text in square brackets describes the image for screen readers -->
<!-- The first address is your screenshot saved in the repo; the second is your Google Drive link -->
[![AP Study Tool demo](docs/demo-thumbnail.png)](https://drive.google.com/file/d/1aTSEtl_oyL5gTT4a_Xw_cULM3DSI5F06/view)

<!-- A short description under the video link so viewers know what to expect -->
Demo (0:40-1:55): paste notes, generate a quiz, see the grade and study plan.

<!-- A plain text link underneath, in case the image doesn't load -->
[Watch the demo](https://drive.google.com/file/d/1aTSEtl_oyL5gTT4a_Xw_cULM3DSI5F06/view)

## How it works

1. You paste notes and choose an AP exam.
2. A local AI model (Llama 3.1 8B, running through Ollama) writes a multiple-choice quiz from your notes.
3. A second pass asks the model each question again without the answer key. Questions where the two answers disagree are thrown out.
4. Your answers are graded with plain Python, and results are grouped by topic.
5. The AI writes a short study plan based on the questions you missed.

## Tech stack

- Python and Flask for the web app
- Ollama running Llama 3.1 8B locally for quiz generation and feedback
- Pydantic for validating the AI's structured output
- HTML, Jinja templates, and CSS for the front end

## Design decisions

- **Local model:** no API keys, no usage costs, and notes never leave the computer.
- **Validated output:** the AI must return JSON matching a schema, with retries if it doesn't.
- **Verification pass:** the AI sometimes writes wrong answer keys, so each question is double-checked and suspicious ones are dropped.
- **Grading without AI:** scoring is plain code, so the math is always exact. AI is used only for writing.
- **Answer keys stay on the server:** the browser never receives the correct answers.

## Run it yourself

1. Install [Ollama](https://ollama.com) and run `ollama pull llama3.1:8b`.
2. Clone this repo and create a virtual environment: `python -m venv venv`
3. Activate it (`venv\Scripts\activate` on Windows) and run `pip install -r requirements.txt`
4. Start the app with `python app.py` and open http://127.0.0.1:5000

## Known limitations

- Small local models can still write incorrect questions, so the app warns users to double-check answers.
- Quizzes are stored in memory and disappear when the server restarts.
- Quiz generation takes 10 to 30 seconds depending on your hardware.

## Future improvements

- Save quizzes and score history in a database
- Support free-response questions
- Try larger models and compare quiz quality
- Track progress by topic over time
