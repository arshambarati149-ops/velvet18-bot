
import os

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()

WEBHOOK_PATH = "velvet18-webhook"


def is_admin(update: Update) -> bool:
    user = update.effective_user
    return user is not None and str(user.id) == ADMIN_ID


def main_menu():
    keyboard = [
        [
            InlineKeyboardButton("👥 مدیریت اعضا", callback_data="members"),
            InlineKeyboardButton("📤 ارسال پست", callback_data="post"),
        ],
        [
            InlineKeyboardButton("🗓 زمان‌بندی پست", callback_data="schedule"),
            InlineKeyboardButton("📊 آمار کانال", callback_data="stats"),
        ],
        [
            InlineKeyboardButton("🛡 امنیت کانال", callback_data="security"),
            InlineKeyboardButton("⚙️ تنظیمات ربات", callback_data="settings"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)


def back_menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🔙 بازگشت به منوی اصلی",
                callback_data="menu",
            )
        ]
    ])


SECTIONS = {
    "members": (
        "👥 مدیریت اعضای کانال\n\n"
        "امکانات مدیریت کاربران کانال در این بخش قرار می‌گیرد."
    ),
    "post": (
        "📤 ارسال پست\n\n"
        "امکانات آماده‌سازی و انتشار پست در این بخش قرار می‌گیرد."
    ),
    "schedule": (
        "🗓 زمان‌بندی پست\n\n"
        "امکانات زمان‌بندی انتشار پست‌ها در این بخش قرار می‌گیرد."
    ),
    "stats": (
        "📊 آمار کانال\n\n"
        "آمار قابل‌دسترسی کانال در این بخش نمایش داده می‌شود."
    ),
    "security": (
        "🛡 امنیت کانال\n\n"
        "تنظیمات امنیتی در این بخش قرار می‌گیرد."
    ),
    "settings": (
        "⚙️ تنظیمات ربات\n\n"
        "تنظیمات ربات در این بخش قرار می‌گیرد."
    ),
}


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
        "به پنل مدیریت VELVET 18 خوش اومدی.\n"
        "یکی از بخش‌های زیر رو انتخاب کن:",
        reply_markup=main_menu(),
    )


async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    query = update.callback_query

    if not is_admin(update):
        await query.answer(
            "⛔ شما اجازه دسترسی ندارید.",
            show_alert=True,
        )
        return

    await query.answer()

    if query.data == "menu":
        await query.edit_message_text(
            "❤️ پنل مدیریت VELVET 18\n\n"
            "یکی از بخش‌های زیر رو انتخاب کن:",
            reply_markup=main_menu(),
        )
        return

    if query.data in SECTIONS:
        await query.edit_message_text(
            SECTIONS[query.data],
            reply_markup=back_menu(),
        )


async def handle_message(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
):
    if not is_admin(update):
        return

    message = update.effective_message

    if message is None:
        return

    origin = message.forward_origin

    if origin is None or origin.type != "channel":
        await message.reply_text(
            "📩 لطفاً یک پیام را مستقیماً از کانال VELVET 18 "
            "برای من فوروارد کن."
        )
        return

    channel = origin.chat

    await message.reply_text(
        "✅ اطلاعات کانال دریافت شد!\n\n"
        f"📛 نام کانال: {channel.title}\n"
        f"🆔 شناسه عددی کانال:\n"
        f"`{channel.id}`\n\n"
        "این شناسه را برای مرحله بعد نگه می‌داریم.",
        parse_mode="Markdown",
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
    app.add_handler(CallbackQueryHandler(button_handler))
    app.add_handler(
        MessageHandler(
            filters.ALL & ~filters.COMMAND,
            handle_message,
        )
    )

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
