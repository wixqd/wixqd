# -*- coding: utf-8 -*-
"""Слой данных: SQLite (пользователи, столы, предметы, сессии, логи)."""
import hashlib
import os
import sqlite3
import sys
import threading
from datetime import datetime

ROLE_TEACHER = "teacher"    # Преподаватель / Контролирующий
ROLE_STUDENT = "student"    # Обучающийся / Работник

ROLE_NAMES = {
    ROLE_TEACHER: "Преподаватель (Контролирующий)",
    ROLE_STUDENT: "Обучающийся (Работник)",
}

_lock = threading.Lock()


def data_dir():
    """Каталог для БД и логов (рядом с exe в портативном режиме)."""
    if getattr(sys, "frozen", False):
        base = os.path.dirname(sys.executable)
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    d = os.path.join(base, "data")
    os.makedirs(d, exist_ok=True)
    return d


DB_PATH = os.path.join(data_dir(), "workbench.db")
LOG_FILE = os.path.join(data_dir(), "app.log")


def _conn():
    c = sqlite3.connect(DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    return c


class _Tx:
    """Контекст: блокировка + транзакция SQLite (commit/rollback, закрытие соединения)."""

    def __init__(self):
        self.c = None

    def __enter__(self):
        _lock.acquire()
        self.c = _conn()
        return self.c

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc_type is None:
                self.c.commit()
            else:
                self.c.rollback()
        finally:
            self.c.close()
            _lock.release()
        return False


def _tx():
    return _Tx()


def hash_password(password, salt):
    return hashlib.sha256((salt + "|" + password).encode("utf-8")).hexdigest()


def init_db():
    with _tx() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS users(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                full_name TEXT DEFAULT '',
                role TEXT NOT NULL CHECK(role IN ('teacher','student')),
                salt TEXT NOT NULL,
                pwd_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tables(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                description TEXT DEFAULT '',
                esp_ip TEXT DEFAULT '',
                online INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS items(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                table_id INTEGER NOT NULL REFERENCES tables(id) ON DELETE CASCADE,
                name TEXT NOT NULL,
                color TEXT NOT NULL,
                shape TEXT DEFAULT 'square',
                pos_x REAL DEFAULT 0.1,
                pos_y REAL DEFAULT 0.1,
                present INTEGER DEFAULT 1,
                cell_id INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS sessions(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                table_id INTEGER,
                started_at TEXT NOT NULL,
                finished_at TEXT
            );
            CREATE TABLE IF NOT EXISTS logs(
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ts TEXT NOT NULL,
                level TEXT NOT NULL,
                username TEXT DEFAULT 'system',
                event TEXT NOT NULL,
                details TEXT DEFAULT ''
            );
            """
        )
        n = c.execute("SELECT COUNT(*) AS n FROM users").fetchone()["n"]
        if n == 0:
            now = datetime.now().isoformat(timespec="seconds")
            for uname, pwd, role, fio in [
                ("admin", "admin123", ROLE_TEACHER, "Иванов И.И. (преподаватель)"),
                ("student", "student123", ROLE_STUDENT, "Петров П.П. (обучающийся)"),
            ]:
                salt = hashlib.md5((uname + now).encode()).hexdigest()[:16]
                c.execute(
                    "INSERT INTO users(username, full_name, role, salt, pwd_hash, created_at)"
                    " VALUES(?,?,?,?,?,?)",
                    (uname, fio, role, salt, hash_password(pwd, salt), now),
                )
    log("Система инициализирована. Созданы учётные записи по умолчанию.", username="system")


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(event, level="INFO", username="system", details=""):
    """Пишет лог в БД и в текстовый файл app.log."""
    line = "%s [%s] %s: %s %s" % (now(), level, username, event, ("- " + details) if details else "")
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except OSError:
        pass
    try:
        with _tx() as c:
            c.execute(
                "INSERT INTO logs(ts, level, username, event, details) VALUES(?,?,?,?,?)",
                (now(), level, username, event, details),
            )
    except sqlite3.Error:
        pass


def get_logs(limit=500, level=None):
    with _tx() as c:
        if level and level != "ВСЕ":
            rows = c.execute(
                "SELECT * FROM logs WHERE level=? ORDER BY id DESC LIMIT ?", (level, limit)
            ).fetchall()
        else:
            rows = c.execute("SELECT * FROM logs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(r) for r in rows]


def clear_logs(username="system"):
    with _tx() as c:
        c.execute("DELETE FROM logs")
    log("Логи очищены", level="WARN", username=username)


# ------------------------- Пользователи -------------------------

def authenticate(username, password):
    """Возвращает dict пользователя или None."""
    with _tx() as c:
        r = c.execute("SELECT * FROM users WHERE username=?", (username.strip(),)).fetchone()
    if not r:
        log("Неудачный вход: неизвестный пользователь", level="WARN", username=username or "?")
        return None
    if hash_password(password, r["salt"]) != r["pwd_hash"]:
        log("Неудачный вход: неверный пароль", level="WARN", username=username)
        return None
    return dict(r)


def list_users():
    with _tx() as c:
        rows = c.execute("SELECT id, username, full_name, role, created_at FROM users ORDER BY id").fetchall()
    return [dict(r) for r in rows]


def add_user(username, password, role, full_name="", creator="system"):
    username = username.strip()
    if not username or not password:
        raise ValueError("Заполните логин и пароль")
    salt = os.urandom(8).hex()
    try:
        with _tx() as c:
            c.execute(
                "INSERT INTO users(username, full_name, role, salt, pwd_hash, created_at) VALUES(?,?,?,?,?,?)",
                (username, full_name, role, salt, hash_password(password, salt), now()),
            )
    except sqlite3.IntegrityError:
        raise ValueError("Пользователь с таким логином уже существует")
    log("Добавлен пользователь", username=creator, details="%s (%s)" % (username, ROLE_NAMES.get(role, role)))


def delete_user(user_id, creator="system"):
    with _tx() as c:
        r = c.execute("SELECT username, role FROM users WHERE id=?", (user_id,)).fetchone()
        if not r:
            return
        if r["role"] == ROLE_TEACHER:
            n = c.execute("SELECT COUNT(*) AS n FROM users WHERE role='teacher'").fetchone()["n"]
            if n <= 1:
                raise ValueError("Нельзя удалить последнего преподавателя")
        c.execute("DELETE FROM users WHERE id=?", (user_id,))
    log("Удалён пользователь: %s" % r["username"], level="WARN", username=creator)


# ------------------------- Столы -------------------------

def list_tables():
    with _tx() as c:
        rows = c.execute("SELECT * FROM tables ORDER BY name").fetchall()
        out = []
        for r in rows:
            d = dict(r)
            items = c.execute("SELECT * FROM items WHERE table_id=?", (r["id"],)).fetchall()
            d["items"] = [dict(i) for i in items]
            out.append(d)
    return out


def get_table(table_id):
    for t in list_tables():
        if t["id"] == table_id:
            return t
    return None


def add_table(name, description="", esp_ip="", creator="system"):
    name = name.strip()
    if not name:
        raise ValueError("Укажите название стола")
    try:
        with _tx() as c:
            cur = c.execute(
                "INSERT INTO tables(name, description, esp_ip, created_at) VALUES(?,?,?,?)",
                (name, description.strip(), esp_ip.strip(), now()),
            )
            tid = cur.lastrowid
    except sqlite3.IntegrityError:
        raise ValueError("Стол с таким названием уже существует")
    log("Добавлен стол: %s" % name, username=creator, details="IP ESP32: %s" % (esp_ip or "не задан"))
    return tid


def update_table(table_id, name, description, esp_ip, creator="system"):
    with _tx() as c:
        c.execute(
            "UPDATE tables SET name=?, description=?, esp_ip=? WHERE id=?",
            (name.strip(), description.strip(), esp_ip.strip(), table_id),
        )
    log("Изменён стол #%s" % table_id, username=creator)


def delete_table(table_id, creator="system"):
    with _tx() as c:
        r = c.execute("SELECT name FROM tables WHERE id=?", (table_id,)).fetchone()
        c.execute("DELETE FROM items WHERE table_id=?", (table_id,))
        c.execute("DELETE FROM tables WHERE id=?", (table_id,))
    if r:
        log("Удалён стол: %s" % r["name"], level="WARN", username=creator)


def set_table_online(table_id, online, creator="system"):
    """Ручная имитация статуса ESP32 (пока нет реальной связи по Wi-Fi)."""
    with _tx() as c:
        c.execute("UPDATE tables SET online=? WHERE id=?", (1 if online else 0, table_id))
    log("Статус ESP32 стола #%s: %s" % (table_id, "on-line" if online else "off-line"), username=creator)


# ------------------------- Предметы -------------------------

def add_item(table_id, name, color, shape="square", pos=(0.1, 0.1), creator="system"):
    with _tx() as c:
        n = c.execute("SELECT COUNT(*) AS n FROM items WHERE table_id=?", (table_id,)).fetchone()["n"]
        c.execute(
            "INSERT INTO items(table_id, name, color, shape, pos_x, pos_y, present, cell_id)"
            " VALUES(?,?,?,?,?,?,1,?)",
            (table_id, name.strip(), color, shape, pos[0], pos[1], n),
        )
    log("На стол #%s добавлен предмет: %s (%s)" % (table_id, name, color), username=creator)


def delete_item(item_id, creator="system"):
    with _tx() as c:
        r = c.execute("SELECT name, table_id FROM items WHERE id=?", (item_id,)).fetchone()
        c.execute("DELETE FROM items WHERE id=?", (item_id,))
    if r:
        log("Удалён предмет '%s' со стола #%s" % (r["name"], r["table_id"]), username=creator)


def set_item_present(item_id, present, username="system", source="UI"):
    """present=1 -> предмет на месте (зелёная LED), 0 -> отсутствует (красная LED).
    Здесь же точка подключения к ESP32 в будущем (отправка команды на контроллер)."""
    with _tx() as c:
        r = c.execute("SELECT i.name, i.table_id, i.present FROM items i WHERE i.id=?", (item_id,)).fetchone()
        if not r:
            return
        c.execute("UPDATE items SET present=? WHERE id=?", (1 if present else 0, item_id))
        msg = "Предмет '%s': %s (источник: %s)" % (r["name"], "на месте" if present else "ОТСУТСТВУЕТ", source)
        lvl = "INFO" if present else "WARN"
        tid = r["table_id"]
    log(msg, level=lvl, username=username, details="стол #%s" % tid)


def reset_items(table_id, username="system"):
    with _tx() as c:
        c.execute("UPDATE items SET present=1 WHERE table_id=?", (table_id,))
    log("Индикация стола #%s сброшена (все предметы на месте)" % table_id, username=username)


# ------------------------- Сессии -------------------------

def start_session(user_id, table_id):
    with _tx() as c:
        cur = c.execute(
            "INSERT INTO sessions(user_id, table_id, started_at) VALUES(?,?,?)", (user_id, table_id, now())
        )
        return cur.lastrowid


def finish_session(session_id):
    with _tx() as c:
        c.execute("UPDATE sessions SET finished_at=? WHERE id=?", (now(), session_id))


def list_sessions(limit=200):
    with _tx() as c:
        rows = c.execute(
            """SELECT s.*, u.username, t.name AS table_name FROM sessions s
               JOIN users u ON u.id=s.user_id LEFT JOIN tables t ON t.id=s.table_id
               ORDER BY s.id DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]
