
import os
import time
import requests

BOT_TOKEN = os.environ["BOT_TOKEN"]
CHANNEL = "mhi4567"
CHAT_FILE = "subscribers.txt"
LIVE_URL = f"https://www.twitch.tv/{CHANNEL}"

def get_subscribers():
    try:
        with open(CHAT_FILE, "r") as f:
            return [x.strip() for x in f if x.strip()]
    except FileNotFoundError:
        return []

def is_live():
    try:
        url = f"https://www.twitch.tv/{CHANNEL}"
        response = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0"},
            timeout=15
        )
        return response.status_code == 200 and '"isLive":true' in response.text
    except requests.RequestException:
        return False

def send_message(chat_id):
    requests.post(
        f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage",
        json={
            "chat_id": chat_id,
            "text": "🔴 MHI4567 НАЧАЛ СТРИМ!\n\n🔥 Залетай на трансляцию!",
            "reply_markup": {
                "inline_keyboard": [[
                    {"text": "▶️ СМОТРЕТЬ СТРИМ", "url": LIVE_URL}
                ]]
            }
        },
        timeout=15
    )

while True:
    try:
        live = is_live()
        if live:
            print("Обнаружен эфир!")
        time.sleep(60)
    except Exception as e:
        print(e)
        time.sleep(60)

