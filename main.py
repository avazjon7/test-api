from flask import Flask, request
import requests, re, sys, time, threading, os, logging
from signal import signal, SIGINT, SIGTERM
from dotenv import load_dotenv

# ==============================
#  CONFIGURATION
# ==============================
load_dotenv()  #импорируем из .env, так удобнее менять линк
PUBLIC_URL = os.getenv("PUBLIC_URL", "https://silent-terms-try.loca.lt")
API_URL = os.getenv("API_URL", "https://test.icorp.uz/interview.php")
PORT = int(os.getenv("PORT", 5050))

# ==============================
#  LOGGING
# ==============================
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
log = logging.getLogger("iCorp")

# ==============================
#  GLOBALS
# ==============================
app = Flask(__name__)
part1 = None
part2 = None
lock = threading.Lock()


# ==============================
#  HELPER
# ==============================
def try_finish():
    """Если обе части готовы — склеиваем и делаем финальный запрос."""
    global part1, part2, last_code, last_final
    with lock:
        if part1 and part2 and part1.strip() and part2.strip():
            code = f"{part1.strip()}{part2.strip()}"
            log.info(f"🔗 Объединённый код: {code}")
            try:
                resp = requests.get(API_URL, params={"code": code}, timeout=15)
                if resp.ok:
                    # Сохраняем для веб-вывода
                    last_code = code
                    last_final = resp.text

                    log.info(f"✅ Финальный ответ: {resp.text}")

                    print("\n=== RESULT ===")
                    print(f"COMBINED_CODE={code}")
                    print(f"FINAL_MESSAGE={resp.text}")
                    print("==============\n")
                else:
                    log.error(f"❌ Финальный GET ошибка ({resp.status_code}): {resp.text}")
            except Exception as e:
                log.error(f"Ошибка финального запроса: {e}")


# ==============================
#  SERVER
# ==============================
@app.route("/second_part", methods=["POST"])
def receive_part2():
    """Принимаем вторую часть кода от iCorp."""
    global part2
    data = request.json or {}
    part2 = data.get("part2")
    if not part2:
        log.warning(f"Некорректный payload: {data}")
    else:
        log.info(f"📦 Получена часть 2: {part2}")
    try_finish()
    return "OK"


def run_server():
    """Запуск Flask в отдельном потоке."""
    log.info(f"🌐 Flask сервер запущен на 0.0.0.0:{PORT}")
    app.run(host="0.0.0.0", port=PORT)


# ==============================
#  CLIENT
# ==============================
def fetch_part1_with_retries(max_attempts=6, base_delay=3):
    """Тянем part1 с ретраями и терпением к 504/таймаутам."""
    global part1
    payload = {"msg": "Hello from Avazjon", "url": f"{PUBLIC_URL}/second_part"}

    for attempt in range(1, max_attempts + 1):
        log.info(f"🚀 Попытка {attempt}: POST -> {API_URL}")
        try:
            resp = requests.post(API_URL, json=payload, timeout=25)
            text = resp.text.strip()
            log.info(f"Ответ API (status={resp.status_code}): {text[:200]}{'...' if len(text) > 200 else ''}")

            # Пытаемся как JSON
            try:
                data = resp.json()
                if data.get("part1"):
                    part1 = data["part1"]
                    log.info(f"✅ Первая часть кода (JSON): {part1}")
                    try_finish()
                    return
            except Exception:
                pass

            # Или через regex (если пришёл HTML)
            m = re.search(r'"part1"\s*:\s*"([^"]+)"', text)
            if m:
                part1 = m.group(1)
                log.info(f"✅ Первая часть кода (regex): {part1}")
                try_finish()
                return

        except (requests.exceptions.ReadTimeout, requests.exceptions.ConnectionError) as e:
            log.warning(f"⚠️ Проблема соединения: {e}")
        except Exception as e:
            log.error(f"Ошибка POST-запроса: {e}")

        delay = base_delay * attempt
        log.info(f"⏳ Ждём {delay} секунд и повторяем...")
        time.sleep(delay)

    log.error("❌ Не удалось получить part1 после нескольких попыток.")


# ==============================
#  MAIN
# ==============================
def handle_exit(*_):
    log.info("🛑 Остановка сервера...")
    sys.exit(0)


if __name__ == "__main__":
    signal(SIGINT, handle_exit)
    signal(SIGTERM, handle_exit)

    # 1) Поднимаем сервер заранее
    threading.Thread(target=run_server, daemon=True).start()
    time.sleep(1.5)

    # 2) Запрашиваем первую часть
    fetch_part1_with_retries()

    # 3) Держим процесс живым
    while True:
        time.sleep(60)
