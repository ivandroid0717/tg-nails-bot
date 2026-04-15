import telebot
from telebot import types
from flask import Flask, request
import os
import sqlite3
import time

# ========== НАСТРОЙКИ ==========
TOKEN = "8637628613:AAHA3B37aw9Fa_GzEqTGr-iYXPrscD9pNyA"
ADMIN_ID = 5087688190  # ЗАМЕНИТЕ НА ВАШ TELEGRAM ID

# Создаем Flask приложение (ОБЯЗАТЕЛЬНО!)
app = Flask(__name__)

# Создаем бота
bot = telebot.TeleBot(TOKEN)

# ========== БАЗА ДАННЫХ ==========
def init_db():
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS slots
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  time TEXT UNIQUE,
                  is_booked INTEGER DEFAULT 0)''')
    c.execute('''CREATE TABLE IF NOT EXISTS bookings
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  user_id INTEGER,
                  name TEXT,
                  phone TEXT,
                  slot_id INTEGER,
                  time TEXT)''')
    c.execute('''CREATE TABLE IF NOT EXISTS portfolio
                 (id INTEGER PRIMARY KEY AUTOINCREMENT,
                  file_id TEXT)''')
    conn.commit()
    conn.close()

def get_free_slots():
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("SELECT id, time FROM slots WHERE is_booked = 0 ORDER BY time")
    slots = c.fetchall()
    conn.close()
    return slots

def get_slot_time(slot_id):
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("SELECT time FROM slots WHERE id = ?", (slot_id,))
    slot = c.fetchone()
    conn.close()
    return slot

def book_slot(slot_id):
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("UPDATE slots SET is_booked = 1 WHERE id = ?", (slot_id,))
    conn.commit()
    conn.close()

def add_booking(user_id, name, phone, slot_id, time):
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("INSERT INTO bookings (user_id, name, phone, slot_id, time) VALUES (?,?,?,?,?)",
              (user_id, name, phone, slot_id, time))
    conn.commit()
    conn.close()

def get_bookings():
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("SELECT name, phone, time, slot_id, user_id FROM bookings")
    bookings = c.fetchall()
    conn.close()
    return bookings

def delete_booking(slot_id):
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("DELETE FROM bookings WHERE slot_id = ?", (slot_id,))
    c.execute("UPDATE slots SET is_booked = 0 WHERE id = ?", (slot_id,))
    conn.commit()
    conn.close()

def add_slot(time):
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    try:
        c.execute("INSERT INTO slots (time, is_booked) VALUES (?, 0)", (time,))
        conn.commit()
    except:
        pass
    conn.close()

def delete_slot(slot_id):
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("DELETE FROM bookings WHERE slot_id = ?", (slot_id,))
    c.execute("DELETE FROM slots WHERE id = ?", (slot_id,))
    conn.commit()
    conn.close()

def add_photo(file_id):
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("INSERT INTO portfolio (file_id) VALUES (?)", (file_id,))
    conn.commit()
    conn.close()

def get_photos():
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("SELECT id, file_id FROM portfolio")
    photos = c.fetchall()
    conn.close()
    return photos

def delete_photo(photo_id):
    conn = sqlite3.connect('salon.db')
    c = conn.cursor()
    c.execute("DELETE FROM portfolio WHERE id = ?", (photo_id,))
    conn.commit()
    conn.close()

# Инициализируем БД
init_db()

# Добавляем тестовые слоты если их нет
if len(get_free_slots()) == 0:
    test_slots = ["10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "17:00"]
    for slot in test_slots:
        add_slot(slot)

# ========== КОМАНДЫ БОТА ==========
@bot.message_handler(commands=['start'])
def start(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("💅 Прайс", "📅 Запись", "📸 Портфолио")
    if message.from_user.id == ADMIN_ID:
        kb.add("🔐 Админ панель")
    
    bot.send_message(
        message.chat.id,
        "💅 Добро пожаловать в бот салона!\n\nВыберите действие:",
        reply_markup=kb
    )

@bot.message_handler(func=lambda message: message.text == "💅 Прайс")
def price(message):
    bot.send_message(message.chat.id, "💅 **Наши услуги:**\n\n• Маникюр — 20€\n• Педикюр — 35€\n• Гель-лак — 30€\n• Дизайн — от 10€", parse_mode="Markdown")

@bot.message_handler(func=lambda message: message.text == "📅 Запись")
def booking(message):
    slots = get_free_slots()
    if not slots:
        bot.send_message(message.chat.id, "😔 Извините, свободных слотов нет")
        return
    
    kb = types.InlineKeyboardMarkup(row_width=2)
    for s in slots:
        kb.add(types.InlineKeyboardButton(s[1], callback_data=f"slot_{s[0]}"))
    
    bot.send_message(message.chat.id, "Выберите удобное время:", reply_markup=kb)

@bot.message_handler(func=lambda message: message.text == "📸 Портфолио")
def portfolio(message):
    photos = get_photos()
    if not photos:
        bot.send_message(message.chat.id, "📸 Портфолио пока пусто")
        return
    for p in photos:
        bot.send_photo(message.chat.id, p[1])

@bot.callback_query_handler(func=lambda call: call.data.startswith("slot_"))
def choose_slot(call):
    slot_id = int(call.data.split("_")[1])
    slot = get_slot_time(slot_id)
    
    if slot:
        msg = bot.send_message(call.message.chat.id, "Введите ваше имя:")
        bot.register_next_step_handler(msg, get_name, slot_id, slot[0])
        bot.answer_callback_query(call.id)
    else:
        bot.answer_callback_query(call.id, "Ошибка")

def get_name(message, slot_id, time_slot):
    name = message.text
    msg = bot.send_message(message.chat.id, "Введите номер телефона:")
    bot.register_next_step_handler(msg, get_phone, slot_id, time_slot, name)

def get_phone(message, slot_id, time_slot, name):
    phone = message.text
    user_id = message.chat.id
    
    add_booking(user_id, name, phone, slot_id, time_slot)
    book_slot(slot_id)
    
    bot.send_message(
        message.chat.id,
        f"✅ Запись подтверждена!\n\n👤 Имя: {name}\n📞 Телефон: {phone}\n⏰ Время: {time_slot}"
    )
    
    # Уведомление админу
    try:
        bot.send_message(ADMIN_ID, f"📅 Новая запись!\n👤 {name}\n📞 {phone}\n⏰ {time_slot}")
    except:
        pass

# ========== ЗАПУСК ВЕБ-СЕРВЕРА (ОБЯЗАТЕЛЬНО ДЛЯ RENDER) ==========
# Удаляем старый вебхук и устанавливаем новый
WEBHOOK_URL = os.environ.get('RENDER_EXTERNAL_URL', 'https://your-app.onrender.com')
bot.remove_webhook()
time.sleep(1)
bot.set_webhook(url=f'{WEBHOOK_URL}/webhook')

@app.route('/webhook', methods=['POST'])
def webhook():
    if request.headers.get('content-type') == 'application/json':
        json_string = request.get_data().decode('utf-8')
        update = telebot.types.Update.de_json(json_string)
        bot.process_new_updates([update])
        return 'OK', 200
    return 'Bad Request', 400

@app.route('/')
def index():
    return '✅ Bot is running!', 200

@app.route('/health')
def health():
    return 'OK', 200

# ЭТОТ БЛОК ОБЯЗАТЕЛЕН - открывает порт для Render
if __name__ == '__main__':
    port = int(os.environ.get('PORT', 10000))
    print(f"Starting server on port {port}")
    app.run(host='0.0.0.0', port=port)
