import os
import sqlite3
import time

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes
)

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID = int(os.getenv("ADMIN_ID", "0"))

db = sqlite3.connect("espi.db", check_same_thread=False)

db.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    balance INTEGER DEFAULT 0,
    last_claim INTEGER DEFAULT 0,
    referred_by INTEGER DEFAULT NULL,
    unlocked INTEGER DEFAULT 0
)
""")
db.commit()


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id

    existing = db.execute(
        "SELECT id FROM users WHERE id=?", (uid,)
    ).fetchone()

    if not existing:
        ref = None

        if context.args:
            try:
                ref_id = int(context.args[0])
                if ref_id != uid:
                    found = db.execute(
                        "SELECT id FROM users WHERE id=?",
                        (ref_id,)
                    ).fetchone()
                    if found:
                        ref = ref_id
            except ValueError:
                pass

        db.execute(
            "INSERT INTO users (id, referred_by) VALUES (?, ?)",
            (uid, ref)
        )

        if ref:
            db.execute(
                "UPDATE users SET balance=balance+5 WHERE id=?",
                (ref,)
            )

        db.commit()

    await update.message.reply_text(
        "🎉 WELCOME TO ESPIMINERBOT!\n\n"
        "⛏ Mining: Every 8 Hours\n"
        "💰 Reward: $0.10\n"
        "👥 Referral: $0.05\n\n"
        "Commands:\n"
        "/claim - Collect reward\n"
        "/balance - Check balance\n"
        "/referral - Referral link\n"
        "/withdraw - Request withdrawal\n"
    )


async def claim(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id

    row = db.execute(
        "SELECT last_claim FROM users WHERE id=?",
        (uid,)
    ).fetchone()

    if not row:
        await update.message.reply_text("Use /start first.")
        return

    now = int(time.time())

    if now - row[0] < 28800:
        remaining = 28800 - (now - row[0])
        hours = remaining // 3600
        minutes = (remaining % 3600) // 60

        await update.message.reply_text(
            f"⏳ Come back in {hours}h {minutes}m"
        )
        return

    db.execute(
        "UPDATE users SET balance=balance+10, last_claim=? WHERE id=?",
        (now, uid)
    )
    db.commit()

    await update.message.reply_text(
        "✅ Mining reward: $0.10\n"
        "Your reward has been added."
    )


async def balance(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id

    row = db.execute(
        "SELECT balance FROM users WHERE id=?",
        (uid,)
    ).fetchone()

    if row:
        amount = row[0] / 100
        await update.message.reply_text(
            f"💰 Your balance: ${amount:.2f}"
        )


async def referral(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    username = context.bot.username

    link = f"https://t.me/{username}?start={uid}"

    await update.message.reply_text(
        f"👥 YOUR REFERRAL LINK\n\n{link}\n\n"
        "Reward: $0.05 per new user."
    )


async def withdraw(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "💰 ESPIMINERBOT WITHDRAWAL\n\n"
        "Available networks:\n"
        "1. USDT BEP20\n"
        "2. TON\n\n"
        "Automatic payments are not yet activated.\n"
        "Please wait for the payment system to be configured."
    )


async def main():
    if not TOKEN:
        raise ValueError("BOT_TOKEN is missing!")

    app = Application.builder().token(TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("claim", claim))
    app.add_handler(CommandHandler("balance", balance))
    app.add_handler(CommandHandler("referral", referral))
    app.add_handler(CommandHandler("withdraw", withdraw))

    print("EspiMinerBot is running!")

    app.run_polling()


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
