import os
import random
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

# --- ЗАГЛУШКА ДЛЯ RENDER (чтобы не было ошибки портов) ---
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        pass # Отключаем спам в логах

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    server.serve_forever()

# --- КОД БОТА ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
dp = Dispatcher()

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

@dp.message(Command("start"))
async def start(m: Message):
    await m.answer("Я активирован. Добавьте меня в группу, и я буду отвечать на каждое сообщение.")

@dp.message(F.chat.type.in_({"group", "supergroup"}))
async def insult_everyone(m: Message):
    if m.text and m.text.startswith("/"):
        return
    if m.from_user and m.from_user.is_bot:
        return
    insult = random.choice(INSULTS)
    await m.reply(insult)

def run_bot():
    import asyncio
    bot = Bot(token=BOT_TOKEN)
    asyncio.run(dp.start_polling(bot))

# --- ЗАПУСК ---
if __name__ == "__main__":
    # Сначала запускаем заглушку, чтобы Render увидел порт
    t = threading.Thread(target=run_health_server, daemon=True)
    t.start()
    # Затем запускаем бота
    run_bot()
