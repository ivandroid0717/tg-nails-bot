import sqlite3
import config

conn = sqlite3.connect(config.DB_NAME, check_same_thread=False)
cursor = conn.cursor()


def init_db():

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS slots (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        time TEXT,
        is_booked INTEGER DEFAULT 0
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        name TEXT,
        phone TEXT,
        slot_id INTEGER,
        time TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS portfolio (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        file_id TEXT
    )
    """)

    conn.commit()


# ================= SLOTS =================
def add_slot(time):
    cursor.execute("INSERT INTO slots (time) VALUES (?)", (time,))
    conn.commit()

def get_free_slots():
    return cursor.execute(
        "SELECT id, time FROM slots WHERE is_booked = 0"
    ).fetchall()

def get_slot_time(slot_id):
    return cursor.execute(
        "SELECT time FROM slots WHERE id = ?",
        (slot_id,)
    ).fetchone()

def delete_slot(slot_id):
    cursor.execute("DELETE FROM slots WHERE id = ?", (slot_id,))
    conn.commit()

def book_slot(slot_id):
    cursor.execute(
        "UPDATE slots SET is_booked = 1 WHERE id = ?",
        (slot_id,)
    )
    conn.commit()


# ================= BOOKINGS =================
def add_booking(user_id, name, phone, slot_id, time):
    cursor.execute("""
        INSERT INTO bookings (user_id, name, phone, slot_id, time)
        VALUES (?, ?, ?, ?, ?)
    """, (user_id, name, phone, slot_id, time))
    conn.commit()

def get_bookings():
    return cursor.execute(
        "SELECT name, phone, time, slot_id, user_id FROM bookings"
    ).fetchall()

def delete_booking(slot_id):
    cursor.execute("DELETE FROM bookings WHERE slot_id = ?", (slot_id,))
    conn.commit()

def get_booking_by_slot(slot_id):
    return cursor.execute(
        "SELECT user_id, name, time FROM bookings WHERE slot_id = ?",
        (slot_id,)
    ).fetchone()


# ================= PORTFOLIO =================
def add_photo(file_id):
    cursor.execute("INSERT INTO portfolio (file_id) VALUES (?)", (file_id,))
    conn.commit()

def get_photos():
    return cursor.execute("SELECT id, file_id FROM portfolio").fetchall()

def delete_photo(photo_id):
    cursor.execute("DELETE FROM portfolio WHERE id = ?", (photo_id,))
    conn.commit()