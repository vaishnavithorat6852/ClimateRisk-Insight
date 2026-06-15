import os

import json

import sqlite3

from datetime import datetime

import pymongo

from pymongo.errors import ServerSelectionTimeoutError

from bson.objectid import ObjectId

from config import Config

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "climaterisk.db")

_mongo_client = None

_mongo_db = None

USE_MONGO = False

try:
    _mongo_client = pymongo.MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=1500)
    _mongo_client.server_info()
    _mongo_db = _mongo_client[Config.DB_NAME]
    USE_MONGO = True
    print("ClimateRisk Database: Connected to MongoDB successfully.")

except Exception as e:
    print(
        f"ClimateRisk Database: MongoDB not available. Falling back to SQLite. Reason: {e}"
    )
    USE_MONGO = False


def get_sqlite_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    if USE_MONGO:
        _mongo_db.users.create_index("username", unique=True)
        _mongo_db.users.create_index("email", unique=True)
        print("ClimateRisk Database: MongoDB collections and indexes verified.")
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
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
        print("ClimateRisk Database: SQLite schemas initialized successfully.")


init_db()


def save_user(username, email, password_hash):
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    if USE_MONGO:
        try:
            _mongo_db.users.insert_one(
                {
                    "username": username,
                    "email": email,
                    "password": password_hash,
                    "created_at": created_at,
                }
            )
            return True, "Registration successful."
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
                "INSERT INTO users (username, email, password, created_at) VALUES (?, ?, ?, ?)",
                (username, email, password_hash, created_at),
            )
            conn.commit()
            return True, "Registration successful."
        except sqlite3.IntegrityError as e:
            err_msg = str(e)
            if "username" in err_msg or "users.username" in err_msg:
                return False, "Username already exists."
            return False, "Email address already registered."
        finally:
            conn.close()


def get_user_by_username(username):
    if USE_MONGO:
        user = _mongo_db.users.find_one({"username": username})
        if user:
            user["_id"] = str(user["_id"])
        return user
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None


def get_user_by_email(email):
    if USE_MONGO:
        user = _mongo_db.users.find_one({"email": email})
        if user:
            user["_id"] = str(user["_id"])
        return user
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None


def save_assessment(username, data):
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    data["created_at"] = created_at
    data["username"] = username
    company_name = data.get("company_name", "").strip()
    risk_category = data.get("risk_category", "Low Risk").strip()
    if USE_MONGO:
        result = _mongo_db.assessments.insert_one(data)
        return str(result.inserted_id)
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO assessments (username, company_name, risk_category, data, created_at) VALUES (?, ?, ?, ?, ?)",
            (username, company_name, risk_category, json.dumps(data), created_at),
        )
        conn.commit()
        last_id = cursor.lastrowid
        conn.close()
        return str(last_id)


def get_assessment_by_id(username, assessment_id):
    if USE_MONGO:
        try:
            doc = _mongo_db.assessments.find_one(
                {"_id": ObjectId(assessment_id), "username": username}
            )
            if doc:
                doc["id"] = str(doc["_id"])
                del doc["_id"]
                return doc
            return None
        except Exception:
            return None
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM assessments WHERE id = ? AND username = ?",
            (assessment_id, username),
        )
        row = cursor.fetchone()
        conn.close()
        if row:
            doc = json.loads(row["data"])
            doc["id"] = str(row["id"])
            return doc
        return None


def get_latest_assessment(username):
    if USE_MONGO:
        res = (
            _mongo_db.assessments.find({"username": username})
            .sort("created_at", pymongo.DESCENDING)
            .limit(1)
        )
        res_list = list(res)
        if res_list:
            doc = res_list[0]
            doc["id"] = str(doc["_id"])
            del doc["_id"]
            return doc
            return doc
        return None
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM assessments WHERE username = ? ORDER BY datetime(created_at) DESC LIMIT 1",
            (username,),
        )
        row = cursor.fetchone()
        conn.close()
        if row:
            doc = json.loads(row["data"])
            doc["id"] = str(row["id"])
            return doc
        return None


def get_assessments_history(username, limit=100, search_query=None, risk_category=None):
    if USE_MONGO:
        query = {"username": username}
        if search_query:
            query["company_name"] = {"$regex": search_query, "$options": "i"}
        if risk_category and risk_category != "All":
            query["risk_category"] = risk_category
        res = (
            _mongo_db.assessments.find(query)
            .sort("created_at", pymongo.DESCENDING)
            .limit(limit)
        )
        results = []
        for doc in res:
            doc["id"] = str(doc["_id"])
            del doc["_id"]
            results.append(doc)
        return results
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
        sql += " ORDER BY datetime(created_at) DESC LIMIT ?"
        params.append(limit)
        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall()
        conn.close()
        results = []
        for row in rows:
            doc = json.loads(row["data"])
            doc["id"] = str(row["id"])
            results.append(doc)
        return results


def delete_assessment(username, assessment_id):
    if USE_MONGO:
        try:
            res = _mongo_db.assessments.delete_one(
                {"_id": ObjectId(assessment_id), "username": username}
            )
            return res.deleted_count > 0
        except Exception:
            return False
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "DELETE FROM assessments WHERE id = ? AND username = ?",
            (assessment_id, username),
        )
        count = cursor.rowcount
        conn.commit()
        conn.close()
        return count > 0


def get_all_assessments_for_analytics(username):
    if USE_MONGO:
        res = _mongo_db.assessments.find({"username": username}).sort(
            "created_at", pymongo.ASCENDING
        )
        results = []
        for doc in res:
            doc["id"] = str(doc["_id"])
            del doc["_id"]
            results.append(doc)
        return results
    else:
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM assessments WHERE username = ? ORDER BY datetime(created_at) ASC",
            (username,),
        )
        rows = cursor.fetchall()
        conn.close()
        results = []
        for row in rows:
            doc = json.loads(row["data"])
            doc["id"] = str(row["id"])
            results.append(doc)
        return results
