import os
from dotenv import load_dotenv

# Load environment variables from .env in the root directory
base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(base_dir, '.env'))

class Config:
    FLASK_ENV = os.environ.get("FLASK_ENV", "production")
    SECRET_KEY = os.environ.get("SECRET_KEY")
    if not SECRET_KEY:
        if FLASK_ENV == "production":
            raise RuntimeError("CRITICAL SECURITY ERROR: SECRET_KEY must be set in production environment!")
        else:
            SECRET_KEY = "climaterisk_insight_dev_fallback_secret_key_9942"
            
    MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017/")
    DB_NAME = os.environ.get("DB_NAME", "climaterisk_db")

