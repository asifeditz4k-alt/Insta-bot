import time
import json
import random
import os
from instabot import Bot

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                return json.load(f)
        except:
            return default
    return default

def save_json(path, data):
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

# Load settings from config.json
cfg = load_json("config.json", {})
USERNAME = cfg.get("username")
PASSWORD = cfg.get("password")
SPEED = float(cfg.get("speed", 5))
REPLY_COOLDOWN = int(cfg.get("reply_cooldown", 60))
MAX_REPLIES_PER_HOUR = int(cfg.get("max_replies_per_hour", 200))
WELCOME_TEMPLATE = cfg.get("welcome_message_template", "@{username}\nOr ek new bkl aa gya GC me 🤡")
DM_TEMPLATE = cfg.get("dm_reply_template", "@{username}\nMadarbord Tu Wapas Online Agya 🤡\nMade By @_x__asif")

if not USERNAME or not PASSWORD:
    print("Add username/password in config.json")
    exit(1)

FOLLOWERS_FILE = "processed_followers.json"
REPLIED_FILE = "last_replied.json"
HOURLY_FILE = "hourly_count.json"

processed_followers = set(load_json(FOLLOWERS_FILE, []))
last_replied = load_json(REPLIED_FILE, {})
hourly = load_json(HOURLY_FILE, {"hour_start": int(time.time()//3600*3600), "count": 0})

bot = Bot()
print("Logging in...")
bot.login(username=USERNAME, password=PASSWORD)
print("Bot started...")

def get_user_id(username):
    try:
        return bot.get_user_id_from_username(username)
    except:
        return None

def get_username(uid):
    try:
        return bot.get_username_from_user_id(uid)
    except:
        return None

def send_msg(text, user_id):
    try:
        bot.send_message(text, user_id)
        return True
    except:
        try:
            bot.send_message(user_id, text)
            return True
        except:
            return False

while True:
    try:
        now = int(time.time())
        current_hour = now // 3600 * 3600
        if hourly["hour_start"] != current_hour:
            hourly["hour_start"] = current_hour
            hourly["count"] = 0

        # Welcome new followers
        try:
            followers = bot.get_user_followers(USERNAME)
        except:
            followers = []
        for f in followers:
            if str(f) not in processed_followers:
                uname = get_username(f) or ""
                msg = WELCOME_TEMPLATE.format(username=uname)
                print(f"Welcome -> {uname}")
                if send_msg(msg, f):
                    processed_followers.add(str(f))
                    save_json(FOLLOWERS_FILE, list(processed_followers))
                time.sleep(1)

        # Check DMs
        try:
            inbox = bot.get_messages()
        except:
            inbox = []
        for msg in inbox:
            try:
                user_id = msg.get("user_id")
                uname = msg.get("username") or get_username(user_id)
                text = (msg.get("text") or "").lower()
                if not user_id:
                    continue

                # Limit per hour
                if hourly["count"] >= MAX_REPLIES_PER_HOUR:
                    continue

                last = int(last_replied.get(str(user_id), 0))
                if now - last >= REPLY_COOLDOWN:
                    reply = DM_TEMPLATE.format(username=uname)
                    print(f"DM reply -> {uname}")
                    if send_msg(reply, user_id):
                        last_replied[str(user_id)] = now
                        save_json(REPLIED_FILE, last_replied)
                        hourly["count"] += 1
                        save_json(HOURLY_FILE, hourly)

                if text.startswith("/ban"):
                    parts = text.split()
                    if len(parts) >= 2:
                        target = parts[1].lstrip("@")
                        print(f"Ban command for {target}")
                        bot.block(target)
                        send_msg(f"User @{target} banned ✅", user_id)
            except:
                continue

        time.sleep(SPEED + random.uniform(0.5, 2.0))
    except KeyboardInterrupt:
        print("Stopped by user.")
        break
    except Exception as e:
        print("Error:", e)
        time.sleep(5)