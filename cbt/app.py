from flask import Flask, render_template, request, redirect, session
import json, os, time, random, csv
from datetime import datetime

app = Flask(__name__)
app.secret_key = "cbt_secret_key"

QUESTION_FILE = "questions.json"
RESULT_FILE = "results.csv"
EXAM_DURATION = 30 * 60  # 30 minutes


def load_questions():
    with open(QUESTION_FILE) as f:
        return json.load(f)


def save_result(name, subject, score, total):
    file_exists = os.path.exists(RESULT_FILE)

    with open(RESULT_FILE, "a", newline="") as f:
        writer = csv.writer(f)

        if not file_exists:
            writer.writerow([
                "Student Name",
                "Subject",
                "Score",
                "Total",
                "Percentage",
                "Date",
                "Time"
            ])

        percentage = round((score / total) * 100, 2)
        now = datetime.now()

        writer.writerow([
            name,
            subject,
            score,
            total,
            f"{percentage}%",
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M:%S")
        ])


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "POST":
        subject = request.form.get("subject")
        file = request.files.get("file")

        if subject and file:
            file.save(QUESTION_FILE)
            session["subject"] = subject
            return redirect("/")

    return render_template("upload.html")


@app.route("/start", methods=["POST"])
def start():
    name = request.form.get("name")
    questions = load_questions()
    random.shuffle(questions)

    session["student_name"] = name
    session["questions"] = questions
    session["answers"] = {}
    session["start_time"] = time.time()

    return redirect("/quiz/0")


@app.route("/quiz/<int:index>", methods=["GET", "POST"])
def quiz(index):
    questions = session.get("questions", [])

    if index >= len(questions):
        return redirect("/result")

    elapsed = time.time() - session["start_time"]
    remaining = max(0, EXAM_DURATION - int(elapsed))

    if remaining <= 0:
        return redirect("/result")

    if request.method == "POST":
        selected = request.form.get("option")
        session["answers"][str(index)] = selected
        session.modified = True
        return redirect(f"/quiz/{index + 1}")

    return render_template(
        "quiz.html",
        question=questions[index],
        index=index + 1,
        total=len(questions),
        remaining=remaining
    )


@app.route("/result")
def result():
    questions = session.get("questions", [])
    answers = session.get("answers", {})
    name = session.get("student_name", "Unknown")
    subject = session.get("subject", "Unknown")

    score = 0
    for i, q in enumerate(questions):
        if answers.get(str(i)) == q["answer"]:
            score += 1

    save_result(name, subject, score, len(questions))

    return render_template(
        "result.html",
        name=name,
        subject=subject,
        score=score,
        total=len(questions)
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
