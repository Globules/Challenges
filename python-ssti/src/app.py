from flask import Flask, render_template, render_template_string, request

app = Flask(__name__)

LEADERBOARD: list[dict] = [
    {"username": "SnakeGod",    "score": 9999},
    {"username": "NullPtrExc",  "score": 310},
    {"username": "0xDEADBEEF",  "score": 280},
    {"username": "glibc_enjoyr","score": 195},
    {"username": "template_fan","score": -40},
]


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/play")
def play():
    return render_template("game.html")


@app.get("/leaderboard")
def leaderboard():
    board = sorted(LEADERBOARD, key=lambda e: e["score"], reverse=True)
    return render_template("leaderboard.html", entries=board)


@app.post("/submit")
def submit():
    username = request.form.get("username", "Anonymous")
    score_raw = request.form.get("score", "0")

    try:
        score = max(0, int(score_raw))
    except ValueError:
        score = 0

    template = (
        "<h2>Score submitted!</h2>"
        "<p>Thanks, <strong>" + username + "</strong>! "
        "Your score of <em>" + str(score) + "</em> has been recorded.</p>"
    )
    try:
        rendered = render_template_string(template)
    except Exception as e:
        rendered = "<p>Render error: " + str(e) + "</p>"

    LEADERBOARD.append({"username": username[:120], "score": score})

    return render_template("submit.html", rendered=rendered)


if __name__ == "__main__":
    app.run(host="::", port=80, debug=False)
