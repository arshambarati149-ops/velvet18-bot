
import os

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()

WEBHOOK_PATH = "velvet18-webhook"


def is_admin(update: Update) -> bool:
    user = update.effective_user
    return user is not None and str(user.id) == ADMIN_ID


async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not is_admin(update):
        await update.effective_message.reply_text(
            "⛔ شما اجازه دسترسی به پنل مدیریت را ندارید."
        )
        return

    await update.effective_message.reply_text(
        "سلام مدیر عزیز! 👋❤️\n\n"
        "به پنل مدیریت VELVET 18 خوش اومدی.\n\n"
        "🔐 هویت مدیر با موفقیت تأیید شد.\n"
        "پنل مدیریت در حال آماده‌سازی است."
    )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set")

    if not RENDER_EXTERNAL_URL:
        raise RuntimeError("RENDER_EXTERNAL_URL is not set")

    if not WEBHOOK_SECRET:
        raise RuntimeError("WEBHOOK_SECRET is not set")

    if not ADMIN_ID.isdigit():
        raise RuntimeError("ADMIN_ID is invalid or missing")

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))

    app.run_webhook(
        listen="0.0.0.0",
        port=int(os.environ.get("PORT", 10000)),
        url_path=WEBHOOK_PATH,
        webhook_url=(
            f"{RENDER_EXTERNAL_URL.rstrip('/')}/{WEBHOOK_PATH}"
        ),
        secret_token=WEBHOOK_SECRET,
        drop_pending_updates=True,
    )


if __name__ == "__main__":
    main()
