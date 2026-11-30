import os
import random
import asyncio
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

BOT_TOKEN = os.environ.get("BOT_TOKEN")
dp = Dispatcher()

# Список оскорблений (можешь добавить свои)
INSULTS = [
    "ты ходячая сперма",
    "у тебя жирная жопа олух",
    "чума пидр",
    "понюхай пизду бабки",
    "Твоя жизнь это сперма ",
    "у тебя слишком тупой хуй",
    "иди нахуй ",
    "ебланище тупое лох."
]

# Обработка команды /start
@dp.message(Command("start"))
async def start(m: Message):
    await m.answer("Я активирован. Добавьте меня в группу, и я буду отвечать на каждое сообщение.")

# Ловим ВСЕ сообщения в группе
@dp.message(F.chat.type.in_({"group", "supergroup"}))
async def insult_everyone(m: Message):
    # Не отвечаем на команды и на самого себя
    if m.text and m.text.startswith("/"):
        return
    if m.from_user and m.from_user.is_bot:
        return
        
    # Выбираем случайное оскорбление
    insult = random.choice(INSULTS)
    
    # Отвечаем на сообщение (реплаем)
    await m.reply(insult)

async def main():
    bot = Bot(token=BOT_TOKEN)
    print("Бот запущен и ждет сообщений...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
