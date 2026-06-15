import os

import json

import sqlite3

import re

import logging

from datetime import datetime, timedelta

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    jsonify,
    flash,
    send_file,
)

from werkzeug.security import generate_password_hash, check_password_hash

import pymongo

from bson.objectid import ObjectId

from flask_wtf.csrf import CSRFProtect

from flask_limiter import Limiter

from flask_limiter.util import get_remote_address

import io

import urllib.request

import math

from report_generator import generate_pdf_report

app = Flask(__name__)

CITY_COORDINATES = {
    "Reliance Industries": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Tata Consultancy Services (TCS)": {
        "city": "Mumbai",
        "lat": 19.0760,
        "lon": 72.8777,
    },
    "HDFC Bank": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "ICICI Bank": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Infosys": {"city": "Bengaluru", "lat": 12.9716, "lon": 77.5946},
    "State Bank of India (SBI)": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Life Insurance Corporation of India (LIC)": {
        "city": "Mumbai",
        "lat": 19.0760,
        "lon": 72.8777,
    },
    "Bharti Airtel": {"city": "New Delhi", "lat": 28.6139, "lon": 77.2090},
    "Hindustan Unilever (HUL)": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "ITC Limited": {"city": "Kolkata", "lat": 22.5726, "lon": 88.3639},
    "Larsen & Toubro (L&T)": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Bajaj Finance": {"city": "Pune", "lat": 18.5204, "lon": 73.8567},
    "Adani Green Energy": {"city": "Ahmedabad", "lat": 23.0225, "lon": 72.5714},
    "Wipro": {"city": "Bengaluru", "lat": 12.9716, "lon": 77.5946},
    "Tata Motors": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Sun Pharmaceutical": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "NTPC Limited": {"city": "New Delhi", "lat": 28.6139, "lon": 77.2090},
    "Mahindra & Mahindra": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "ONGC": {"city": "Dehradun", "lat": 30.3165, "lon": 78.0322},
    "Coal India": {"city": "Kolkata", "lat": 22.5726, "lon": 88.3639},
    "HCL Technologies": {"city": "Noida", "lat": 28.5355, "lon": 77.3910},
    "Maruti Suzuki": {"city": "New Delhi", "lat": 28.6139, "lon": 77.2090},
    "Indian Oil Corporation": {"city": "New Delhi", "lat": 28.6139, "lon": 77.2090},
    "JSW Steel": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "UltraTech Cement": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Power Grid Corporation": {"city": "Gurugram", "lat": 28.4595, "lon": 77.0266},
    "Bharat Petroleum (BPCL)": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Hindalco Industries": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Axis Bank": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Kotak Mahindra Bank": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Dr. Reddy's Laboratories": {"city": "Hyderabad", "lat": 17.3850, "lon": 78.4867},
    "Cipla": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Adani Enterprises": {"city": "Ahmedabad", "lat": 23.0225, "lon": 72.5714},
    "GAIL (India) Limited": {"city": "New Delhi", "lat": 28.6139, "lon": 77.2090},
    "Tech Mahindra": {"city": "Pune", "lat": 18.5204, "lon": 73.8567},
}

LOCATION_CITIES = {
    "Coastal": {"city": "Mumbai", "lat": 19.0760, "lon": 72.8777},
    "Flood Prone": {"city": "Kolkata", "lat": 22.5726, "lon": 88.3639},
    "Drought Prone": {"city": "Ahmedabad", "lat": 23.0225, "lon": 72.5714},
    "Inland": {"city": "Bengaluru", "lat": 12.9716, "lon": 77.5946},
}

WEATHER_CACHE = {}


