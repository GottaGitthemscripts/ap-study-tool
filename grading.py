# A function that grades a quiz; questions is the list of Question objects, form holds the student's submitted answers
def grade_quiz(questions, form):
    # A list that will hold one result entry per question
    results = []
    # A dictionary that tracks how the student did on each topic, like {"Causes of WWI": {"correct": 1, "total": 2}}
    topic_stats = {}
    # A list of questions the student got wrong or skipped (we send these to the AI for advice)
    missed = []
    # A running count of correct answers
    score = 0

    # Loop through every question; enumerate gives us the position i (0, 1, 2...) and the question q
    for i, q in enumerate(questions):
        # Read the raw answer for this question from the form (None if they skipped it)
        raw = form.get(f"q{i}")
        # Assume no answer until we confirm a valid one
        picked = None
        # Only try to convert if they actually picked something
        if raw is not None:
            # "try" because the browser could send something that isn't a number
            try:
                # Turn the text "2" into the number 2
                picked = int(raw)
            # If it wasn't a number, ignore it and treat the question as skipped
            except ValueError:
                # Reset to "no answer"
                picked = None
        # Choices are numbered 0 to 3, so anything outside that range is invalid
        if picked is not None and not 0 <= picked <= 3:
            # Treat an out-of-range answer as skipped
            picked = None

        # True only if they picked something AND it matches the saved correct answer
        is_correct = picked == q.answer_index
        # Add one point to the score if they got it right
        if is_correct:
            # Increase the score by 1
            score += 1

        # Get this topic's stats, creating a fresh entry the first time we see the topic
        stats = topic_stats.setdefault(q.topic, {"correct": 0, "total": 0})
        # Count this question toward the topic's total
        stats["total"] += 1
        # If they got it right, count it toward the topic's correct answers too
        if is_correct:
            # Increase the topic's correct count by 1
            stats["correct"] += 1

        # Save everything the results page needs to show about this question
        results.append({
            "number": i + 1,  # Human-friendly question number starting at 1
            "question": q.question,  # The question text
            "choices": q.choices,  # The four answer choices
            "picked": picked,  # Which choice the student picked (or None)
            "correct_index": q.answer_index,  # Which choice was correct
            "is_correct": is_correct,  # Whether they got it right
            "topic": q.topic,  # The topic label for this question
        })

        # If they got it wrong or skipped it, save details for the AI study advice
        if not is_correct:
            # Add a short summary of this missed question to the list
            missed.append({
                "question": q.question,  # What was asked
                "correct_answer": q.choices[q.answer_index],  # The text of the right answer
                "your_answer": q.choices[picked] if picked is not None else "no answer",  # What the student chose
                "topic": q.topic,  # The topic label
            })

    # Count how many questions there were
    total = len(questions)
    # Turn the topic dictionary into a list for easy display, weakest topics first
    topics = sorted(
        # Build one entry per topic with its name and numbers
        [{"topic": t, "correct": s["correct"], "total": s["total"]} for t, s in topic_stats.items()],
        # Sort by how many they got right out of the total (lowest percentage first)
        key=lambda x: x["correct"] / x["total"],
    )
    # Return everything bundled in one dictionary (the "or 1" avoids dividing by zero for an empty quiz)
    return {
        "score": score,  # Number correct
        "total": total,  # Number of questions
        "percent": round(100 * score / (total or 1)),  # Percentage score as a whole number
        "results": results,  # Per-question details
        "topics": topics,  # Per-topic breakdown, weakest first
        "missed": missed,  # Missed questions for the AI advice
    }