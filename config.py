import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./buques.db")
SECRET_KEY = os.getenv("SECRET_KEY", "change-this-secret-before-deploying")
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@example.com")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "change-me")
ATELIER_NAME = os.getenv("ATELIER_NAME", "Flore Presentear")
HTTPS_ONLY = os.getenv("HTTPS_ONLY", "false").strip().lower() in {"1", "true", "yes"}