def get_live_weather(company_name, location_profile):
    target = CITY_COORDINATES.get(company_name)
    if not target:
        target = LOCATION_CITIES.get(location_profile, LOCATION_CITIES["Inland"])
    city = target["city"]
    lat = target["lat"]
    lon = target["lon"]
    now = datetime.now()
    if city in WEATHER_CACHE:
        cache_entry = WEATHER_CACHE[city]
        if now - cache_entry["timestamp"] < timedelta(minutes=5):
            return cache_entry["data"], city
    url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m"
    try:
        req = urllib.request.Request(
            url, headers={"User-Agent": "ClimateRiskInsightApp/1.0"}
        )
        with urllib.request.urlopen(req, timeout=3) as response:
            res_data = json.loads(response.read().decode("utf-8"))
            current = res_data.get("current", {})
            weather_data = {
                "temp": float(current.get("temperature_2m", 25.0)),
                "humidity": float(current.get("relative_humidity_2m", 50.0)),
                "precipitation": float(current.get("precipitation", 0.0)),
                "wind_speed": float(current.get("wind_speed_10m", 10.0)),
                "simulated": False,
            }
            WEATHER_CACHE[city] = {"data": weather_data, "timestamp": now}
            return weather_data, city
    except Exception as e:
        logger.warning(
            f"Could not fetch weather for {city}: {e}. Generating simulation fallback."
        )
        month = now.month
        hour = now.hour
        if city == "Mumbai":
            base_temp = (
                30.0
                if month in [4, 5, 10]
                else (26.0 if month in [6, 7, 8, 9] else 27.0)
            )
            base_humidity = 85.0 if month in [6, 7, 8, 9] else 70.0
            base_precip = 5.0 if month in [6, 7, 8, 9] else 0.0
            base_wind = 18.0 if month in [6, 7, 8, 9] else 12.0
        elif city == "Kolkata":
            base_temp = (
                32.0 if month in [4, 5] else (28.0 if month in [6, 7, 8, 9] else 24.0)
            )
            base_humidity = 80.0 if month in [6, 7, 8, 9] else 65.0
            base_precip = 3.0 if month in [6, 7, 8, 9] else 0.0
            base_wind = 10.0
        elif city == "Ahmedabad":
            base_temp = (
                40.0 if month in [4, 5] else (32.0 if month in [6, 7, 8, 9] else 25.0)
            )
            base_humidity = 40.0
            base_precip = 0.5 if month in [7, 8] else 0.0
            base_wind = 12.0
        else:
            base_temp = 28.0 if month in [3, 4, 5] else 22.0
            base_humidity = 60.0
            base_precip = 1.0 if month in [5, 6, 7, 8, 9, 10] else 0.0
            base_wind = 15.0
        diurnal_offset = 4.0 * math.sin((hour - 6) * math.pi / 12)
        temp_val = base_temp + diurnal_offset
        micro_drift = (now.second % 10) / 10.0 - 0.5
        temp_val += micro_drift
        weather_data = {
            "temp": round(max(5.0, min(50.0, temp_val)), 1),
            "humidity": round(
                max(10.0, min(100.0, base_humidity + micro_drift * 10)), 1
            ),
            "precipitation": round(base_precip, 2),
            "wind_speed": round(max(0.0, base_wind + micro_drift * 5), 1),
            "simulated": True,
        }
        return weather_data, city


app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY", "climaterisk_insight_monolithic_fallback_secret_key_8842"
)

app.config["SESSION_COOKIE_HTTPONLY"] = True

app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=30)

app.config["SESSION_COOKIE_SECURE"] = not app.debug and not app.testing

csrf = CSRFProtect(app)

limiter = Limiter(
    app=app, key_func=get_remote_address, default_limits=["120 per minute"]
)

logging.basicConfig(level=logging.INFO)

logger = logging.getLogger(__name__)

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")

DB_NAME = os.environ.get("DB_NAME", "climaterisk_db")

SQLITE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "climaterisk.db")

mongo_client = None

mongo_db = None

USE_MONGO = False

try:
    mongo_client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=1500)
    mongo_client.server_info()
    mongo_db = mongo_client[DB_NAME]
    mongo_db.users.create_index("username", unique=True)
    mongo_db.users.create_index("email", unique=True)
    USE_MONGO = True
    logger.info("Connected to MongoDB successfully.")

except Exception as e:
    logger.warning(f"MongoDB connection failed: {e}. Falling back to SQLite.")
    USE_MONGO = False


def get_sqlite_conn():
    conn = sqlite3.connect(SQLITE_FILE)
    conn.row_factory = sqlite3.Row
    return conn


