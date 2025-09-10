import os
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    ContextTypes, filters
)
from dotenv import load_dotenv
import asyncio
from collections import defaultdict
from datetime import datetime
from services.pipeline.process_pipeline import process
from services.outfit_generation.outfits import outfit_create
import uuid
from telegram import InputMediaPhoto

TOKEN = ''
RAW_DIR = '/fashion-bot/storage/raw'
SEASON_MAP = {
    'лето': 'summer',
    'зима': 'winter',
    'осень': 'fall',
    'весна': 'spring'
}
user_sessions = {}
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user = update.effective_user
    await update.message.reply_text(
        f'Привет, {user.first_name or "друг"}! Я помогу тебе загрузить одежду и создать образ 🔥'
    )

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        return  

    photo = update.message.photo[-1]
    user_id = update.effective_user.id
    username = update.effective_user.username or update.effective_user.first_name
    file = await context.bot.get_file(photo.file_id)
    user_raw = os.path.join(RAW_DIR, str(user_id))
    os.makedirs(user_raw, exist_ok=True)
    filename = f'{user_id}-{uuid.uuid4().hex}.jpg'
    filepath = os.path.join(user_raw, filename)
    await file.download_to_drive(filepath)

    session = user_sessions.get(user_id, {
        "files": [],
        "task": None,
        "username": username
    })

    session["files"].append(filepath)
    session["last_time"] = datetime.now()
    session["username"] = username  

    if session["task"] and not session["task"].done():
        session["task"].cancel()

    session["task"] = asyncio.create_task(delayed_process(user_id, context))
    user_sessions[user_id] = session

async def delayed_process(user_id: int, context: ContextTypes.DEFAULT_TYPE):
    try:
        await asyncio.sleep(5)  
        session = user_sessions.get(user_id)
        if not session:
            return

        files = session["files"]
        username = session["username"]

        await context.bot.send_message(chat_id=user_id, text=f"Сохранил {len(files)} фото! 🚀 Начинаю обработку.")

        process(user_id, username=username)

        await context.bot.send_message(chat_id=user_id, text="Готово! 🧵 Фотки обработаны.")
        del user_sessions[user_id]
    except asyncio.CancelledError:
        pass 

async def handle_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message.text.lower()
    user_id = update.effective_user.id

    season = None 
    for key in SEASON_MAP:
        if key in message:
            season = SEASON_MAP[key]
            break

    if not season:
        await update.message.reply_text('Пожалуйста, укажи сезон: лето, зима, осень или весна 🌦️')
        return

    await update.message.reply_text('Создаю твой образ... 👗')

    try:
        img_paths = outfit_create(season, user_id)

        if not img_paths:
            await update.message.reply_text('Не удалось создать образ 😔 Возможно, недостаточно вещей для этого сезона.')
            return

        media = []
        for path in img_paths:
            with open(path, 'rb') as f:
                media.append(InputMediaPhoto(f.read()))

        await context.bot.send_media_group(chat_id=user_id, media=media, caption=f'Вот твой образ на {season} 🌿')

    except Exception as e:
        print(f'Ошибка при создании образа: {e}')
        await update.message.reply_text('Не удалось создать образ 😔 Возможно, произошла ошибка.')
    
def main():
    app = ApplicationBuilder().token(TOKEN).build()

    app.add_handler(CommandHandler('start', start))
    app.add_handler(MessageHandler(filters.PHOTO, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text))

    print('🤖 Бот запущен. Ждёт команд...')
    app.run_polling()

if __name__ == "__main__":
    main()