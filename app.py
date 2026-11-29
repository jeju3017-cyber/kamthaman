
import uuid
import sqlite3
import random
import os
import psycopg

from psycopg.rows import dict_row
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo

from flask import Flask, render_template, request, jsonify, session


app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "local-development-only"
)

DATABASE_URL = os.environ.get("DATABASE_URL")


# تنفيذ استعلام متوافق مع SQLite و PostgreSQL
def db_execute(connection, query, params=()):

    if DATABASE_URL:

        ignore_conflict = "INSERT OR IGNORE INTO" in query.upper()

        query = query.replace(
            "INSERT OR IGNORE INTO",
            "INSERT INTO"
        )

        query = query.replace("?", "%s")

        if ignore_conflict:
            query = query.rstrip().rstrip(";")
            query += " ON CONFLICT DO NOTHING"

    return connection.execute(query, params)


# الاتصال بقاعدة البيانات
def get_db_connection():

    if DATABASE_URL:
        return psycopg.connect(
            DATABASE_URL,
            row_factory=dict_row
        )

    connection = sqlite3.connect("kamthaman.db")
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


# الحصول على معرف اللاعب
def get_player_id():

    player_id = session.get("player_id")

    if player_id is None:

        player_id = str(uuid.uuid4())
        session["player_id"] = player_id

        connection = get_db_connection()

        try:
            db_execute(
                connection,
                """
                INSERT OR IGNORE INTO players (player_id)
                VALUES (?)
                """,
                (player_id,)
            )

            connection.commit()

        finally:
            connection.close()
    session.permanent = True

    return player_id


# الحصول على تحدي اليوم
def get_daily_challenge():

    today = datetime.now(
        ZoneInfo("Asia/Riyadh")
    ).date().isoformat()

    connection = get_db_connection()

    try:

        # هل يوجد تحدٍ مسجل لهذا اليوم؟
        challenge = db_execute(
            connection,
            """
            SELECT * FROM daily_challenges
            WHERE challenge_date = ?
            """,
            (today,)
        ).fetchone()

        # إذا لم يوجد، نختار منتجًا جديدًا
        if challenge is None:

            products = db_execute(
                connection,
                """
                SELECT products.id
                FROM products

                JOIN categories
                    ON products.category_id = categories.id

                WHERE products.is_active = 1
                AND categories.name IN (
                    'الألبان والأجبان',
                    'المخبوزات',
                    'الأرز والمعكرونة',
                    'المعلبات',
                    'الوجبات الخفيفة والشوكولاتة',
                    'المنظفات',
                    'العناية الشخصية',
                    'المجمدات',
                    'الخضار والفواكه'
                )
                """
            ).fetchall()

            if not products:
                return None

            selected_product = random.choice(products)

            db_execute(
                connection,
                """
                INSERT OR IGNORE INTO daily_challenges
                (challenge_date, product_id)
                VALUES (?, ?)
                """,
                (today, selected_product["id"])
            )

            connection.commit()

        # جلب التحدي والمنتج والتصنيف
        challenge = db_execute(
            connection,
            """
            SELECT
                daily_challenges.challenge_date,
                products.id,
                products.name,
                categories.name AS category,
                products.image_url,
                products.price_sar

            FROM daily_challenges

            JOIN products
                ON daily_challenges.product_id = products.id

            JOIN categories
                ON products.category_id = categories.id

            WHERE daily_challenges.challenge_date = ?
            """,
            (today,)
        ).fetchone()

        return challenge

    finally:
        connection.close()


# صفحة اختبار صور المنتجات
@app.route("/test-cleaning")
def test_cleaning():

    connection = get_db_connection()

    try:

        products = db_execute(
            connection,
            """
            SELECT
                products.name,
                products.brand,
                products.image_url

            FROM products

            JOIN categories
                ON products.category_id = categories.id

            WHERE categories.name IN (
                'المنظفات',
                'العناية الشخصية',
                'المجمدات',
                'الألبان والأجبان',
                'الخضار والفواكه',
                'المخبوزات',
                'الأرز والمعكرونة',
                'المعلبات',
                'الوجبات الخفيفة والشوكولاتة'
            )

            AND products.is_active = 1

            ORDER BY products.id
            """
        ).fetchall()

        return render_template(
            "test_cleaning.html",
            products=products
        )

    finally:
        connection.close()


# الصفحة الرئيسية
@app.route("/")
def home():

    player_id = get_player_id()

    challenge = get_daily_challenge()

    if challenge is None:
        return "لا توجد منتجات في قاعدة البيانات"

    # التأكد من أن الجلسة تخص اللاعب والتحدي الحالي
    if (
        session.get("challenge_date") != challenge["challenge_date"]
        or session.get("session_player_id") != player_id
    ):

        session["challenge_date"] = challenge["challenge_date"]
        session["product_id"] = challenge["id"]
        session["attempts"] = 0
        session["finished"] = False
        session["session_player_id"] = player_id

    return render_template(
        "index.html",
        product=challenge,
        challenge_date=challenge["challenge_date"]
    )

@app.route("/about")
def about():
    return render_template("about.html")
@app.route("/contact")
def contact():
    return render_template("contact.html")
@app.route("/privacy")
def privacy():
    return render_template("privacy.html")
@app.route("/faq")
def faq():
    return render_template("faq.html")
