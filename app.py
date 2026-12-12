# Import the Flask class, which is the core of every Flask web app
from flask import Flask

# Create the app object; __name__ tells Flask where to find files for this project
app = Flask(__name__)

# This decorator says: when someone visits the home page ("/"), run the function below
@app.route("/")
# Define the function that runs for the home page
def home():
    # Return the text that will show up in the browser
    return "AP Study Tool is running!"

# This check is True only when you run this file directly (not when it's imported elsewhere)
if __name__ == "__main__":
    # Start the development server; debug=True auto-reloads on changes and shows helpful errors
    app.run(debug=True)