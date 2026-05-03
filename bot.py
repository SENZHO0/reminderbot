import logging
import os
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes, JobQueue

load_dotenv()

# ---------- Configuration ----------
BOT_TOKEN = os.getenv("BOT_TOKEN")
INTERVAL_SECONDS = 60 * 60       
FIRST_DELAY_SECONDS = 10            # first reminder after 10 seconds
REMINDER_TEXT = "Straighten your back! Posture check."

# ---------- Logging ----------
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)


# ---------- Helpers ----------
def job_name(chat_id: int) -> str:
    return f"posture_{chat_id}"


def remove_existing_job(context: ContextTypes.DEFAULT_TYPE, chat_id: int) -> bool:
    jobs = context.job_queue.get_jobs_by_name(job_name(chat_id))
    if not jobs:
        return False
    for job in jobs:
        job.schedule_removal()
    return True


# ---------- Command handlers ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    remove_existing_job(context, chat_id)
    context.job_queue.run_repeating(
        send_reminder,
        interval=INTERVAL_SECONDS,
        first=FIRST_DELAY_SECONDS,
        chat_id=chat_id,
        name=job_name(chat_id),
    )
    await update.message.reply_text("You are subscribed to posture reminders")


# ---------- Job callback ----------
async def send_reminder(context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = context.job.chat_id
    await context.bot.send_message(chat_id=chat_id, text=REMINDER_TEXT)


async def stop(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    chat_id = update.effective_chat.id
    removed = remove_existing_job(context, chat_id)
    if removed:
        await update.message.reply_text("You are unsubscribed from posture reminders")
    else:
        await update.message.reply_text("You were not subscribed")

async def now(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(REMINDER_TEXT)


# ---------- Entry point ----------
def main() -> None:
    if not BOT_TOKEN:
        raise SystemExit("Set the BOT_TOKEN in your .env file.")

    app = Application.builder().token(BOT_TOKEN).job_queue(JobQueue()).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("stop", stop))
    app.add_handler(CommandHandler("now", now))

    logger.info("Bot is running. Ctrl+C to stop.")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()