if not USE_MONGO:
    conn = get_sqlite_conn()
    cursor = conn.cursor()
    recreate = False
    try:
        cursor.execute("SELECT password_hash FROM users LIMIT 1")
    except sqlite3.OperationalError:
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
        )
        if cursor.fetchone():
            recreate = True
            logger.warning(
                "Outdated SQLite users table schema detected. Dropping old tables to recreate..."
            )
    if recreate:
        cursor.execute("DROP TABLE IF EXISTS assessments")
        cursor.execute("DROP TABLE IF EXISTS users")
        conn.commit()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS assessments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT NOT NULL,
            company_name TEXT NOT NULL,
            risk_category TEXT NOT NULL,
            data TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (username) REFERENCES users (username) ON DELETE CASCADE
        )
    """
    )
    conn.commit()
    conn.close()
    logger.info("SQLite database schema initialized successfully.")

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$")

USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_-]{3,30}$")


def db_save_user(username, email, password_hash):
    username = str(username).strip()
    email = str(email).strip()
    password_hash = str(password_hash)
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if USE_MONGO:
        try:
            res = mongo_db.users.insert_one(
                {
                    "username": username,
                    "email": email,
                    "password_hash": password_hash,
                    "created_at": created_at,
                }
            )
            return True, str(res.inserted_id)
        except pymongo.errors.DuplicateKeyError as e:
            err_msg = str(e)
            if "username" in err_msg:
                return False, "Username already exists."
            return False, "Email address already registered."
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (username, email, password_hash, created_at),
            )
            conn.commit()
            last_id = cursor.lastrowid
            return True, str(last_id)
        except sqlite3.IntegrityError as e:
            err_msg = str(e).lower()
            if "username" in err_msg:
                return False, "Username already exists."
            return False, "Email address already registered."
        finally:
            conn.close()


def db_find_user(username_or_email):
    username_or_email = str(username_or_email).strip()
    if USE_MONGO:
        user = mongo_db.users.find_one(
            {"$or": [{"username": username_or_email}, {"email": username_or_email}]}
        )
        if user:
            user["id"] = str(user["_id"])
            del user["_id"]
            return user
        return None
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE username = ? OR email = ?",
            (username_or_email, username_or_email),
        )
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None


def calculate_climate_risk(
    company_name, location, industry, revenue, renewable_energy, weather_data=None
):
    score = 0
    if location == "Coastal":
        score += 30
    elif location == "Flood Prone":
        score += 25
    elif location == "Drought Prone":
        score += 20
    elif location == "Inland":
        score += 5
    if industry == "Agriculture":
        score += 20
    elif industry == "Manufacturing":
        score += 15
    elif industry == "Logistics":
        score += 10
    elif industry == "Retail":
        score += 5
    elif industry == "IT Services":
        score += 2
    if revenue > 10000000:
        score += 10
    if renewable_energy > 50:
        score -= 15
    weather_adjustment = 0
    weather_reasons = []
    if weather_data:
        temp = weather_data.get("temp", 25.0)
        precipitation = weather_data.get("precipitation", 0.0)
        wind_speed = weather_data.get("wind_speed", 10.0)
        if temp > 35.0:
            if location == "Drought Prone" or industry in [
                "Agriculture",
                "Manufacturing",
            ]:
                add_pts = int(min(10, (temp - 35.0) * 2))
                if add_pts > 0:
                    weather_adjustment += add_pts
                    weather_reasons.append(f"Extreme heat stress (+{add_pts} pts)")
        if precipitation > 0.0:
            if location in ["Coastal", "Flood Prone"] or industry in [
                "Agriculture",
                "Logistics",
            ]:
                add_pts = int(min(10, precipitation * 3))
                if add_pts > 0:
                    weather_adjustment += add_pts
                    weather_reasons.append(f"Rainfall flooding hazard (+{add_pts} pts)")
        if wind_speed > 25.0:
            if location == "Coastal" or industry in ["Logistics", "Manufacturing"]:
                add_pts = int(min(10, (wind_speed - 25.0) * 0.5))
                if add_pts > 0:
                    weather_adjustment += add_pts
                    weather_reasons.append(f"Storm wind exposure (+{add_pts} pts)")
        if 18.0 <= temp <= 25.0 and precipitation == 0.0:
            weather_adjustment -= 5
            weather_reasons.append("Pleasant local weather offset (-5 pts)")
        score += weather_adjustment
    score = max(0, min(100, score))
    if score <= 30:
        risk_category = "Low Risk"
        risk_color = "#10B981"
    elif score <= 60:
        risk_category = "Moderate Risk"
        risk_color = "#F59E0B"
    else:
        risk_category = "High Risk"
        risk_color = "#EF4444"
    gsi_score = ((100.0 - score) * 0.7) + (renewable_energy * 0.3)
    gsi_score = max(0.0, min(100.0, gsi_score))
    gsi_score = round(gsi_score, 1)
    recommendations = []
    if location == "Coastal":
        recommendations.append(
            "Construct physical flood walls, storm surges buffers, and elevate mechanical equipment."
        )
        recommendations.append(
            "Acquire specialty marine/coastal property insurance to hedge against hurricane damages."
        )
    elif location == "Flood Prone":
        recommendations.append(
            "Develop site drainage channels, implement bioswales, and install sub-pump grid backups."
        )
        recommendations.append(
            "Position IT server hubs and raw inventory above ground floor to limit flood immersion risks."
        )
    elif location == "Drought Prone":
        recommendations.append(
            "Implement water recycling loops and dry-cooling equipment to shield processes from supply halts."
        )
        recommendations.append(
            "Monitor localized water reservoir levels and audit water supply lines for leak vulnerabilities."
        )
    elif location == "Inland":
        recommendations.append(
            "Review local weather events and secure power supply redundant paths for storm occurrences."
        )
    if industry == "Agriculture":
        recommendations.append(
            "Adopt precision irrigation grids (drip lines) and plant drought-resilient seed types."
        )
        recommendations.append(
            "Incorporate cover crops to shield soil organic content and maximize soil moisture retention."
        )
    elif industry == "Manufacturing":
        recommendations.append(
            "Optimize industrial boilers, recycle thermal energy waste, and transition to electrical heating loops."
        )
        recommendations.append(
            "Perform weekly thermal leakage scans across distribution systems to identify heat dissipation."
        )
    elif industry == "Logistics":
        recommendations.append(
            "Diversify freight dispatch and warehousing routes to evade high-frequency hazard corridors."
        )
        recommendations.append(
            "Transition logistics vehicle engines to hybrid or electric drives to mitigate greenhouse impacts."
        )
    elif industry == "IT Services":
        recommendations.append(
            "Establish contracts with cloud providers operating high-efficiency green server architectures."
        )
        recommendations.append(
            "Deploy dynamic container balancing to move execution loads out of heatwave zones."
        )
    elif industry == "Retail":
        recommendations.append(
            "Diversify retail suppliers globally to buffer inventory pipelines from localized weather closures."
        )
        recommendations.append(
            "Install high-efficiency LED store displays and occupancy sensor networks to trim idle draw."
        )
    if renewable_energy <= 50:
        recommendations.append(
            "Increase solar procurement via rooftop arrays or buy green power via corporate PPAs."
        )
    else:
        recommendations.append(
            "Transition grid contracts to 100% clean power and evaluate on-site battery storage (BESS) systems."
        )
    if revenue > 10000000:
        recommendations.append(
            "Engage in green bond structures or leverage corporate credit lines for physical adaptation funding."
        )
    if len(recommendations) < 3:
        recommendations.append(
            "Incorporate standard corporate ESG reporting metrics and establish net-zero emission timelines."
        )
    res = {
        "company_name": company_name,
        "location": location,
        "industry": industry,
        "revenue": revenue,
        "renewable_energy": renewable_energy,
        "climate_score": score,
        "risk_category": risk_category,
        "risk_color": risk_color,
        "gsi_score": gsi_score,
        "recommendations": recommendations,
    }
    if weather_data:
        res.update(
            {
                "weather_temp": weather_data.get("temp"),
                "weather_humidity": weather_data.get("humidity"),
                "weather_precipitation": weather_data.get("precipitation"),
                "weather_wind_speed": weather_data.get("wind_speed"),
                "weather_city": weather_data.get("city", "Mumbai"),
                "weather_adjustment": weather_adjustment,
                "weather_reasons": weather_reasons,
            }
        )
    return res


@app.after_request
def add_security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
        "font-src 'self' https://cdn.jsdelivr.net https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "connect-src 'self';"
    )
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.errorhandler(404)
def page_not_found(e):
    return render_template("errors/404.html"), 404


@app.errorhandler(500)
def internal_server_error(e):
    logger.error(f"Internal Server Error: {str(e)}")
    return render_template("errors/500.html"), 500


@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")


@app.route("/login", methods=["GET", "POST"])
@limiter.limit("10 per minute")
def login():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        username_or_email = str(request.form.get("username_or_email", "")).strip()
        password = str(request.form.get("password", ""))
        if not username_or_email or not password:
            return (
                jsonify({"success": False, "message": "All fields are required."}),
                400,
            )
        user = db_find_user(username_or_email)
        if not user or not check_password_hash(user["password_hash"], password):
            return (
                jsonify(
                    {
                        "success": False,
                        "message": "Invalid credentials. Please try again.",
                    }
                ),
                401,
            )
        session["user_id"] = str(user["id"])
        session["username"] = user["username"]
        return jsonify({"success": True, "message": "Login successful!"})
    return render_template("login.html")


@app.route("/register", methods=["POST"])
@limiter.limit("10 per hour")
def register():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    username = str(request.form.get("username", "")).strip()
    email = str(request.form.get("email", "")).strip()
    password = str(request.form.get("password", ""))
    if not username or not email or not password:
        return jsonify({"success": False, "message": "All fields are required."}), 400
    if not USERNAME_REGEX.match(username):
        return (
            jsonify(
                {
                    "success": False,
                    "message": "Username must be 3-30 characters long and contain only alphanumeric, dash, or underscore characters.",
                }
            ),
            400,
        )
    if not EMAIL_REGEX.match(email) or len(email) > 100:
        return (
            jsonify(
                {
                    "success": False,
                    "message": "Please enter a valid email address (max 100 characters).",
                }
            ),
            400,
        )
    if len(password) < 6 or len(password) > 128:
        return (
            jsonify(
                {
                    "success": False,
                    "message": "Password must be between 6 and 128 characters.",
                }
            ),
            400,
        )
    if not any(c.isalpha() for c in password) or not any(c.isdigit() for c in password):
        return (
            jsonify(
                {
                    "success": False,
                    "message": "Password must contain both letters and numbers.",
                }
            ),
            400,
        )
    password_hash = generate_password_hash(password)
    success, message = db_save_user(username, email, password_hash)
    if success:
        weather_data, weather_city = get_live_weather("EcoCorp Industries", "Coastal")
        default_res = calculate_climate_risk(
            company_name="EcoCorp Industries",
            location="Coastal",
            industry="Manufacturing",
            revenue=12000000.0,
            renewable_energy=45.0,
            weather_data=weather_data,
        )
        if USE_MONGO:
            default_res["username"] = username
            default_res["created_at"] = datetime.now()
            mongo_db.assessments.insert_one(default_res)
        else:
            default_res["username"] = username
            default_res["created_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            conn = get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO assessments (username, company_name, risk_category, data, created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    username,
                    default_res["company_name"],
                    default_res["risk_category"],
                    json.dumps(default_res),
                    default_res["created_at"],
                ),
            )
            conn.commit()
            conn.close()
        user = db_find_user(username)
        session["user_id"] = str(user["id"])
        session["username"] = user["username"]
        return jsonify({"success": True, "message": "Registration successful!"})
    return jsonify({"success": False, "message": message}), 400


@app.route("/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    session.pop("username", None)
    flash("You have been successfully logged out.", "info")
    return redirect(url_for("login"))


def sync_assessments_with_live_weather(username):
    if USE_MONGO:
        try:
            records = list(mongo_db.assessments.find({"username": username}))
            for r in records:
                company_name = r.get("company_name")
                location = r.get("location")
                industry = r.get("industry")
                revenue = r.get("revenue")
                renewable_energy = r.get("renewable_energy")
                weather_data, weather_city = get_live_weather(company_name, location)
                updated_results = calculate_climate_risk(
                    company_name=company_name,
                    location=location,
                    industry=industry,
                    revenue=revenue,
                    renewable_energy=renewable_energy,
                    weather_data=weather_data,
                )
                updated_results["username"] = username
                updated_results["created_at"] = r.get("created_at")
                mongo_db.assessments.replace_one({"_id": r["_id"]}, updated_results)
        except Exception as e:
            logger.error(f"Error syncing assessments with weather in Mongo: {e}")
    else:
        try:
            conn = get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT id, data, created_at FROM assessments WHERE username = ?",
                (username,),
            )
            rows = cursor.fetchall()
            for row in rows:
                data = json.loads(row["data"])
                company_name = data.get("company_name")
                location = data.get("location")
                industry = data.get("industry")
                revenue = data.get("revenue")
                renewable_energy = data.get("renewable_energy")
                created_at = row["created_at"]
                weather_data, weather_city = get_live_weather(company_name, location)
                updated_results = calculate_climate_risk(
                    company_name=company_name,
                    location=location,
                    industry=industry,
                    revenue=revenue,
                    renewable_energy=renewable_energy,
                    weather_data=weather_data,
                )
                updated_results["username"] = username
                updated_results["created_at"] = created_at
                cursor.execute(
                    "UPDATE assessments SET risk_category = ?, data = ? WHERE id = ?",
                    (
                        updated_results["risk_category"],
                        json.dumps(updated_results),
                        row["id"],
                    ),
                )
            conn.commit()
            conn.close()
        except Exception as e:
            logger.error(f"Error syncing assessments with weather in SQLite: {e}")


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))
    username = session["username"]
    sync_assessments_with_live_weather(username)
    latest = None
    history = []
    if USE_MONGO:
        records = list(
            mongo_db.assessments.find({"username": username})
            .sort("created_at", -1)
            .limit(5)
        )
        for r in records:
            r["id"] = str(r["_id"])
            del r["_id"]
        history = records
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM assessments WHERE username = ? ORDER BY datetime(created_at) DESC LIMIT 5",
            (username,),
        )
        rows = cursor.fetchall()
        conn.close()
        for row in rows:
            doc = json.loads(row["data"])
            doc["id"] = str(row["id"])
            history.append(doc)
    if history:
        latest = history[0]
    gsi_class = "gsi-low"
    if latest:
        gsi_val = latest.get("gsi_score", 0)
        if gsi_val >= 70:
            gsi_class = "gsi-high"
        elif gsi_val >= 40:
            gsi_class = "gsi-mod"
    return render_template(
        "dashboard.html",
        active_page="dashboard",
        latest=latest,
        history=history,
        gsi_class=gsi_class,
    )


@app.route("/assess", methods=["GET", "POST"])
def assess():
    if "user_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))
    username = session["username"]
    if request.method == "POST":
        company_name = str(request.form.get("company_name", "")).strip()
        location = str(request.form.get("location", "Inland")).strip()
        industry = str(request.form.get("industry", "IT Services")).strip()
        allowed_locations = {"Inland", "Coastal", "Flood Prone", "Drought Prone"}
        allowed_industries = {
            "IT Services",
            "Retail",
            "Logistics",
            "Agriculture",
            "Manufacturing",
        }
        if not company_name or len(company_name) > 100:
            flash(
                "Company Name is required and must be under 100 characters.", "danger"
            )
            return render_template(
                "assessment.html",
                active_page="assess",
                company_name=company_name,
                location=location,
                industry=industry,
            )
        if location not in allowed_locations:
            flash("Invalid location exposure selection.", "danger")
            return render_template(
                "assessment.html",
                active_page="assess",
                company_name=company_name,
                location=location,
                industry=industry,
            )
        if industry not in allowed_industries:
            flash("Invalid industry sector classification.", "danger")
            return render_template(
                "assessment.html",
                active_page="assess",
                company_name=company_name,
                location=location,
                industry=industry,
            )
        try:
            revenue_val = request.form.get("revenue", "0")
            revenue = float(revenue_val)
            if revenue < 0:
                flash("Revenue cannot be negative.", "danger")
                return render_template(
                    "assessment.html",
                    active_page="assess",
                    company_name=company_name,
                    location=location,
                    industry=industry,
                    revenue=revenue_val,
                )
            if revenue > 1e15:
                flash("Revenue scale is too large.", "danger")
                return render_template(
                    "assessment.html",
                    active_page="assess",
                    company_name=company_name,
                    location=location,
                    industry=industry,
                    revenue=revenue_val,
                )
        except ValueError:
            flash("Revenue must be a valid number.", "danger")
            return render_template(
                "assessment.html",
                active_page="assess",
                company_name=company_name,
                location=location,
                industry=industry,
                revenue=revenue_val,
            )
        try:
            renewable_val = request.form.get("renewable_energy", "0")
            renewable_energy = float(renewable_val)
            if renewable_energy < 0 or renewable_energy > 100:
                flash(
                    "Renewable Energy percentage must be between 0 and 100.", "danger"
                )
                return render_template(
                    "assessment.html",
                    active_page="assess",
                    company_name=company_name,
                    location=location,
                    industry=industry,
                    revenue=revenue,
                    renewable_energy=renewable_val,
                )
        except ValueError:
            flash("Renewable Energy must be a valid number.", "danger")
            return render_template(
                "assessment.html",
                active_page="assess",
                company_name=company_name,
                location=location,
                industry=industry,
                revenue=revenue,
                renewable_energy=renewable_val,
            )
        weather_data, weather_city = get_live_weather(company_name, location)
        results = calculate_climate_risk(
            company_name=company_name,
            location=location,
            industry=industry,
            revenue=revenue,
            renewable_energy=renewable_energy,
            weather_data=weather_data,
        )
        assessment_id = None
        if USE_MONGO:
            results["username"] = username
            results["created_at"] = datetime.now()
            res = mongo_db.assessments.insert_one(results)
            assessment_id = str(res.inserted_id)
        else:
            results["username"] = username
            created_at_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            results["created_at"] = created_at_str
            conn = get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO assessments (username, company_name, risk_category, data, created_at) VALUES (?, ?, ?, ?, ?)",
                (
                    username,
                    company_name,
                    results["risk_category"],
                    json.dumps(results),
                    created_at_str,
                ),
            )
            conn.commit()
            assessment_id = str(cursor.lastrowid)
            conn.close()
        flash("Climate Risk Assessment completed successfully!", "success")
        return redirect(url_for("results", id=assessment_id))
    return render_template("assessment.html", active_page="assess")


@app.route("/results/<id>")
def results(id):
    if "user_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))
    username = session["username"]
    assessment = None
    if USE_MONGO:
        try:
            doc = mongo_db.assessments.find_one(
                {"_id": ObjectId(id), "username": username}
            )
            if doc:
                doc["id"] = str(doc["_id"])
                del doc["_id"]
                assessment = doc
        except Exception:
            pass
    else:
        try:
            conn = get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM assessments WHERE id = ? AND username = ?",
                (id, username),
            )
            row = cursor.fetchone()
            conn.close()
            if row:
                doc = json.loads(row["data"])
                doc["id"] = str(row["id"])
                assessment = doc
        except Exception:
            pass
    if not assessment:
        flash("Assessment record not found.", "danger")
        return redirect(url_for("dashboard"))
    return render_template("results.html", assessment=assessment, active_page="history")


@app.route("/history")
def history():
    if "user_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))
    username = session["username"]
    sync_assessments_with_live_weather(username)
    search_query = request.args.get("search", "").strip()
    risk_category = request.args.get("risk_category", "All")
    records = []
    if USE_MONGO:
        query = {"username": username}
        if search_query:
            query["company_name"] = {"$regex": search_query, "$options": "i"}
        if risk_category and risk_category != "All":
            query["risk_category"] = risk_category
        docs = list(mongo_db.assessments.find(query).sort("created_at", -1))
        for d in docs:
            d["id"] = str(d["_id"])
            del d["_id"]
            records.append(d)
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        sql = "SELECT * FROM assessments WHERE username = ?"
        params = [username]
        if search_query:
            sql += " AND company_name LIKE ?"
            params.append(f"%{search_query}%")
        if risk_category and risk_category != "All":
            sql += " AND risk_category = ?"
            params.append(risk_category)
        sql += " ORDER BY datetime(created_at) DESC"
        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall()
        conn.close()
        for row in rows:
            doc = json.loads(row["data"])
            doc["id"] = str(row["id"])
            records.append(doc)
    return render_template(
        "history.html",
        active_page="history",
        records=records,
        search_query=search_query,
        risk_category=risk_category,
    )


@app.route("/download-pdf/<id>")
def download_pdf(id):
    if "user_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))
    username = session["username"]
    assessment = None
    if USE_MONGO:
        try:
            doc = mongo_db.assessments.find_one(
                {"_id": ObjectId(id), "username": username}
            )
            if doc:
                doc["id"] = str(doc["_id"])
                del doc["_id"]
                assessment = doc
        except Exception:
            pass
    else:
        try:
            conn = get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM assessments WHERE id = ? AND username = ?",
                (id, username),
            )
            row = cursor.fetchone()
            conn.close()
            if row:
                doc = json.loads(row["data"])
                doc["id"] = str(row["id"])
                assessment = doc
        except Exception:
            pass
    if not assessment:
        flash("Assessment record not found.", "danger")
        return redirect(url_for("dashboard"))
    pdf_bytes = generate_pdf_report(assessment)
    company_name_safe = assessment.get("company_name", "Report").replace(" ", "_")
    filename = f"ClimateRisk_Insight_Report_{company_name_safe}_{datetime.now().strftime('%Y%m%d')}.pdf"
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@app.route("/delete-assessment/<id>", methods=["POST"])
def delete_assessment_route(id):
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    username = session["username"]
    success = False
    if USE_MONGO:
        try:
            res = mongo_db.assessments.delete_one(
                {"_id": ObjectId(id), "username": username}
            )
            success = res.deleted_count > 0
        except Exception:
            pass
    else:
        try:
            conn = get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM assessments WHERE id = ? AND username = ?", (id, username)
            )
            count = cursor.rowcount
            conn.commit()
            conn.close()
            success = count > 0
        except Exception:
            pass
    if success:
        return jsonify(
            {"success": True, "message": "Assessment record deleted successfully."}
        )
    return jsonify({"success": False, "message": "Failed to delete record."}), 400


@app.route("/analytics")
def analytics():
    if "user_id" not in session:
        flash("Please log in to access this page.", "warning")
        return redirect(url_for("login"))
    username = session["username"]
    sync_assessments_with_live_weather(username)
    records = []
    if USE_MONGO:
        docs = list(
            mongo_db.assessments.find({"username": username}).sort("created_at", 1)
        )
        for d in docs:
            d["id"] = str(d["_id"])
            del d["_id"]
            records.append(d)
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM assessments WHERE username = ? ORDER BY datetime(created_at) ASC",
            (username,),
        )
        rows = cursor.fetchall()
        conn.close()
        for row in rows:
            doc = json.loads(row["data"])
            doc["id"] = str(row["id"])
            records.append(doc)
    risk_distribution = {"Low Risk": 0, "Moderate Risk": 0, "High Risk": 0}
    monthly_trend = {}
    industry_scores = {}
    factor_averages = {
        "Location Risk": 0,
        "Industry Risk": 0,
        "Revenue Exposure": 0,
        "Renewable Energy Offset": 0,
    }
    for r in records:
        cat = r.get("risk_category", "Low Risk")
        risk_distribution[cat] = risk_distribution.get(cat, 0) + 1
        dt = r.get("created_at")
        if dt:
            if isinstance(dt, datetime):
                month_key = dt.strftime("%Y-%m")
            else:
                month_key = str(dt)[:7]
            monthly_trend[month_key] = monthly_trend.get(month_key, 0) + 1
        ind = r.get("industry", "IT Services")
        score = r.get("climate_score", 0)
        if ind not in industry_scores:
            industry_scores[ind] = []
        industry_scores[ind].append(score)
        loc = r.get("location", "")
        if loc == "Coastal":
            factor_averages["Location Risk"] += 30
        elif loc == "Flood Prone":
            factor_averages["Location Risk"] += 25
        elif loc == "Drought Prone":
            factor_averages["Location Risk"] += 20
        elif loc == "Inland":
            factor_averages["Location Risk"] += 5
        if ind == "Agriculture":
            factor_averages["Industry Risk"] += 20
        elif ind == "Manufacturing":
            factor_averages["Industry Risk"] += 15
        elif ind == "Logistics":
            factor_averages["Industry Risk"] += 10
        elif ind == "Retail":
            factor_averages["Industry Risk"] += 5
        elif ind == "IT Services":
            factor_averages["Industry Risk"] += 2
        rev = r.get("revenue", 0)
        if rev > 10000000:
            factor_averages["Revenue Exposure"] += 10
        ren = r.get("renewable_energy", 0)
        if ren > 50:
            factor_averages["Renewable Energy Offset"] += 15
    ind_labels = []
    ind_data = []
    for k, v in industry_scores.items():
        ind_labels.append(k)
        ind_data.append(round(sum(v) / len(v), 1))
    monthly_labels = sorted(list(monthly_trend.keys()))
    monthly_data = [monthly_trend[m] for m in monthly_labels]
    record_count = len(records) or 1
    factor_labels = list(factor_averages.keys())
    factor_data = [round(factor_averages[f] / record_count, 1) for f in factor_labels]
    import time

    if request.args.get("json") == "true":
        drift = 0.5 * math.sin(time.time())
        ind_data = [max(0.0, min(100.0, round(x + drift, 1))) for x in ind_data]
        factor_data = [max(0.0, min(100.0, round(x - drift, 1))) for x in factor_data]
    analytics_data = {
        "risk_dist_labels": list(risk_distribution.keys()),
        "risk_dist_data": list(risk_distribution.values()),
        "monthly_labels": monthly_labels,
        "monthly_data": monthly_data,
        "industry_labels": ind_labels,
        "industry_data": ind_data,
        "factor_labels": factor_labels,
        "factor_data": factor_data,
    }
    if request.args.get("json") == "true":
        return jsonify(
            {
                "success": True,
                "analytics_data": analytics_data,
                "has_records": len(records) > 0,
            }
        )
    return render_template(
        "analytics.html",
        active_page="analytics",
        analytics_data=analytics_data,
        has_records=len(records) > 0,
    )


@app.route("/api/live-weather")
@limiter.limit("60 per minute")
def api_live_weather():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Unauthorized"}), 401
    company = request.args.get("company", "").strip()
    location = request.args.get("location", "Inland").strip()
    weather_data, city = get_live_weather(company, location)
    return jsonify(
        {
            "success": True,
            "city": city,
            "temp": weather_data["temp"],
            "humidity": weather_data["humidity"],
            "precipitation": weather_data["precipitation"],
            "wind_speed": weather_data["wind_speed"],
            "simulated": weather_data["simulated"],
        }
    )


if __name__ == "__main__":
    app.run(debug=True, port=5001)
