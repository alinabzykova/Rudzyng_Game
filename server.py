from flask import Flask, render_template, request, session, redirect
import random
import requests
import time
import os

app = Flask(__name__)
app.secret_key = "game123"


def get_api_url():
    host = request.host.split(":")[0]
    return f"{request.scheme}://{host}:9001/api"

# получение данных игрока
def get_player():
    session_id = session.get("session_id")

    if not session_id:
        return None

    try:
        response = requests.get(
            f"{get_api_url()}/sessions/{session_id}",
            timeout=5
        )

        if response.status_code == 200:
            data = response.json()
            if not isinstance(data, dict):
                return None
            if data.get("sessionId"):
                session["session_id"] = data["sessionId"]
            return data

    except requests.RequestException:
        return None

    return None

questions = [
    {"word": "Æфсарм", "answers": ["Совесть", "Дружба", "Море"], "correct": "Совесть"},
    {"word": "Дон", "answers": ["Дом", "Вода", "Земля"], "correct": "Вода"},
    {"word": "Мад", "answers": ["Мать", "Отец", "Брат"], "correct": "Мать"},
    {"word": "Фыд", "answers": ["Отец", "Сын", "Друг"], "correct": "Отец"},
    {"word": "Æфсымар", "answers": ["Брат", "Сестра", "Мать"], "correct": "Брат"},
    {"word": "Дуар", "answers": ["Окно", "Дверь", "Стол"], "correct": "Дверь"},
    {"word": "Æхсæв", "answers": ["Утро", "День", "Ночь"], "correct": "Ночь"},
    {"word": "Дзул", "answers": ["Хлеб", "Молоко", "Вода"], "correct": "Хлеб"},
    {"word": "Дыууæ", "answers": ["Три", "Два", "Пять"], "correct": "Два"},
    {"word": "Дæс", "answers": ["Семь", "Десять", "Пять"], "correct": "Десять"}
]


# начало игры через портал
@app.route("/start")
def start():
    session_id = request.args.get("sessionId")

    if not session_id:
        return "Не указан идентификатор игровой сессии."

    session["session_id"] = session_id

    return redirect("/")


# главная страница игры
@app.route("/", methods=["GET", "POST"])
def home():

    answer_time = time.time()
    player = get_player()
    result = ""

    # начало новой игры
    if request.method == "GET":
        session["number"] = 0
        session["score"] = 0
        session["finished"] = False
        session["hints"] = 0
        session["hint_text"] = ""
        session["start_time"] = time.time()
        session["points_sent"] = False

        session["questions"] = questions.copy()
        random.shuffle(session["questions"])

    # проверка ответа или подсказки
    else:
        if session.get("finished"):
            return redirect("/result")

        if "questions" not in session:
            return "Сессия закончилась. Запусти игру через портал."

        question = session["questions"][session["number"]]

        if session.get("session_id") and player is None:
            result = "Портал не ответил. Повтори действие."

        elif request.form.get("action") == "hint":
            if session["hints"] < 3 and not session["hint_text"]:
                session["hints"] += 1
                session["hint_text"] = (
                    "Первая буква правильного перевода: "
                    + question["correct"][0]
                )

        elif request.form.get("number") == str(session["number"] + 1):
            answer = request.form["answer"]

            if answer == question["correct"]:
                session["score"] += 1
                result = "Правильно!"
            else:
                result = "Неправильно!"

            session["number"] += 1
            session["hint_text"] = ""

            if session["number"] == len(session["questions"]):
                session["finished"] = True

    # начисление баллов
    if session["finished"]:

        if session["score"] < len(questions):
            points = 0
        elif session["hints"] == 0:
            points = 3
        elif session["hints"] <= 2:
            points = 2
        else:
            points = 1

        session["portal_points"] = points

        delta_time = int(answer_time - session["start_time"])
        session["delta_time"] = delta_time

        # отправка баллов
        if player and not session["points_sent"]:
            try:
                response = requests.post(
                    f"{get_api_url()}/sessions/{session['session_id']}/points",
                    json={
                        "missionId": 1,
                        "points": points,
                        "deltaTime": delta_time
                    },
                    timeout=5
                )

                if response.status_code == 200:
                    session["points_sent"] = True
                    player = get_player()
                else:
                    return "Не удалось подтвердить сохранение баллов."

            except requests.RequestException:
                return "Не удалось связаться с порталом."

        return render_template(
            "index.html",
            finish=True,
            score=session["score"],
            player=player,
            session_id=session.get("session_id")
        )

    # показ следующего вопроса
    question = session["questions"][session["number"]]

    return render_template(
        "index.html",
        question=question,
        number=session["number"] + 1,
        score=session["score"],
        result=result,
        player=player,
        session_id=session.get("session_id"),
        finish=False,
        hint_text=session.get("hint_text", ""),
        hints=session["hints"]
    )

# вход в аккаунт портала
@app.route("/login", methods=["GET", "POST"])
def login():
    if not session.get("finished"):
        return "Сначала завершите игру."

    if not session.get("session_id"):
        return "Запустите игру через портал."

    if session.get("points_sent"):
        return redirect("/result")

    form = """
    <!DOCTYPE html>
    <html lang="ru">

    <head>
        <meta charset="UTF-8">
        <title>Вход в Рудзынг</title>
        <link rel="stylesheet" href="/static/style.css">
        <link rel="icon" href="/static/images/mountains.svg">
    </head>

    <body>

        <header>
            <div class="brand">
                <img src="/static/images/mountains.svg" width="54">
                Осетинский язык
            </div>

            <div class="player">
                <img src="/static/images/profile.svg" width="32">
                Гость
            </div>
        </header>

        <main>
            <h1>Подбери перевод</h1>

            <section class="card login">

                <h2>Вход в Рудзынг</h2>

                <form method="POST">

                    <label for="login">Логин</label>
                    <input id="login" name="login" required>

                    <label for="password">Пароль</label>
                    <input id="password" type="password"
                           name="password" required>

                    <p class="error">{error}</p>

                    <button type="submit" class="blue">
                        Войти
                    </button>

                </form>

                <a href="https://рудзынг.рф/Account/Register" target="_blank">
                    Зарегистрироваться на портале
                </a>

            </section>
        </main>

    </body>
    </html>
    """

    if request.method == "GET":
        return form.format(error="")

    # проверка логина и пароля
    try:
        response = requests.post(
            f"{get_api_url()}/account/login",
            json={
                "sessionId": session["session_id"],
                "login": request.form.get("login"),
                "password": request.form.get("password")
            },
            timeout=5
        )

        if response.status_code != 200:
            return form.format(error="Ошибка портала.")

        data = response.json()

    except requests.RequestException:
        return form.format(error="Не удалось связаться с порталом.")

    if not data:
        return form.format(error="Неверный логин или пароль.")

    if "sessionId" in data:
        session["session_id"] = data["sessionId"]

    # отправка баллов после входа
    try:
        result = requests.post(
            f"{get_api_url()}/sessions/{session['session_id']}/points",
            json={
                "missionId": 1,
                "points": session["portal_points"],
                "deltaTime": session["delta_time"]
            },
            timeout=5
        )

        if result.status_code == 200:
            session["points_sent"] = True
        else:
            return "Не удалось подтвердить сохранение баллов."

    except requests.RequestException:
        return "Не удалось связаться с порталом."

    return redirect("/result")

# страница результата после входа
@app.route("/result")
def result_page():
    if not session.get("finished"):
        return "Сначала завершите игру."

    player = get_player()

    return render_template(
        "index.html",
        finish=True,
        score=session["score"],
        player=player,
        session_id=session.get("session_id")
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=True)
