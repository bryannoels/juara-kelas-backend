import os
from datetime import date as Date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from dotenv import load_dotenv

load_dotenv()

TZ = ZoneInfo("Asia/Jakarta")

def get_bool_env(name: str, default: bool = False) -> bool:
    value = os.getenv(name)

    if value is None:
        return default

    return value.strip().lower() in {"true", "1", "yes", "on"}

# Infrastructure
FIRESTORE_DB = os.getenv("FIRESTORE_DB", "juara-kelas")
SERVICE_ACCOUNT_PATH = os.getenv("SERVICE_ACCOUNT_PATH", "serviceAccountKey.json")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
PLANNER_THINKING = os.getenv("PLANNER_THINKING", "low")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "")
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:5173")
CORS_ORIGINS = [o.strip() for o in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
COOKIE_SECURE = get_bool_env("COOKIE_SECURE", False)

# Gemini
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
MATERIAL_MAX_BYTES = 5 * 1024 * 1024
CHUNK_CHARS = 800
CHUNK_OVERLAP = 100
RETRIEVAL_TOP_K = 5
ALLOWED_MATERIAL_EXT = {".txt", ".md", ".pptx", ".pdf"}
OCR_MODEL = os.getenv("GEMINI_OCR_MODEL", "gemini-3.5-flash-lite")
OCR_MAX_PAGES = int(os.getenv("OCR_MAX_PAGES", "40"))  # cost guard per upload


# Auth
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
ADMIN_TOKEN_SECRET = os.getenv("ADMIN_TOKEN_SECRET", "")
ADMIN_TOKEN_TTL = 12 * 3600
CRON_SECRET = os.getenv("CRON_SECRET", "")
DEMO_STUDENT_ID = os.getenv("DEMO_STUDENT_ID", "")

# Quiz rules (all Asia/Jakarta)
QUIZ_OPEN_HOUR = 12        # magic links go out at 12:00, quiz opens then
QUIZ_CLOSE_HOUR = 1        # next day at 01:00
TIME_LIMIT = timedelta(minutes=60)
PLAN_HORIZON_DAYS = 14
MAX_PLAN_ATTEMPTS = 3
CRON_LOOKBACK = timedelta(hours=3)  # a job missed for longer than this is not retried

# Question limits and workload
MIN_QUESTIONS = 5
MAX_QUESTIONS_TOTAL = 50
QUESTIONS_PER_CALL = 10                 # Gemini call size during generation
HITUNGAN_SUBJECTS = {"matematika", "fisika", "kimia", "akuntansi"}
MINUTES_PER_Q_HAFALAN = 1.0
MINUTES_PER_Q_HITUNGAN = 2.5
DAILY_WORKLOAD_MINUTES = 50             # 50 hafalan, or 20 hitungan, or a mix
JOB_MAX_ATTEMPTS = 3
JOB_START_DELAY_SECONDS = (30, 50)          # random wait before the first attempt
JOB_RETRY_BASE_SECONDS = 300                # 5 minutes
JOB_RETRY_JITTER_SECONDS = (10, 20)         # random extra on each retry

# Telegram
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "")
TELEGRAM_WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "")

# Pub/Sub (event-driven work)
PUBSUB_PROJECT_ID = os.getenv("PUBSUB_PROJECT_ID", "bryannoels-juara-kelas")
PUBSUB_TOPIC_GENERATE = os.getenv("PUBSUB_TOPIC_GENERATE", "quiz-generate")
PUBSUB_TOPIC_SUBMITTED = os.getenv("PUBSUB_TOPIC_SUBMITTED", "quiz-submitted")
PUBSUB_INVOKER_EMAIL = os.getenv("PUBSUB_INVOKER_EMAIL", "pubsub-invoker@bryannoels-juara-kelas.iam.gserviceaccount.com")
PUBSUB_AUDIENCE = os.getenv("PUBSUB_AUDIENCE", "")  # set to the Cloud Run URL
GENERATE_VIA_QUEUE = get_bool_env("GENERATE_VIA_QUEUE", False)
SUBMIT_VIA_QUEUE = get_bool_env("SUBMIT_VIA_QUEUE", False)

def now_wib() -> datetime:
    return datetime.now(TZ)

def active_quiz_date(now: datetime) -> Date:
    """The quiz that is live right now. Before 01:00 it is still yesterday's quiz."""
    return now.date() if now.hour >= QUIZ_CLOSE_HOUR else now.date() - timedelta(days=1)


def quiz_open_at(quiz_date: Date) -> datetime:
    return datetime.combine(quiz_date, time(QUIZ_OPEN_HOUR), tzinfo=TZ)


def quiz_close_at(quiz_date: Date) -> datetime:
    return datetime.combine(quiz_date + timedelta(days=1), time(QUIZ_CLOSE_HOUR), tzinfo=TZ)


def session_expiry(now: datetime) -> datetime:
    return quiz_close_at(active_quiz_date(now))

def is_hitungan(subject: str) -> bool:
    return subject.strip().lower() in HITUNGAN_SUBJECTS
