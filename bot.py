

import os
import json
import time
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL = "mhi4567"
STREAM_URL = f"https://www.twitch.tv/{CHANNEL}"
IMAGE_URL = os.getenv("STREAM_IMAGE_URL", "")

API = f"https://api.telegram.org/bot{BOT_TOKEN}"

SUBSCRIBERS_FILE = "subscribers.json"
STATE_FILE = "state.json"

def load_json(path, default):
    try:
        with open(path, "r") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f)

subscribers = set(load_json(SUBSCRIBERS_FILE, []))
state = load_json(STATE_FILE, {"live": False})
offset = 0

def telegram(method, data=None, timeout=20):
    response = requests.post(
        f"{API}/{method}",
        json=data or {},
        timeout=timeout
    )
    response.raise_for_status()
    result = response.json()
    if not result.get("ok"):
        raise RuntimeError(result)
    return result["result"]

def send_notification(chat_id, test=False):
    if test:
        caption = (
            "🧪 ТЕСТОВОЕ УВЕДОМЛЕНИЕ\n\n"
            "Бот Mhi4567 LIVE BOT работает!\n"
            "Скоро увидимся на стриме 🔥"
        )
    else:
        caption = (
            "🔴 MHI4567 НАЧАЛ СТРИМ!\n\n"
            "🔥 Братва, залетайте на трансляцию!\n"
            "Жду вас на Twitch ❤️"
        )

    keyboard = {
        "inline_keyboard": [[
            {"text": "▶️ СМОТРЕТЬ СТРИМ", "url": STREAM_URL}
        ]]
    }

    if IMAGE_URL:
        telegram("sendPhoto", {
            "chat_id": chat_id,
            "photo": IMAGE_URL,
            "caption": caption,
            "reply_markup": keyboard
        })
    else:
        telegram("sendMessage", {
            "chat_id": chat_id,
            "text": caption,
            "reply_markup": keyboard
        })

def check_twitch():
    try:
        response = requests.get(
            STREAM_URL,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=20
        )
        response.raise_for_status()
        page = response.text

        if '"isLive":true' in page or '"isLive": true' in page:
            return True

        if '"isLive":false' in page or '"isLive": false' in page:
            return False

        return None
    except requests.RequestException as error:
        print("Ошибка проверки Twitch:", error)
        return None

def handle_updates():
    global offset

    updates = telegram("getUpdates", {
        "offset": offset,
        "timeout": 25,
        "allowed_updates": ["message"]
    }, timeout=35)

    for update in updates:
        offset = update["update_id"] + 1
        message = update.get("message", {})
        chat = message.get("chat", {})
        chat_id = chat.get("id")
        text = message.get("text", "").strip()

        if not chat_id:
            continue

        if text == "/start":
            subscribers.add(chat_id)
            save_json(SUBSCRIBERS_FILE, list(subscribers))
            telegram("sendMessage", {
                "chat_id": chat_id,
                "text": (
                    "🔥 Добро пожаловать в Mhi4567 LIVE BOT!\n\n"
                    "Теперь ты будешь получать уведомления "
                    "о начале моих стримов.\n\n"
                    "/test — проверить уведомление\n"
                    "/stop — отписаться"
                )
            })

        elif text == "/stop":
            subscribers.discard(chat_id)
            save_json(SUBSCRIBERS_FILE, list(subscribers))
            telegram("sendMessage", {
                "chat_id": chat_id,
                "text": "Ты отписался от уведомлений. Чтобы вернуться, напиши /start."
            })

        elif text == "/test":
            send_notification(chat_id, test=True)

def check_stream():
    live = check_twitch()

    if live is None:
        return

    was_live = state.get("live", False)

    if live and not was_live:
        print("Обнаружен новый эфир!")
        for chat_id in list(subscribers):
            try:
                send_notification(chat_id)
            except Exception as error:
                print("Ошибка отправки:", chat_id, error)

        state["live"] = True
        save_json(STATE_FILE, state)

    elif not live and was_live:
        print("Стрим завершён.")
        state["live"] = False
        save_json(STATE_FILE, state)

print("Mhi4567 LIVE BOT запущен!")

# Удаляем старый webhook для работы через polling
telegram("deleteWebhook", {"drop_pending_updates": False})

last_check = 0

while True:
    try:
        handle_updates()

        if time.time() - last_check >= 60:
            check_stream()
            last_check = time.time()

    except Exception as error:
        print("Ошибка:", error)
        time.sleep(5)
