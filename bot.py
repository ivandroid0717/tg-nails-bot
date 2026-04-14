import telebot
from telebot import types

import config
import db

bot = telebot.TeleBot(config.TOKEN)

state = {}

db.init_db()


# ================= MENU =================
def main_menu(user_id):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)

    kb.add("💅 Прайс", "📅 Запись", "📸 Портфолио")

    if user_id == config.ADMIN_ID:
        kb.add("🔐 Админ панель")

    return kb


# ================= ADMIN CHECK =================
def is_admin(message):
    return message.from_user.id == config.ADMIN_ID


# ================= START =================
@bot.message_handler(commands=['start'])
def start(message):

    bot.send_message(
        message.chat.id,
        "💅 Бот салона",
        reply_markup=main_menu(message.from_user.id)
    )


# ================= SLOT SELECT =================
@bot.callback_query_handler(func=lambda call: call.data.startswith("slot_"))
def choose_slot(call):

    uid = call.message.chat.id
    slot_id = int(call.data.split("_")[1])

    slot = db.get_slot_time(slot_id)

    if not slot:
        bot.answer_callback_query(call.id, "Ошибка")
        return

    state[uid] = {
        "step": "name",
        "slot_id": slot_id,
        "time": slot[0]
    }

    bot.send_message(uid, "Введите имя:")


# ================= DELETE PHOTO =================
@bot.callback_query_handler(func=lambda call: call.data.startswith("delphoto_"))
def delete_photo(call):

    if call.from_user.id != config.ADMIN_ID:
        bot.answer_callback_query(call.id, "Нет доступа")
        return

    photo_id = int(call.data.split("_")[1])

    db.delete_photo(photo_id)

    bot.delete_message(call.message.chat.id, call.message.message_id)

    bot.answer_callback_query(call.id, "Удалено")


# ================= CANCEL BOOKING =================
@bot.callback_query_handler(func=lambda call: call.data.startswith("cancel_"))
def cancel_booking(call):

    if call.from_user.id != config.ADMIN_ID:
        bot.answer_callback_query(call.id, "Нет доступа")
        return

    slot_id = int(call.data.split("_")[1])

    booking = db.get_booking_by_slot(slot_id)

    if not booking:
        bot.answer_callback_query(call.id, "Нет записи")
        return

    user_id, name, time = booking

    db.delete_booking(slot_id)

    try:
        bot.send_message(
            user_id,
            f"⚠️ Ваша запись на {time} отменена администратором"
        )
    except:
        pass

    bot.answer_callback_query(call.id, "Отменено")


# ================= MAIN HANDLER =================
@bot.message_handler(func=lambda message: True)
def handler(message):

    uid = message.from_user.id
    text = message.text

    if not text:
        return

    # ===== NAME =====
    if uid in state and state[uid]["step"] == "name":
        state[uid]["name"] = text
        state[uid]["step"] = "phone"
        bot.send_message(uid, "Введите телефон:")
        return

    # ===== PHONE =====
    if uid in state and state[uid]["step"] == "phone":

        name = state[uid]["name"]
        phone = text
        slot_id = state[uid]["slot_id"]
        time = state[uid]["time"]

        db.add_booking(uid, name, phone, slot_id, time)
        db.book_slot(slot_id)

        bot.send_message(
            uid,
            f"✅ Запись подтверждена\n👤 {name}\n📞 {phone}\n⏰ {time}",
            reply_markup=main_menu(uid)
        )

        state.pop(uid)
        return

    # ================= USER =================
    if text == "💅 Прайс":
        bot.send_message(uid, "💅 Маникюр — 20€\n💅 Гель — 30€")

    elif text == "📅 Запись":

        slots = db.get_free_slots()

        if not slots:
            bot.send_message(uid, "Нет слотов")
            return

        kb = types.InlineKeyboardMarkup()

        for s in slots:
            kb.add(types.InlineKeyboardButton(
                s[1],
                callback_data=f"slot_{s[0]}"
            ))

        bot.send_message(uid, "Выберите слот:", reply_markup=kb)

    elif text == "📸 Портфолио":

        photos = db.get_photos()

        if not photos:
            bot.send_message(uid, "Пусто")
            return

        for p in photos:
            bot.send_photo(uid, p[1])

    # ================= ADMIN PANEL =================
    elif text == "🔐 Админ панель":

        if uid != config.ADMIN_ID:
            return

        kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
        kb.add("📋 Записи", "➕ Добавить слот")
        kb.add("📸 Фото", "🗑 Слоты")
        kb.add("🚪 Выйти")

        bot.send_message(uid, "Админка", reply_markup=kb)

    # ================= BOOKINGS =================
    elif text == "📋 Записи":

        if uid != config.ADMIN_ID:
            return

        data = db.get_bookings()

        kb = types.InlineKeyboardMarkup()

        for b in data:
            name, phone, time, slot_id, user_id = b

            kb.add(types.InlineKeyboardButton(
                f"❌ {name} {time}",
                callback_data=f"cancel_{slot_id}"
            ))

        bot.send_message(uid, "Записи:", reply_markup=kb)

    # ================= ADD SLOT =================
    elif text == "➕ Добавить слот":

        if uid != config.ADMIN_ID:
            return

        bot.send_message(uid, "Введите слот:")
        state[uid] = {"step": "add_slot"}

    elif uid in state and state[uid]["step"] == "add_slot":
        db.add_slot(text)
        bot.send_message(uid, "Слот добавлен")
        state.pop(uid)
        return

    # ================= SLOTS DELETE =================
    elif text == "🗑 Слоты":

        if uid != config.ADMIN_ID:
            return

        slots = db.get_free_slots()

        kb = types.InlineKeyboardMarkup()

        for s in slots:
            kb.add(types.InlineKeyboardButton(
                f"❌ {s[1]}",
                callback_data=f"delslot_{s[0]}"
            ))

        bot.send_message(uid, "Удаление слотов:", reply_markup=kb)

    elif text == "🚪 Выйти":

        bot.send_message(uid, "Вы вышли", reply_markup=main_menu(uid))


# ================= SLOT DELETE =================
@bot.callback_query_handler(func=lambda call: call.data.startswith("delslot_"))
def delete_slot(call):

    if call.from_user.id != config.ADMIN_ID:
        bot.answer_callback_query(call.id, "Нет доступа")
        return

    slot_id = int(call.data.split("_")[1])

    db.delete_slot(slot_id)

    bot.answer_callback_query(call.id, "Слот удалён")


# ================= PHOTO ADD =================
@bot.message_handler(content_types=['photo'])
def add_photo(message):

    if message.from_user.id != config.ADMIN_ID:
        return

    db.add_photo(message.photo[-1].file_id)
    bot.send_message(message.chat.id, "Фото добавлено")


# ================= RUN =================
bot.polling(none_stop=True)