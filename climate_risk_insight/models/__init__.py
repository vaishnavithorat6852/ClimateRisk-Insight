import os
import sqlite3
import pymongo
from config import Config

client = None
db = None
USE_MONGO = False
DB_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "climaterisk.db")

def get_sqlite_conn():
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    global client, db, USE_MONGO
    try:
        client = pymongo.MongoClient(Config.MONGO_URI, serverSelectionTimeoutMS=1500)
        client.server_info()
        db = client[Config.DB_NAME]
        db.users.create_index("username", unique=True)
        db.users.create_index("email", unique=True)
        USE_MONGO = True
        print("ClimateRisk Database: Connected to MongoDB successfully.")
    except Exception as e:
        print(f"ClimateRisk Database: MongoDB not available. Falling back to SQLite. Reason: {e}")
        USE_MONGO = False
        
        conn = get_sqlite_conn()
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        ''')
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL,
                company_name TEXT NOT NULL,
                risk_category TEXT NOT NULL,
                data TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (username) REFERENCES users (username) ON DELETE CASCADE
            )
        ''')
        conn.commit()
        conn.close()
        print("ClimateRisk Database: SQLite schemas initialized successfully.")

