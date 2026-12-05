import os
import json
import requests

TOKEN = os.environ["BOT_TOKEN"]
CHANNEL = "mhi4567"
URL = f"https://www.twitch.tv/{CHANNEL}"
API = f"https://api.telegram.org/bot{TOKEN}"
IMAGE = os.getenv("STREAM_IMAGE_URL", "")

def load(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return default

def save(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f)

state = load("state.json", {"live": False, "offset": 0})
subscribers = set(load("subscribers.json", []))

def call(method, data=None):
    r = requests.post(API + "/" + method, json=data or {}, timeout=30)
    r.raise_for_status()
    result = r.json()
    if not result.get("ok"):
        raise RuntimeError(result)
    return result["result"]

def send(chat_id, test=False):
    caption = (
        "🧪 ТЕСТ! Mhi4567 LIVE BOT работает!"
        if test else
        "🔴 MHI4567 НАЧАЛ СТРИМ!\n\n🔥 Залетай на трансляцию!"
    )
    keyboard = {
        "inline_keyboard": [[
            {"text": "▶️ СМОТРЕТЬ СТРИМ", "url": URL}
        ]]
    }
    if IMAGE:
        call("sendPhoto", {
            "chat_id": chat_id,
            "photo": IMAGE,
            "caption": caption,
            "reply_markup": keyboard
        })
    else:
        call("sendMessage", {
            "chat_id": chat_id,
            "text": caption,
            "reply_markup": keyboard
        })

def check_twitch():
    try:
        r = requests.get(
            URL,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=20
        )
        r.raise_for_status()
        page = r.text
        if '"isLive":true' in page or '"isLive": true' in page:
            return True
        if '"isLive":false' in page or '"isLive": false' in page:
            return False
    except requests.RequestException as e:
        print("Twitch check error:", e)
    return None

# Telegram updates
call("deleteWebhook", {"drop_pending_updates": False})
updates = call("getUpdates", {
    "offset": state["offset"],
    "timeout": 0,
    "allowed_updates": ["message"]
})

for update in updates:
    state["offset"] = update["update_id"] + 1
    msg = update.get("message", {})
    chat_id = msg.get("chat", {}).get("id")
    command = msg.get("text", "").split()[0] if msg.get("text") else ""

    if not chat_id:
        continue

    if command == "/start":
        subscribers.add(chat_id)
        call("sendMessage", {
            "chat_id": chat_id,
            "text": "🔥 Ты подписан на уведомления Mhi4567!\n/test — тест\n/stop — отписаться"
        })
    elif command == "/stop":
        subscribers.discard(chat_id)
        call("sendMessage", {
            "chat_id": chat_id,
            "text": "Ты отписался от уведомлений."
        })
    elif command == "/test":
        send(chat_id, test=True)

save("subscribers.json", list(subscribers))

# Check Twitch once per workflow run
live = check_twitch()

if live is True and not state["live"]:
    print("New stream detected!")
    for chat_id in list(subscribers):
        try:
            send(chat_id)
        except Exception as e:
            print("Send error:", chat_id, e)
    state["live"] = True

elif live is False:
    state["live"] = False

save("state.json", state)
print("Mhi4567 check finished.")
