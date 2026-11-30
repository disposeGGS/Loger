import os
import threading
import asyncio
from http.server import BaseHTTPRequestHandler, HTTPServer
from collections import defaultdict
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message

# --- ЗАГЛУШКА ДЛЯ RENDER (чтобы не было ошибки портов) ---
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args): pass

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), HealthCheckHandler).serve_forever()

# --- НАСТРОЙКИ БОТА ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
dp = Dispatcher()

# База статистики: {chat_id: {user_id: {"name": "Имя", "text": 0, "photo": 0, "video": 0, "circle": 0}}}
stats = defaultdict(lambda: defaultdict(lambda: {"name": "", "text": 0, "photo": 0, "video": 0, "circle": 0}))

# --- ОБРАБОТКА СООБЩЕНИЙ ---
@dp.message(F.chat.type.in_({"group", "supergroup"}))
async def count_messages(m: Message):
    if not m.from_user:
        return
    
    chat_id = m.chat.id
    user_id = m.from_user.id
    user_name = m.from_user.first_name
    
    # Инициализация, если пользователь новый
    stats[chat_id][user_id]["name"] = user_name
    
    # Подсчет по типам
    if m.text:
        stats[chat_id][user_id]["text"] += 1
    elif m.photo:
        stats[chat_id][user_id]["photo"] += 1
    elif m.video:
        stats[chat_id][user_id]["video"] += 1
    elif m.video_note: # Кружочки
        stats[chat_id][user_id]["circle"] += 1

# --- КОМАНДА /stat ИЛИ /profile ---
@dp.message(Command("stat"))
async def show_stat(m: Message):
    chat_id = m.chat.id
    if not m.reply_to_message:
        await m.reply("❌ Ответь на сообщение участника, чтобы узнать его статистику!")
        return
    
    target_id = m.reply_to_message.from_user.id
    target_name = m.reply_to_message.from_user.first_name
    
    if target_id not in stats[chat_id]:
        await m.reply(f"У {target_name} пока нет статистики.")
        return
    
    u = stats[chat_id][target_id]
    total = u["text"] + u["photo"] + u["video"] + u["circle"]
    
    text = (f"📊 Статистика: {target_name}\n\n"
            f"💬 Текст: {u['text']}\n"
            f"📸 Фото: {u['photo']}\n"
            f"🎥 Видео: {u['video']}\n"
            f"⭕ Кружочки: {u['circle']}\n\n"
            f"Всего: {total} сообщений")
    
    await m.reply(text)

# --- КОМАНДА /top ---
@dp.message(Command("top"))
async def show_top(m: Message):
    chat_id = m.chat.id
    if not stats[chat_id]:
        await m.reply("В этом чате пока нет статистики.")
        return
    
    # Сортируем по общему количеству сообщений
    sorted_users = sorted(
        stats[chat_id].items(),
        key=lambda x: sum(v for k, v in x[1].items() if k != 'name'),
        reverse=True
    )[:10]  # Топ-10
    
    text = "🏆 Топ самых активных в чате:\n\n"
    for i, (uid, data) in enumerate(sorted_users, 1):
        total = data["text"] + data["photo"] + data["video"] + data["circle"]
        text += f"{i}. {data['name']} — {total} сообщений\n"
    
    await m.reply(text)

# --- ЗАПУСК ---
def run_bot():
    bot = Bot(token=BOT_TOKEN)
    asyncio.run(dp.start_polling(bot))

if __name__ == "__main__":
    t = threading.Thread(target=run_health_server, daemon=True)
    t.start()
    run_bot()
