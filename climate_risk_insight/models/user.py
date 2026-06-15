import sqlite3
from datetime import datetime
import pymongo
from werkzeug.security import generate_password_hash, check_password_hash
import models

def save_user(username, email, password):
    created_at = datetime.utcnow()
    password_hash = generate_password_hash(password)
    if models.USE_MONGO:
        try:
            models.db.users.insert_one({
                "username": username,
                "email": email,
                "password_hash": password_hash,
                "created_at": created_at
            })
            return True, "Registration successful."
        except pymongo.errors.DuplicateKeyError as e:
            err_msg = str(e)
            if "username" in err_msg:
                return False, "Username already exists."
            return False, "Email address already registered."
        except Exception as e:
            return False, f"Database error: {str(e)}"
    else:
        conn = models.get_sqlite_conn()
        cursor = conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO users (username, email, password_hash, created_at) VALUES (?, ?, ?, ?)",
                (username, email, password_hash, created_at.strftime("%Y-%m-%d %H:%M:%S"))
            )
            conn.commit()
            return True, "Registration successful."
        except sqlite3.IntegrityError as e:
            err_msg = str(e).lower()
            if "username" in err_msg:
                return False, "Username already exists."
            return False, "Email address already registered."
        except Exception as e:
            return False, f"Database error: {str(e)}"
        finally:
            conn.close()

def get_user_by_username(username):
    if models.USE_MONGO:
        try:
            user = models.db.users.find_one({"username": username})
            if user:
                user["_id"] = str(user["_id"])
            return user
        except Exception:
            return None
    else:
        try:
            conn = models.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception:
            return None

def get_user_by_email(email):
    if models.USE_MONGO:
        try:
            user = models.db.users.find_one({"email": email})
            if user:
                user["_id"] = str(user["_id"])
            return user
        except Exception:
            return None
    else:
        try:
            conn = models.get_sqlite_conn()
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception:
            return None

def authenticate_user(username_or_email, password):
    if "@" in username_or_email:
        user = get_user_by_email(username_or_email)
    else:
        user = get_user_by_username(username_or_email)
        
    if user and check_password_hash(user["password_hash"], password):
        return user
    return None

