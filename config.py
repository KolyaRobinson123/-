import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
OWNER_ID = int(os.getenv("OWNER_ID", "0"))
WEBAPP_URL = os.getenv("WEBAPP_URL", "").rstrip("/")
API_SECRET = os.getenv("API_SECRET", "change_me")

MEDIA_DIR = "media"
os.makedirs(MEDIA_DIR, exist_ok=True)

DB_PATH = "business_messages.db"
