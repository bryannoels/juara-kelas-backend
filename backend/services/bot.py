from config import now_wib
from services import telegram
from services.notifications import schedule_text, status_text

HELP = (
    "Perintah:\n"
    "/schedule - jadwal kuis malam ini tiap siswa\n"
    "/status - streak tiap siswa\n"
    "/help - bantuan"
)


def handle_command(text: str) -> None:
    now = now_wib()
    cmd = text.split()[0].split("@")[0].lower()  # "/schedule@JuaraKelasBot" -> "/schedule"

    if cmd == "/schedule":
        reply = schedule_text(now)
    elif cmd == "/status":
        reply = status_text(now)
    elif cmd in ("/start", "/help"):
        reply = HELP
    else:
        reply = "Perintah tidak dikenal.\n\n" + HELP

    telegram.send(reply)