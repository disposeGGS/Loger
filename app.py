import os
import random
import threading
import asyncio
import time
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
    def log_message(self, format, *args): pass

def run_health_server():
    port = int(os.environ.get("PORT", 10000))
    HTTPServer(("0.0.0.0", port), HealthCheckHandler).serve_forever()

# --- НАСТРОЙКИ ---
BOT_TOKEN = os.environ.get("BOT_TOKEN")
dp = Dispatcher()

# База игроков
players = {}

def get_player(uid, name):
    if uid not in players:
        players[uid] = {
            "name": name, "credits": 500, "energy": 100, "max_energy": 100,
            "mine_lvl": 1, "reactor_lvl": 1, "shield_lvl": 1, "last_energy_regen": time.time()
        }
    return players[uid]

# Восстановление энергии (1 единица в 10 секунд)
def update_energy(p):
    now = time.time()
    diff = now - p["last_energy_regen"]
    regen = int(diff // 10)
    if regen > 0:
        p["energy"] = min(p["max_energy"], p["energy"] + regen)
        p["last_energy_regen"] = now

# --- МЕНЮ ---
@dp.message(Command("start"))
async def start(m: Message):
    p = get_player(m.from_user.id, m.from_user.first_name)
    update_energy(p)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⛏ Шахта", callback_data="mine"), InlineKeyboardButton(text="⚡ Реактор", callback_data="reactor")],
        [InlineKeyboardButton(text="🛡 Щиты", callback_data="shield"), InlineKeyboardButton(text="📊 Профиль", callback_data="profile")],
        [InlineKeyboardButton(text="🏆 Топ игроков", callback_data="top")]
    ])
    await m.answer(f"🚀 Приветствую, капитан {p['name']}!\nТвоя станция готова к развитию.", reply_markup=kb)

@dp.callback_query(F.data == "profile")
async def profile(call: CallbackQuery):
    p = get_player(call.from_user.id, call.from_user.first_name)
    update_energy(p)
    text = (f"👤 Капитан: {p['name']}\n"
            f"💰 Кредиты: {p['credits']}\n"
            f"⚡ Энергия: {p['energy']}/{p['max_energy']}\n"
            f"⛏ Уровень шахты: {p['mine_lvl']}\n"
            f"⚡ Уровень реактора: {p['reactor_lvl']}\n"
            f"🛡 Уровень щитов: {p['shield_lvl']}")
    await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Назад", callback_data="menu")]]))

# --- ЭКОНОМИКА ---
@dp.callback_query(F.data == "mine")
async def mine(call: CallbackQuery):
    p = get_player(call.from_user.id, call.from_user.first_name)
    update_energy(p)
    cost = 20
    if p["energy"] < cost:
        await call.answer("❌ Недостаточно энергии!", show_alert=True)
        return
    
    earned = p["mine_lvl"] * random.randint(20, 50)
    p["energy"] -= cost
    p["credits"] += earned
    
    await call.answer(f"⛏ Ты добыл {earned} кредитов!", show_alert=True)

@dp.callback_query(F.data.startswith("up_"))
async def upgrade(call: CallbackQuery):
    p = get_player(call.from_user.id, call.from_user.first_name)
    up_type = call.data.split("_")[1]
    
    if up_type == "mine":
        cost = p["mine_lvl"] * 200
        if p["credits"] >= cost:
            p["credits"] -= cost
            p["mine_lvl"] += 1
            await call.answer(f"⛏ Шахта улучшена до {p['mine_lvl']} уровня!", show_alert=True)
        else:
            await call.answer(f"❌ Нужно {cost} кредитов!", show_alert=True)
    elif up_type == "reactor":
        cost = p["reactor_lvl"] * 300
        if p["credits"] >= cost:
            p["credits"] -= cost
            p["reactor_lvl"] += 1
            p["max_energy"] += 50
            await call.answer(f"⚡ Реактор улучшен! Макс. энергия: {p['max_energy']}", show_alert=True)
        else:
            await call.answer(f"❌ Нужно {cost} кредитов!", show_alert=True)
    elif up_type == "shield":
        cost = p["shield_lvl"] * 250
        if p["credits"] >= cost:
            p["credits"] -= cost
            p["shield_lvl"] += 1
            await call.answer(f"🛡 Щиты улучшены до {p['shield_lvl']} уровня!", show_alert=True)
        else:
            await call.answer(f"❌ Нужно {cost} кредитов!", show_alert=True)

# --- МЕНЮ УЛУЧШЕНИЙ ---
@dp.callback_query(F.data.in_({"reactor", "shield"}))
async def show_upgrade(call: CallbackQuery):
    p = get_player(call.from_user.id, call.from_user.first_name)
    if call.data == "reactor":
        text = f"⚡ Реактор (Ур. {p['reactor_lvl']})\nСтоимость: {p['reactor_lvl'] * 300} кредитов\nУвеличивает макс. энергию на 50."
        up_btn = InlineKeyboardButton(text="Улучшить", callback_data="up_reactor")
    else:
        text = f"🛡 Щиты (Ур. {p['shield_lvl']})\nСтоимость: {p['shield_lvl'] * 250} кредитов\nЗащищает от пиратов."
        up_btn = InlineKeyboardButton(text="Улучшить", callback_data="up_shield")
        
    await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[up_btn], [InlineKeyboardButton(text="🔙 Назад", callback_data="menu")]]))

# --- ПИРАТЫ ---
@dp.callback_query(F.data == "pirate")
async def pirate_attack(call: CallbackQuery):
    p = get_player(call.from_user.id, call.from_user.first_name)
    if random.random() < 0.5: # Шанс отбиться 50%
        loot = random.randint(50, 150)
        p["credits"] += loot
        await call.answer(f"⚔️ Ты отбил атаку пидрил и захватил {loot} залуп!", show_alert=True)
    else:
        stolen = min(p["credits"], random.randint(50, 100))
        p["credits"] -= stolen
        await call.answer(f"💀 Пираты прорвали тебе туз и украли {stolen} кг говна !", show_alert=True)

# --- ТОП ИГРОКОВ ---
@dp.callback_query(F.data == "top")
async def top_players(call: CallbackQuery):
    sorted_p = sorted(players.values(), key=lambda x: x["credits"], reverse=True)[:5]
    text = "🏆 Топ капитанов:\n\n"
    for i, p in enumerate(sorted_p, 1):
        text += f"{i}. {p['name']} — {p['credits']} кредитов\n"
    await call.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔙 Назад", callback_data="menu")]]))

# --- МЕНЮ НАЗАД ---
@dp.callback_query(F.data == "menu")
async def back_to_menu(call: CallbackQuery):
    p = get_player(call.from_user.id, call.from_user.first_name)
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⛏ Шахта", callback_data="mine"), InlineKeyboardButton(text="⚡ Реактор", callback_data="reactor")],
        [InlineKeyboardButton(text="🛡 Щиты", callback_data="shield"), InlineKeyboardButton(text="📊 Профиль", callback_data="profile")],
        [InlineKeyboardButton(text="🏆 Топ игроков", callback_data="top")]
    ])
    await call.message.edit_text("🚀 Главное меню станции:", reply_markup=kb)

# --- ЗАПУСК ---
def run_bot():
    bot = Bot(token=BOT_TOKEN)
    asyncio.run(dp.start_polling(bot))

if __name__ == "__main__":
    t = threading.Thread(target=run_health_server, daemon=True)
    t.start()
    run_bot()
