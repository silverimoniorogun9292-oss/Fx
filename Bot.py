import telebot
import requests
import sqlite3
import time
import threading
from telebot import types

# ================= CONFIG =================

API_TOKEN = "8657229447:AAHlLvhrVvPHjWklusxDGeAK8QWyqj1swhg"
ADMIN_ID = 7577786472

bot = telebot.TeleBot(API_TOKEN, num_threads=100)

BASE_URL = "https://api.internal.temp-mail.io/api/v3/email"

# ================= DATABASE =================

def db():
    return sqlite3.connect("shadow_bot.db", check_same_thread=False)

def init_db():
    conn = db()
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS users (
        chat_id INTEGER PRIMARY KEY,
        email TEXT,
        gen_count INTEGER DEFAULT 0
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS history (
        chat_id INTEGER,
        email TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS stats (
        id INTEGER PRIMARY KEY,
        total INTEGER
    )
    """)

    cur.execute("""
    INSERT OR IGNORE INTO stats (id, total) VALUES (1, 0)
    """)

    conn.commit()
    conn.close()

# ================= API =================

def generate_email():
    try:
        r = requests.post(f"{BASE_URL}/new", timeout=10)
        return r.json() if r.status_code == 200 else None
    except:
        return None

def inbox(email):
    try:
        r = requests.get(f"{BASE_URL}/{email}/messages", timeout=10)
        return r.json() if r.status_code == 200 else []
    except:
        return []

# ================= KEYBOARD =================

def menu(user_id):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)

    kb.row("✨ Generate Email", "📥 Inbox")
    kb.row("📜 My Emails", "📊 Stats")

    # ✅ UPGRADE BUTTON
    kb.row("💎 Upgrade")

    kb.row("👨‍💻 Developer")

    if user_id == ADMIN_ID:
        kb.row("🛠 Admin Panel")

    return kb

# ================= START =================

@bot.message_handler(commands=['start'])
def start(message):

    chat_id = message.chat.id

    conn = db()
    cur = conn.cursor()

    cur.execute("INSERT OR IGNORE INTO users (chat_id) VALUES (?)", (chat_id,))
    conn.commit()
    conn.close()

    bot.send_message(
        chat_id,
        f"""
⚡ <b>WELCOME TO SHADOW INBOX</b>

👋 Hello {message.from_user.first_name}

📩 Temporary Email System
⚡ Fast & Free Generator
🔐 OTP Support Included
""",
        reply_markup=menu(chat_id)
    )

# ================= HANDLER =================

@bot.message_handler(func=lambda m: True)
def handle(m):

    chat_id = m.chat.id
    text = m.text

    conn = db()
    cur = conn.cursor()

    # ================= GENERATE =================
    if text == "✨ Generate Email":

        mail = generate_email()

        if mail:

            cur.execute("UPDATE users SET email=?, gen_count=gen_count+1 WHERE chat_id=?",
                        (mail['email'], chat_id))

            cur.execute("UPDATE stats SET total = total + 1 WHERE id=1")

            cur.execute("INSERT INTO history VALUES (?,?)",
                        (chat_id, mail['email']))

            conn.commit()

            bot.send_message(chat_id,
                             f"✅ Email Created:\n\n📧 <code>{mail['email']}</code>",
                             parse_mode="HTML")

        else:
            bot.send_message(chat_id, "❌ Failed to generate email")

    # ================= INBOX =================
    elif text == "📥 Inbox":

        user = cur.execute("SELECT email FROM users WHERE chat_id=?",
                           (chat_id,)).fetchone()

        if not user or not user[0]:
            bot.send_message(chat_id, "❌ Generate email first")
            return

        messages = inbox(user[0])

        if not messages:
            bot.send_message(chat_id, "📭 Inbox empty")
            return

        for msg in messages[:5]:

            bot.send_message(chat_id,
                             f"""
📩 Message

👤 From: {msg.get('from','Unknown')}

📜 {msg.get('body_text','No content')}
""")

    # ================= HISTORY =================
    elif text == "📜 My Emails":

        data = cur.execute("SELECT email FROM history WHERE chat_id=?",
                           (chat_id,)).fetchall()

        if not data:
            bot.send_message(chat_id, "No history found")
        else:
            bot.send_message(chat_id,
                             "\n".join([x[0] for x in data]))

    # ================= STATS =================
    elif text == "📊 Stats":

        total = cur.execute("SELECT total FROM stats WHERE id=1").fetchone()[0]
        mine = cur.execute("SELECT gen_count FROM users WHERE chat_id=?",
                           (chat_id,)).fetchone()[0]

        bot.send_message(chat_id,
                         f"""
📊 Stats

🌍 Total: {total}
👤 Yours: {mine}
""")

    # ================= UPGRADE BUTTON =================
    elif text == "💎 Upgrade":

        markup = types.InlineKeyboardMarkup()

        markup.add(
            types.InlineKeyboardButton(
                "🚀 Upgrade Now",
                url="https://your-upgrade-link.com"
            )
        )

        markup.add(
            types.InlineKeyboardButton(
                "💬 Contact Admin",
                url="https://t.me/yourusername"
            )
        )

        bot.send_message(chat_id,
                         """
💎 <b>PREMIUM UPGRADE</b>

Unlock:
⚡ Faster inbox
🔐 VIP system
🚫 No limits
📊 Advanced features
""",
                         reply_markup=markup)

    # ================= DEVELOPER =================
    elif text == "👨‍💻 Developer":

        bot.send_message(chat_id,
                         "👨‍💻 Contact: https://t.me/yourusername")

    # ================= ADMIN =================
    elif text == "🛠 Admin Panel" and chat_id == ADMIN_ID:

        bot.send_message(chat_id, "Admin panel coming soon...")

    conn.close()

# ================= RUN =================

if __name__ == "__main__":
    init_db()
    print("⚡ Bot Running...")
    bot.infinity_polling()