# حفظ نتيجة اللاعب
def save_player_result(player_id, challenge_date, attempts, won):

    connection = get_db_connection()

    try:

        # التأكد من وجود اللاعب
        db_execute(
            connection,
            """
            INSERT OR IGNORE INTO players (player_id)
            VALUES (?)
            """,
            (player_id,)
        )

        # منع تسجيل نتيجة اليوم أكثر من مرة
        existing = db_execute(
            connection,
            """
            SELECT 1 FROM daily_results
            WHERE player_id = ? AND challenge_date = ?
            """,
            (player_id, challenge_date)
        ).fetchone()

        if existing:
            return

        # حفظ نتيجة التحدي
        db_execute(
            connection,
            """
            INSERT INTO daily_results
            (player_id, challenge_date, attempts, won)
            VALUES (?, ?, ?, ?)
            """,
            (player_id, challenge_date, attempts, int(won))
        )

        # جلب إحصائيات اللاعب
        player = db_execute(
            connection,
            """
            SELECT current_streak, best_streak, last_played_date
            FROM players
            WHERE player_id = ?
            """,
            (player_id,)
        ).fetchone()

        current_streak = player["current_streak"]
        best_streak = player["best_streak"]

        yesterday = (
            date.fromisoformat(challenge_date)
            - timedelta(days=1)
        ).isoformat()

        # حساب سلسلة الانتصارات
        if won:

            if player["last_played_date"] == yesterday:
                current_streak += 1
            else:
                current_streak = 1

            best_streak = max(
                best_streak,
                current_streak
            )

        else:
            current_streak = 0

        # تحديث إحصائيات اللاعب
        db_execute(
            connection,
            """
            UPDATE players

            SET games_played = games_played + 1,
                wins = wins + ?,
                current_streak = ?,
                best_streak = ?,
                last_played_date = ?

            WHERE player_id = ?
            """,
            (
                int(won),
                current_streak,
                best_streak,
                challenge_date,
                player_id
            )
        )

        connection.commit()

    finally:
        connection.close()


# إحصائيات اللاعب
@app.route("/stats")
def get_stats():

    player_id = get_player_id()

    connection = get_db_connection()

    try:

        player = db_execute(
            connection,
            """
            SELECT
                games_played,
                wins,
                current_streak,
                best_streak

            FROM players

            WHERE player_id = ?
            """,
            (player_id,)
        ).fetchone()

    finally:
        connection.close()

    if player is None:

        return jsonify({
            "games_played": 0,
            "wins": 0,
            "win_rate": 0,
            "current_streak": 0,
            "best_streak": 0
        })

    win_rate = (
        round(
            (player["wins"] / player["games_played"]) * 100
        )
        if player["games_played"] > 0 else 0
    )

    return jsonify({
        "games_played": player["games_played"],
        "wins": player["wins"],
        "win_rate": win_rate,
        "current_streak": player["current_streak"],
        "best_streak": player["best_streak"]
    })


# استقبال تخمين اللاعب
@app.route("/guess", methods=["POST"])
def check_guess():

    challenge = get_daily_challenge()

    if challenge is None:
        return jsonify({
            "error": "لا يوجد تحدٍ اليوم"
        }), 404

    # التأكد أن اللاعب فتح تحدي اليوم
    
    if session.get("challenge_date") != challenge["challenge_date"]:
        return jsonify({
            "error": "بدأ تحدٍ جديد! حدّث الصفحة."
        }), 409

    data = request.get_json()
    guess = data.get("guess") if data else None

    try:
        guess = float(guess)
    except (TypeError, ValueError):
        return jsonify({
            "error": "أدخل سعرًا صحيحًا"
        }), 400

    if not guess > 0 or not guess * 2 == round(guess * 2):
        return jsonify({
            "error": "أدخل سعرًا صحيحًا بنصف ريال"
        }), 400

    if session.get("finished", False):
        return jsonify({
            "error": "انتهت اللعبة"
        }), 403

    if session.get("attempts", 0) >= 6:
        return jsonify({
            "error": "انتهت المحاولات"
        }), 403


    # السعر يأتي من قاعدة البيانات
    correct_price = float(challenge["price_sar"])

    session["attempts"] += 1

    if guess < correct_price:
        result = "higher"

    elif guess > correct_price:
        result = "lower"

    else:
        result = "correct"

    won = result == "correct"

    finished = won or session["attempts"] == 6

    if finished:

        session["finished"] = True

        player_id = session.get("player_id")

        save_player_result(
            player_id,
            challenge["challenge_date"],
            session["attempts"],
            won
        )

    response = {
        "result": result,
        "attempts": session["attempts"],
        "remaining": 6 - session["attempts"],
        "finished": finished,
        "won": won
    }

    if finished:
        response["correct_price"] = correct_price

    return jsonify(response)


if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=os.environ.get("FLASK_DEBUG") == "1"
    )
@app.route("/sitemap.xml")
def sitemap():
    base_url = request.url_root.rstrip("/")

    pages = [
        "",
        "/about",
        "/privacy",
        "/contact",
        "/faq"
    ]

    xml = '<?xml version="1.0" encoding="UTF-8"?>'
    xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'

    for page in pages:
        xml += f"<url><loc>{base_url}{page}</loc></url>"

    xml += "</urlset>"

    return xml, 200, {"Content-Type": "application/xml; charset=utf-8"}
@app.route("/robots.txt")
def robots():
    return app.send_static_file("robots.txt")
