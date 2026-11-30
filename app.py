import os
import random
import threading
import asyncio
from http.server import BaseHTTPRequestHandler, HTTPServer
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery

# --- ЗАГЛУШКА ДЛЯ RENDER ---
class HealthCheckHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")
    def log_message(self, format, *args):
        pass

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    server = HTTPServer(("0.0.0.0", port), HealthCheckHandler)
    server.serve_forever()

# --- НАСТРОЙКИ БОТА ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
dp = Dispatcher()

# База данных игроков
players = {}

def get_balance(user_id):
    if user_id not in players:
        players[user_id] = 1000 # Стартовый капитал
    return players[user_id]

# --- КОМАНДЫ КАЗИНО ---
@dp.message(Command("start"))
async def start(m: Message):
    await m.answer(
        "🎰 ПЕНТАГОН Casino!\n"
        "Твои ляпки: 1000 ляпки.\n\n"
        "Команды:\n"
        "/balance — проверить баланс\n"
        "/casino 100 — поставить 100 ляпки\n\n"
        "Работает как в личке, так и в группах!"
    )

@dp.message(Command("balance"))
async def balance(m: Message):
    bal = get_balance(m.from_user.id)
    await m.answer(f"💰 {m.from_user.first_name}, твой баланс: {bal} монет.")

@dp.message(Command("casino"))
async def casino(m: Message):
    try:
        args = m.text.split()
        if len(args) < 2:
            await m.answer("❌ Напиши сумму ставки дебил. Пример: /casino 100")
            return
        bet = int(args[1])
    except ValueError:
        await m.answer("❌ Ставка должна быть числом ебанат!")
        return

    bal = get_balance(m.from_user.id)
    if bet <= 0:
        await m.answer("❌ Ставка должна быть больше нуля олух!")
        return
    if bet > bal:
        await m.answer(f"❌ У тебя нет столько денег ты бичара Твой баланс: {bal}")
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔴 Красное (x2)", callback_data=f"bet_{bet}_red"),
         InlineKeyboardButton(text="⚫ Черное (x2)", callback_data=f"bet_{bet}_black")]
    ])
    await m.answer(f"🎲 {m.from_user.first_name} ставит {bet} монет. На что ставим?", reply_markup=kb)

@dp.callback_query(F.data.startswith("bet_"))
async def process_bet(call: CallbackQuery):
    data = call.data.split("_")
    bet = int(data[1])
    player_color = data[2]
    
    bal = get_balance(call.from_user.id)
    
    # Игра: 50/50 шанс
    winning_color = random.choice(["red", "black"])
    win = (player_color == winning_color)
    
    if win:
        players[call.from_user.id] += bet
        result_text = f"🎉 уебало {'🔴 Красное' if winning_color == 'red' else '⚫ Черное'}!\nТы выиграл {bet} монет!"
    else:
        players[call.from_user.id] -= bet
        result_text = f"😢 проебало {'🔴 Красное' if winning_color == 'red' else '⚫ Черное'}.\nТы потерял {bet} монет."
        
    new_bal = get_balance(call.from_user.id)
    await call.message.edit_text(f"{result_text}\n\n💰 Твой баланс: {new_bal}")

# --- ЗАПУСК ---
def run_bot():
    bot = Bot(token=BOT_TOKEN)
    asyncio.run(dp.start_polling(bot))

if __name__ == "__main__":
    t = threading.Thread(target=run_health_server, daemon=True)
    t.start()
    run_bot()
