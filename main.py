
import os
import logging

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
RENDER_EXTERNAL_URL = os.getenv("RENDER_EXTERNAL_URL")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
ADMIN_ID = os.getenv("ADMIN_ID", "").strip()
CHANNEL_ID = os.getenv("CHANNEL_ID", "").strip()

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


def preview_menu():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ تأیید و انتشار",
                callback_data="publish",
            )
        ],
        [
            InlineKeyboardButton(
                "✏️ ویرایش محتوا",
                callback_data="edit",
            ),
            InlineKeyboardButton(
                "❌ لغو",
                callback_data="cancel",
            ),
        ],
    ])


SECTIONS = {
    "members": (
        "👥 مدیریت اعضای کانال\n\n"
        "امکانات مدیریت کاربران کانال در این بخش قرار می‌گیرد."
    ),
    "post": (
        "📤 ارسال پست\n\n"
        "حالا متن، عکس یا ویدئوی موردنظرت رو بفرست.\n\n"
        "قبل از انتشار، پیش‌نمایش می‌بینی و خودت تأیید می‌کنی."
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

    data = query.data

    if data in ("publish", "edit", "cancel"):
        draft = context.user_data.get("draft")

        if (
            not draft
            or query.message is None
            or query.message.message_id != draft["preview_message_id"]
        ):
            await query.answer(
                "این پیش‌نویس دیگر فعال نیست.",
                show_alert=True,
            )
            return

        if data == "publish":
            if draft.get("status") == "publishing":
                await query.answer("در حال انتشار است.")
                return

            draft["status"] = "publishing"
            await query.answer("در حال انتشار...")

            try:
                await context.bot.copy_message(
                    chat_id=int(CHANNEL_ID),
                    from_chat_id=draft["source_chat_id"],
                    message_id=draft["source_message_id"],
                )

            except TelegramError as e:
                logger.exception("VELVET BOT PUBLISH FAILED")
                draft["status"] = "pending"

                await query.message.reply_text(
                    "❌ انتشار انجام نشد.\n\n"
                    "جزئیات خطا:\n"
                    f"{str(e)[:1000]}"
                )
                return

            context.user_data.pop("draft", None)
            context.user_data.pop("awaiting_edit", None)

            await query.edit_message_reply_markup(
                reply_markup=None
            )
            await query.message.reply_text(
                "✅ پست با موفقیت در کانال VELVET 18 منتشر شد."
            )
            return

        if data == "edit":
            context.user_data["awaiting_edit"] = True

            await query.answer()
            await query.edit_message_reply_markup(
                reply_markup=None
            )
            await query.message.reply_text(
                "✏️ محتوای جدید رو بفرست.\n\n"
                "متن، عکس یا ویدئوی جایگزین رو ارسال کن "
                "تا پیش‌نمایش جدید ساخته بشه."
            )
            return

        if data == "cancel":
            context.user_data.pop("draft", None)
            context.user_data.pop("awaiting_edit", None)

            await query.answer("پیش‌نویس لغو شد.")
            await query.edit_message_reply_markup(
                reply_markup=None
            )
            await query.message.reply_text(
                "❌ پیش‌نویس لغو شد و چیزی منتشر نشد."
            )
            return

    await query.answer()

    if data == "menu":
        await query.edit_message_text(
            "❤️ پنل مدیریت VELVET 18\n\n"
            "یکی از بخش‌های زیر رو انتخاب کن:",
            reply_markup=main_menu(),
        )
        return

    if data in SECTIONS:
        await query.edit_message_text(
            SECTIONS[data],
            reply_markup=back_menu(),
        )


def supported_content(message) -> bool:
    return (
        message.text is not None
        or bool(message.photo)
        or message.video is not None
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

    if not supported_content(message):
        await message.reply_text(
            "⚠️ فعلاً فقط متن، عکس و ویدئو پشتیبانی می‌شه."
        )
        return

    draft = context.user_data.get("draft")
    awaiting_edit = context.user_data.get("awaiting_edit", False)

    if draft and draft.get("status") == "publishing":
        await message.reply_text(
            "⏳ انتشار پیش‌نویس قبلی در حال انجامه."
        )
        return

    if draft and not awaiting_edit:
        await message.reply_text(
            "⚠️ یک پیش‌نویس فعال داری.\n"
            "اول اون رو منتشر یا لغو کن."
        )
        return

    if awaiting_edit and not draft:
        context.user_data.pop("awaiting_edit", None)
        awaiting_edit = False

    new_draft = {
        "source_chat_id": message.chat_id,
        "source_message_id": message.message_id,
        "status": "pending",
    }

    try:
        if awaiting_edit and draft:
            try:
                await context.bot.delete_message(
                    chat_id=message.chat_id,
                    message_id=draft["preview_message_id"],
                )
            except TelegramError:
                logger.warning(
                    "Could not delete old preview message.",
                    exc_info=True,
                )

        preview = await context.bot.copy_message(
            chat_id=message.chat_id,
            from_chat_id=message.chat_id,
            message_id=message.message_id,
            reply_markup=preview_menu(),
        )

    except TelegramError:
        logger.exception("VELVET BOT PREVIEW FAILED")
        await message.reply_text(
            "❌ ساخت پیش‌نمایش ناموفق بود. دوباره تلاش کن."
        )
        return

    new_draft["preview_message_id"] = preview.message_id

    context.user_data["draft"] = new_draft
    context.user_data["awaiting_edit"] = False


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN is not set")

    if not RENDER_EXTERNAL_URL:
        raise RuntimeError("RENDER_EXTERNAL_URL is not set")

    if not WEBHOOK_SECRET:
        raise RuntimeError("WEBHOOK_SECRET is not set")

    if not ADMIN_ID.isdigit():
        raise RuntimeError("ADMIN_ID is invalid or missing")

    if not CHANNEL_ID.lstrip("-").isdigit():
        raise RuntimeError("CHANNEL_ID is invalid or missing")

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
