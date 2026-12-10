import asyncio
import html
import logging
import os
import random
import sqlite3
import time
from datetime import datetime, timedelta

from aiogram import Bot, Dispatcher, F
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.filters import Command, CommandStart, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

# ================= НАСТРОЙКИ (из переменных окружения хостинга) =================
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID = int(os.getenv("ADMIN_ID", "0") or "0")
DB_PATH = os.getenv("DB_PATH", "ege_platform.db")
# ================================================================================

SUBJECTS_SEED = [
    ("russian", "Русский язык", "📝", 27, 210),
    ("math_prof", "Профильная математика", "📐", 19, 235),
    ("math_base", "Базовая математика", "➗", 21, 180),
    ("chemistry", "Химия", "🧪", 34, 210),
    ("biology", "Биология", "🧬", 28, 235),
    ("physics", "Физика", "⚡", 26, 235),
    ("informatics", "Информатика", "💻", 27, 235),
    ("history", "История", "🏛", 21, 210),
    ("social", "Обществознание", "⚖️", 25, 210),
    ("literature", "Литература", "📚", 11, 235),
    ("geography", "География", "🌍", 29, 180),
    ("english", "Английский язык", "🇬🇧", 42, 190),
]

SUBJECT_BLUEPRINTS: dict[str, list[tuple[int, str, int, int]]] = {
    "chemistry": [
        (1, "Строение электронных оболочек атомов", 1, 0),
        (2, "Периодический закон и свойства элементов", 1, 0),
        (3, "Степень окисления и валентность", 1, 0),
        (4, "Химическая связь и кристаллические решетки", 1, 0),
        (5, "Классификация неорганических веществ", 1, 0),
        (6, "Свойства простых веществ и оксидов", 2, 0),
        (7, "Взаимосвязь неорганических веществ", 2, 0),
        (8, "Соответствие: реагенты и продукты", 2, 0),
        (9, "Цепочка неорганических превращений", 1, 0),
        (10, "Классификация и номенклатура органики", 1, 0),
        (11, "Строение органических молекул и изомерия", 1, 0),
        (12, "Свойства углеводородов и спиртов", 1, 0),
        (13, "Свойства азотсодержащих соединений", 1, 0),
        (14, "Соответствие реакций углеводородов", 2, 0),
        (15, "Реакции кислородсодержащей органики", 2, 0),
        (16, "Цепочка органических превращений", 1, 0),
        (17, "Классификация химических реакций", 1, 0),
        (18, "Скорость химической реакции", 1, 0),
        (19, "Окислительно-восстановительные реакции", 1, 0),
        (20, "Электролиз расплавов и растворов", 1, 0),
        (21, "Гидролиз солей и среда раствора (pH)", 1, 0),
        (22, "Смещение химического равновесия", 2, 0),
        (23, "Расчет равновесных концентраций", 2, 0),
        (24, "Качественные реакции", 2, 0),
        (25, "Химия в жизни и промышленность", 1, 0),
        (26, "Задачи на массовую долю вещества", 1, 0),
        (27, "Термохимические расчеты", 1, 0),
        (28, "Расчеты с примесями и выходом", 1, 0),
        (29, "Часть 2: ОВР по перечню веществ", 2, 1),
        (30, "Часть 2: Реакция ионного обмена", 2, 1),
        (31, "Часть 2: Неорганическая цепочка", 4, 1),
        (32, "Часть 2: Органическая цепочка", 5, 1),
        (33, "Часть 2: Вывод формулы органики", 3, 1),
        (34, "Часть 2: Комбинированная расчетная задача", 4, 1),
    ],
    "biology": [
        (1, "Биология как наука, методы и уровни жизни", 1, 0),
        (2, "Прогнозирование результатов эксперимента", 2, 0),
        (3, "Генетическая информация в клетке, хромосомы", 1, 0),
        (4, "Моногибридное и дигибридное скрещивание", 1, 0),
        (5, "Клетка как биологическая система (рисунок)", 1, 0),
        (6, "Установление соответствия по цитологии", 2, 0),
        (7, "Выбор верных характеристик клетки/организма", 2, 0),
        (8, "Последовательность биологических процессов", 2, 0),
        (9, "Многообразие организмов (ботаника/зоология)", 1, 0),
        (10, "Соответствие: растения, грибы, животные", 2, 0),
        (11, "Выбор характеристик царств живой природы", 2, 0),
        (12, "Систематическая последовательность таксонов", 2, 0),
        (13, "Организм человека (анализ схемы/рисунка)", 1, 0),
        (14, "Соответствие: анатомия и физиология человека", 2, 0),
        (15, "Выбор верных суждений о системах органов", 2, 0),
        (16, "Последовательность процессов в организме", 2, 0),
        (17, "Эволюция живой природы (анализ текста)", 2, 0),
        (18, "Экосистемы и экологические закономерности", 2, 0),
        (19, "Соответствие: эволюция и экология", 2, 0),
        (20, "Работа с таблицей или графической схемой", 2, 0),
        (21, "Анализ статистических данных в таблицах", 2, 0),
        (22, "Часть 2: Анализ биологического эксперимента", 3, 1),
        (23, "Часть 2: Переменные и нулевая гипотеза", 3, 1),
        (24, "Часть 2: Анализ изображения объекта", 3, 1),
        (25, "Часть 2: Применение знаний в новой ситуации", 3, 1),
        (26, "Часть 2: Эволюция и экология (обоснование)", 3, 1),
        (27, "Часть 2: Биосинтез белка / циклы / Харди-Вайнберг", 3, 1),
        (28, "Часть 2: Генетическая задача повышенной сложности", 3, 1),
    ],
    "russian": [
        (1, "Средства связи предложений в тексте", 1, 0),
        (2, "Лексическое значение слова", 1, 0),
        (3, "Стилистический анализ текста", 1, 0),
        (4, "Орфоэпические нормы (ударения)", 1, 0),
        (5, "Употребление паронимов", 1, 0),
        (6, "Лексические нормы (исправление ошибок)", 1, 0),
        (7, "Морфологические нормы (формы слов)", 1, 0),
        (8, "Синтаксические нормы (соответствие ошибок)", 2, 0),
        (9, "Правописание корней", 1, 0),
        (10, "Правописание приставок", 1, 0),
        (11, "Правописание суффиксов", 1, 0),
        (12, "Личные окончания глаголов и суффиксы причастий", 1, 0),
        (13, "Слитное и раздельное написание НЕ и НИ", 1, 0),
        (14, "Слитное, дефисное и раздельное написание слов", 1, 0),
        (15, "Правописание Н и НН в разных частях речи", 1, 0),
        (16, "Знаки препинания в ССП и при однородных членах", 1, 0),
        (17, "Знаки препинания при обособленных членах", 1, 0),
        (18, "Вводные слова и обращения", 1, 0),
        (19, "Знаки препинания в СПП", 1, 0),
        (20, "Знаки препинания в предложениях с разными видами связи", 1, 0),
        (21, "Пунктуационный анализ текста", 1, 0),
        (22, "Средства выразительности речи", 2, 0),
        (23, "Смысловая и композиционная целостность текста", 1, 0),
        (24, "Функционально-смысловые типы речи", 1, 0),
        (25, "Лексический анализ фрагмента текста", 1, 0),
        (26, "Средства связи предложений в большом тексте", 1, 0),
        (27, "Часть 2: Сочинение-рассуждение по критериям ФИПИ", 22, 1),
    ],
    "math_prof": [
        (1, "Планиметрия", 1, 0),
        (2, "Векторы на плоскости", 1, 0),
        (3, "Стереометрия", 1, 0),
        (4, "Начала теории вероятностей", 1, 0),
        (5, "Вероятности сложных событий", 1, 0),
        (6, "Простейшие уравнения", 1, 0),
        (7, "Вычисления и преобразования", 1, 0),
        (8, "Производная и первообразная (графики)", 1, 0),
        (9, "Задачи с прикладным содержанием", 1, 0),
        (10, "Текстовые задачи", 1, 0),
        (11, "Графики функций", 1, 0),
        (12, "Наибольшее и наименьшее значение функций", 1, 0),
        (13, "Часть 2: Уравнение и отбор корней", 2, 1),
        (14, "Часть 2: Стереометрическая задача", 3, 1),
        (15, "Часть 2: Неравенство", 2, 1),
        (16, "Часть 2: Финансовая математика", 2, 1),
        (17, "Часть 2: Планиметрическая задача", 3, 1),
        (18, "Часть 2: Задача с параметром", 4, 1),
        (19, "Часть 2: Теория чисел", 4, 1),
    ],
}

SUBJECT_REFERENCES: dict[str, str] = {
    "chemistry": (
        "<b>🧪 Справочные материалы по химии (ЕГЭ)</b>\n\n"
        "На экзамене официально выдаются:\n"
        "• Периодическая система химических элементов Д. И. Менделеева\n"
        "• Таблица растворимости кислот, оснований и солей в воде\n"
        "• Электрохимический ряд напряжений металлов\n\n"
        "<i>Разрешен непрограммируемый калькулятор.</i>"
    ),
    "math_prof": (
        "<b>📐 Справочные материалы (Профильная математика)</b>\n\n"
        "В КИМ выдаются только 5 базовых тригонометрических формул:\n"
        "• sin²α + cos²α = 1\n"
        "• sin 2α = 2·sin α·cos α\n"
        "• cos 2α = cos²α − sin²α\n"
        "• sin(α + β) и cos(α + β)\n\n"
        "<i>Калькулятор запрещен. Остальные формулы нужно знать наизусть.</i>"
    ),
    "russian": (
        "<b>📝 Памятка по Русскому языку (ЕГЭ)</b>\n\n"
        "• Задание №4: опирайтесь на официальный орфоэпический словник ФИПИ.\n"
        "• Задание №5: учите официальный словарик паронимов ФИПИ.\n"
        "• Задание №27 (сочинение): объем от 150 слов, 2 примера-иллюстрации с анализом связи, позиция автора и собственная позиция с обоснованием."
    ),
    "biology": (
        "<b>🧬 Памятка по Биологии (ЕГЭ)</b>\n\n"
        "• В задании №27 обязательно указывать штрих-концы (5' и 3') и направления синтеза.\n"
        "• В задании №28 записывайте генотипы, фенотипы, гаметы и пол потомства.\n"
        "• В заданиях №22–23 формулируйте нулевую гипотезу и объясняйте отрицательный контроль."
    ),
}


# ================= БАЗА ДАННЫХ (SQLite) =================
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                tg_id INTEGER PRIMARY KEY,
                full_name TEXT,
                active_subject_id INTEGER,
                daily_minutes INTEGER DEFAULT 60,
                target_score INTEGER DEFAULT 80,
                exam_months INTEGER DEFAULT 6,
                onboarding_done INTEGER DEFAULT 0,
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS subjects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE,
                title TEXT,
                emoji TEXT,
                total_numbers INTEGER,
                duration_minutes INTEGER DEFAULT 210
            );
            CREATE TABLE IF NOT EXISTS user_subjects (
                tg_id INTEGER,
                subject_id INTEGER,
                PRIMARY KEY (tg_id, subject_id)
            );
            CREATE TABLE IF NOT EXISTS task_numbers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                subject_id INTEGER,
                number INTEGER,
                title TEXT,
                max_score INTEGER DEFAULT 1,
                is_part2 INTEGER DEFAULT 0,
                UNIQUE (subject_id, number)
            );
            CREATE TABLE IF NOT EXISTS webinars (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_number_id INTEGER UNIQUE,
                title TEXT,
                video_url TEXT,
                duration_min INTEGER DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS webinar_progress (
                tg_id INTEGER,
                webinar_id INTEGER,
                is_completed INTEGER DEFAULT 0,
                PRIMARY KEY (tg_id, webinar_id)
            );
            CREATE TABLE IF NOT EXISTS summaries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_number_id INTEGER UNIQUE,
                title TEXT,
                content TEXT,
                short_content TEXT,
                pdf_file_id TEXT
            );
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_number_id INTEGER,
                fipi_id TEXT,
                subtopic TEXT,
                question TEXT,
                correct_answer TEXT,
                explanation TEXT
            );
            CREATE TABLE IF NOT EXISTS attempts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                tg_id INTEGER,
                task_id INTEGER,
                is_correct INTEGER,
                mode TEXT DEFAULT 'training',
                created_at TEXT
            );
            CREATE TABLE IF NOT EXISTS mistakes (
                tg_id INTEGER,
                task_id INTEGER,
                error_count INTEGER DEFAULT 1,
                interval_days INTEGER DEFAULT 1,
                next_review_at TEXT,
                PRIMARY KEY (tg_id, task_id)
            );
            CREATE TABLE IF NOT EXISTS favorites (
                tg_id INTEGER,
                task_number_id INTEGER,
                PRIMARY KEY (tg_id, task_number_id)
            );
            """
        )

        # Безопасная миграция колонок, если база уже создавалась ранее
        for sql in [
            "ALTER TABLE users ADD COLUMN exam_months INTEGER DEFAULT 6",
            "ALTER TABLE users ADD COLUMN onboarding_done INTEGER DEFAULT 0",
            "ALTER TABLE subjects ADD COLUMN duration_minutes INTEGER DEFAULT 210",
            "ALTER TABLE summaries ADD COLUMN short_content TEXT",
            "ALTER TABLE tasks ADD COLUMN subtopic TEXT",
            "ALTER TABLE attempts ADD COLUMN mode TEXT DEFAULT 'training'",
            "ALTER TABLE mistakes ADD COLUMN interval_days INTEGER DEFAULT 1",
            "ALTER TABLE mistakes ADD COLUMN next_review_at TEXT",
        ]:
            try:
                conn.execute(sql)
            except sqlite3.OperationalError:
                pass

        for slug, title, emoji, total, dur in SUBJECTS_SEED:
            conn.execute(
                """INSERT OR IGNORE INTO subjects (slug, title, emoji, total_numbers, duration_minutes)
                VALUES (?, ?, ?, ?, ?)""",
                (slug, title, emoji, total, dur),
            )

        all_subjects = conn.execute("SELECT id, slug, total_numbers FROM subjects").fetchall()
        for subj in all_subjects:
            blueprint = SUBJECT_BLUEPRINTS.get(subj["slug"])
            if blueprint:
                for num, title, max_s, p2 in blueprint:
                    conn.execute(
                        """INSERT OR IGNORE INTO task_numbers
                        (subject_id, number, title, max_score, is_part2)
                        VALUES (?, ?, ?, ?, ?)""",
                        (subj["id"], num, title, max_s, p2),
                    )
            else:
                for num in range(1, subj["total_numbers"] + 1):
                    conn.execute(
                        """INSERT OR IGNORE INTO task_numbers
                        (subject_id, number, title, max_score, is_part2)
                        VALUES (?, ?, ?, 1, 0)""",
                        (subj["id"], num, f"Задание №{num} по спецификации ЕГЭ"),
                    )


def ensure_user(tg_id: int, full_name: str) -> sqlite3.Row:
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        if not row:
            chem = conn.execute("SELECT id FROM subjects WHERE slug = 'chemistry'").fetchone()
            default_subj = chem["id"] if chem else 1
            conn.execute(
                """INSERT INTO users (tg_id, full_name, active_subject_id, created_at)
                VALUES (?, ?, ?, ?)""",
                (tg_id, full_name, default_subj, datetime.now().isoformat()),
            )
            conn.execute(
                "INSERT OR IGNORE INTO user_subjects (tg_id, subject_id) VALUES (?, ?)",
                (tg_id, default_subj),
            )
            row = conn.execute("SELECT * FROM users WHERE tg_id = ?", (tg_id,)).fetchone()
        return row


def progress_bar(percent: int, width: int = 10) -> str:
    p = max(0, min(100, percent))
    filled = round((p / 100) * width)
    return f"{'█' * filled}{'░' * (width - filled)} {p}%"


def normalize_answer(text: str) -> str:
    return text.strip().lower().replace(" ", "").replace(",", ".")


def task_number_progress(tg_id: int, tn_id: int) -> tuple[int, int, int, bool]:
    with get_conn() as conn:
        total = conn.execute(
            "SELECT COUNT(*) AS c FROM tasks WHERE task_number_id = ?", (tn_id,)
        ).fetchone()["c"]
        solved = conn.execute(
            """SELECT COUNT(DISTINCT a.task_id) AS c
            FROM attempts a JOIN tasks t ON t.id = a.task_id
            WHERE a.tg_id = ? AND t.task_number_id = ? AND a.is_correct = 1""",
            (tg_id, tn_id),
        ).fetchone()["c"]
        web = conn.execute(
            "SELECT id FROM webinars WHERE task_number_id = ?", (tn_id,)
        ).fetchone()
        web_done = False
        if web:
            wp = conn.execute(
                "SELECT is_completed FROM webinar_progress WHERE tg_id = ? AND webinar_id = ?",
                (tg_id, web["id"]),
            ).fetchone()
            web_done = bool(wp and wp["is_completed"])

    if total == 0 and not web:
        return 0, 0, 0, False
    if total == 0:
        return (30 if web_done else 0), 0, 0, web_done

    task_part = round(70 * (solved / total)) if web else round(100 * (solved / total))
    web_part = 30 if (web and web_done) else 0
    return min(100, task_part + web_part), solved, total, web_done


def record_mistake(conn: sqlite3.Connection, tg_id: int, task_id: int) -> None:
    next_rev = (datetime.now() + timedelta(days=1)).isoformat()
    conn.execute(
        """INSERT INTO mistakes (tg_id, task_id, error_count, interval_days, next_review_at)
        VALUES (?, ?, 1, 1, ?)
        ON CONFLICT(tg_id, task_id) DO UPDATE SET
            error_count = error_count + 1,
            interval_days = 1,
            next_review_at = excluded.next_review_at""",
        (tg_id, task_id, next_rev),
    )


def due_mistakes_count(conn: sqlite3.Connection, tg_id: int) -> int:
    now_iso = datetime.now().isoformat()
    return conn.execute(
        """SELECT COUNT(*) AS c FROM mistakes
        WHERE tg_id = ? AND (next_review_at IS NULL OR next_review_at <= ?)""",
        (tg_id, now_iso),
    ).fetchone()["c"]


# ================= СОСТОЯНИЯ FSM =================
class PracticeState(StatesGroup):
    answering = State()


class MockExamState(StatesGroup):
    answering = State()


class MistakeState(StatesGroup):
    retrying = State()


class AdminState(StatesGroup):
    task_choose_num = State()
    task_fipi_id = State()
    task_subtopic = State()
    task_question = State()
    task_answer = State()
    task_explanation = State()

    web_choose_num = State()
    web_title = State()
    web_duration = State()
    web_url = State()

    sum_choose_num = State()
    sum_text = State()
    sum_short = State()
    sum_pdf = State()

    broadcast_text = State()


# ================= КЛАВИАТУРЫ =================
def reply_nav_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="🏠 Главное меню"),
                KeyboardButton(text="📅 План"),
                KeyboardButton(text="🔁 Ошибки"),
            ]
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


def main_menu_kb(tg_id: int, mistakes_due: int) -> InlineKeyboardMarkup:
    b = InlineKeyboardBuilder()
    m_label = f"🔁 Повторение ошибок ({mistakes_due})" if mistakes_due else "🔁 Повторение ошибок"
    b.row(
        InlineKeyboardButton(text="📚 Мои предметы", callback_data="menu:subjects"),
        InlineKeyboardButton(text="📅 Мой план (6 мес.)", callback_data="menu:plan"),
    )
    b.row(
        InlineKeyboardButton(text="🏛 Банк заданий ФИПИ", callback_data="menu:fipi"),
        InlineKeyboardButton(text="📝 Пробный ЕГЭ", callback_data="menu:mock"),
    )
    b.row(
        InlineKeyboardButton(text="🎥 Вебинары", callback_data="menu:webinars"),
        InlineKeyboardButton(text="📄 Конспекты", callback_data="menu:summaries"),
    )
    b.row(
        InlineKeyboardButton(text="✍️ Домашние задания", callback_data="menu:hw"),
        InlineKeyboardButton(text=m_label, callback_data="menu:mistakes"),
    )
    b.row(
        InlineKeyboardButton(text="📊 Моя статистика", callback_data="menu:stats"),
        InlineKeyboardButton(text="⭐ Избранное", callback_data="menu:favorites"),
    )
    b.row(InlineKeyboardButton(text="⚙️ Настройки", callback_data="menu:settings"))
    if ADMIN_ID and tg_id == ADMIN_ID:
        b.row(InlineKeyboardButton(text="🛠 Админ-панель", callback_data="adm:home"))
    return b.as_markup()


async def safe_edit(cb: CallbackQuery, text: str, markup: InlineKeyboardMarkup) -> None:
    try:
        await cb.message.edit_text(text, reply_markup=markup)
    except TelegramBadRequest:
        pass
    await cb.answer()


# ================= ДИСПЕТЧЕР И ГЛАВНОЕ МЕНЮ =================
dp = Dispatcher(storage=MemoryStorage())


def build_home_payload(tg_id: int, full_name: str) -> tuple[str, InlineKeyboardMarkup]:
    user = ensure_user(tg_id, full_name)
    with get_conn() as conn:
        subj = conn.execute(
            "SELECT * FROM subjects WHERE id = ?", (user["active_subject_id"],)
        ).fetchone()
        m_due = due_mistakes_count(conn, tg_id)
        solved_all = conn.execute(
            "SELECT COUNT(*) AS c FROM attempts WHERE tg_id = ? AND is_correct = 1", (tg_id,)
        ).fetchone()["c"]
        total_subj_tasks = conn.execute(
            """SELECT COUNT(*) AS c FROM tasks t
            JOIN task_numbers tn ON tn.id = t.task_number_id
            WHERE tn.subject_id = ?""",
            (user["active_subject_id"],),
        ).fetchone()["c"]
        solved_subj_tasks = conn.execute(
            """SELECT COUNT(DISTINCT a.task_id) AS c FROM attempts a
            JOIN tasks t ON t.id = a.task_id
            JOIN task_numbers tn ON tn.id = t.task_number_id
            WHERE a.tg_id = ? AND a.is_correct = 1 AND tn.subject_id = ?""",
            (tg_id, user["active_subject_id"]),
        ).fetchone()["c"]

    pct = round((solved_subj_tasks / total_subj_tasks) * 100) if total_subj_tasks else 0
    subj_text = f"{subj['emoji']} {subj['title']}" if subj else "Не выбран"
    text = (
        f"<b>🎓 Платформа подготовки к ЕГЭ</b>\n\n"
        f"Активный предмет: <b>{subj_text}</b>\n"
        f"Прогресс предмета: <code>{progress_bar(pct)}</code>\n"
        f"Цель: <b>{user['target_score']}+</b> • План: <b>{user['exam_months']} мес.</b> ({user['daily_minutes']} мин/день)\n"
        f"Всего верных решений: <b>{solved_all}</b>\n\n"
        f"Выберите раздел:"
    )
    return text, main_menu_kb(tg_id, m_due)


@dp.message(CommandStart(), StateFilter("*"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = ensure_user(message.from_user.id, message.from_user.full_name)
    await message.answer(
        "Навигация закреплена внизу экрана.", reply_markup=reply_nav_kb()
    )
    if not user["onboarding_done"]:
        await send_onboarding_step1(message, message.from_user.id)
        return
    text, kb = build_home_payload(message.from_user.id, message.from_user.full_name)
    await message.answer(text, reply_markup=kb)


@dp.message(Command("myid"), StateFilter("*"))
async def cmd_myid(message: Message) -> None:
    await message.answer(
        f"Твой Telegram ID: <code>{message.from_user.id}</code>\n\n"
        "Добавь переменную окружения <code>ADMIN_ID</code> с этим числом на хостинге "
        "и перезапусти бота — в меню появится 🛠 Админ-панель."
    )


@dp.message(F.text == "🏠 Главное меню", StateFilter("*"))
async def msg_home(message: Message, state: FSMContext) -> None:
    await state.clear()
    text, kb = build_home_payload(message.from_user.id, message.from_user.full_name)
    await message.answer(text, reply_markup=kb)


@dp.callback_query(F.data == "menu:home", StateFilter("*"))
async def cb_home(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    text, kb = build_home_payload(cb.from_user.id, cb.from_user.full_name)
    await safe_edit(cb, text, kb)


# ================= ОНБОРДИНГ =================
def build_onboarding_subjects_kb(tg_id: int) -> InlineKeyboardMarkup:
    with get_conn() as conn:
        all_s = conn.execute("SELECT * FROM subjects ORDER BY id").fetchall()
        chosen = {
            r["subject_id"]
            for r in conn.execute(
                "SELECT subject_id FROM user_subjects WHERE tg_id = ?", (tg_id,)
            ).fetchall()
        }
    b = InlineKeyboardBuilder()
    for s in all_s:
        mark = "✅" if s["id"] in chosen else "▫️"
        b.button(text=f"{mark} {s['emoji']} {s['title']}", callback_data=f"onb:toggle:{s['id']}")
    b.adjust(2)
    if chosen:
        b.row(
            InlineKeyboardButton(
                text=f"➡️ Далее ({len(chosen)} выбр.)", callback_data="onb:step2"
            )
        )
    return b.as_markup()


async def send_onboarding_step1(target: Message | CallbackQuery, tg_id: int) -> None:
    text = (
        "<b>👋 Добро пожаловать! Настроим твой план за 30 секунд.</b>\n\n"
        "<b>Шаг 1 из 3:</b> Выбери предметы ЕГЭ, которые будешь сдавать:"
    )
    kb = build_onboarding_subjects_kb(tg_id)
    if isinstance(target, CallbackQuery):
        await safe_edit(target, text, kb)
    else:
        await target.answer(text, reply_markup=kb)


@dp.callback_query(F.data.startswith("onb:toggle:"))
async def cb_onb_toggle(cb: CallbackQuery) -> None:
    sid = int(cb.data.split(":")[2])
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT 1 FROM user_subjects WHERE tg_id = ? AND subject_id = ?",
            (cb.from_user.id, sid),
        ).fetchone()
        if exists:
            conn.execute(
                "DELETE FROM user_subjects WHERE tg_id = ? AND subject_id = ?",
                (cb.from_user.id, sid),
            )
        else:
            conn.execute(
                "INSERT INTO user_subjects (tg_id, subject_id) VALUES (?, ?)",
                (cb.from_user.id, sid),
            )
            conn.execute(
                "UPDATE users SET active_subject_id = ? WHERE tg_id = ?",
                (sid, cb.from_user.id),
            )
    await safe_edit(
        cb,
        "<b>Шаг 1 из 3:</b> Выбери предметы ЕГЭ, которые будешь сдавать:",
        build_onboarding_subjects_kb(cb.from_user.id),
    )


@dp.callback_query(F.data == "onb:step2")
async def cb_onb_step2(cb: CallbackQuery) -> None:
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="⏱ 30 минут в день", callback_data="onb:time:30"))
    b.row(InlineKeyboardButton(text="⏱ 1 час в день", callback_data="onb:time:60"))
    b.row(InlineKeyboardButton(text="🔥 1.5–2 часа в день", callback_data="onb:time:105"))
    await safe_edit(
        cb,
        "<b>Шаг 2 из 3:</b> Сколько времени в день ты готов(а) заниматься?",
        b.as_markup(),
    )


@dp.callback_query(F.data.startswith("onb:time:"))
async def cb_onb_step3(cb: CallbackQuery) -> None:
    mins = int(cb.data.split(":")[2])
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET daily_minutes = ? WHERE tg_id = ?", (mins, cb.from_user.id)
        )
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="🎯 65+ баллов", callback_data="onb:target:65"))
    b.row(InlineKeyboardButton(text="🎯 80+ баллов", callback_data="onb:target:80"))
    b.row(InlineKeyboardButton(text="🏆 90–100 баллов", callback_data="onb:target:95"))
    await safe_edit(
        cb,
        "<b>Шаг 3 из 3:</b> Какой балл ЕГЭ ты хочешь получить?",
        b.as_markup(),
    )


@dp.callback_query(F.data.startswith("onb:target:"))
async def cb_onb_finish(cb: CallbackQuery) -> None:
    target = int(cb.data.split(":")[2])
    with get_conn() as conn:
        first_subj = conn.execute(
            "SELECT subject_id FROM user_subjects WHERE tg_id = ? LIMIT 1",
            (cb.from_user.id,),
        ).fetchone()
        active_id = first_subj["subject_id"] if first_subj else 1
        conn.execute(
            """UPDATE users
            SET target_score = ?, onboarding_done = 1, active_subject_id = ?
            WHERE tg_id = ?""",
            (target, active_id, cb.from_user.id),
        )
    text, kb = build_home_payload(cb.from_user.id, cb.from_user.full_name)
    await safe_edit(cb, f"✅ <b>План настроен!</b>\n\n{text}", kb)


# ================= МОИ ПРЕДМЕТЫ =================
@dp.callback_query(F.data == "menu:subjects")
async def cb_my_subjects(cb: CallbackQuery) -> None:
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT s.* FROM subjects s
            JOIN user_subjects us ON us.subject_id = s.id
            WHERE us.tg_id = ? ORDER BY s.id""",
            (cb.from_user.id,),
        ).fetchall()

    b = InlineKeyboardBuilder()
    for s in rows:
        mark = "🟢 " if s["id"] == user["active_subject_id"] else ""
        b.row(
            InlineKeyboardButton(
                text=f"{mark}{s['emoji']} {s['title']}", callback_data=f"subj:active:{s['id']}"
            ),
            InlineKeyboardButton(text="📋 Номера ЕГЭ", callback_data=f"cat:{s['id']}:1"),
        )
    b.row(InlineKeyboardButton(text="➕ Добавить / убрать предметы", callback_data="subj:edit"))
    b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
    await safe_edit(
        cb,
        "<b>📚 Мои предметы</b>\n\n🟢 — активный предмет. Нажмите на название для выбора или «Номера ЕГЭ» для перехода к каталогу:",
        b.as_markup(),
    )


@dp.callback_query(F.data == "subj:edit")
async def cb_edit_subjects(cb: CallbackQuery) -> None:
    with get_conn() as conn:
        all_s = conn.execute("SELECT * FROM subjects ORDER BY id").fetchall()
        chosen = {
            r["subject_id"]
            for r in conn.execute(
                "SELECT subject_id FROM user_subjects WHERE tg_id = ?", (cb.from_user.id,)
            ).fetchall()
        }
    b = InlineKeyboardBuilder()
    for s in all_s:
        mark = "✅" if s["id"] in chosen else "▫️"
        b.button(text=f"{mark} {s['emoji']} {s['title']}", callback_data=f"subj:toggle:{s['id']}")
    b.adjust(2)
    b.row(InlineKeyboardButton(text="⬅️ Готово", callback_data="menu:subjects"))
    await safe_edit(cb, "<b>Выбор предметов ЕГЭ</b>\n\nОтметьте нужные предметы:", b.as_markup())


@dp.callback_query(F.data.startswith("subj:toggle:"))
async def cb_toggle_subject(cb: CallbackQuery) -> None:
    sid = int(cb.data.split(":")[2])
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT 1 FROM user_subjects WHERE tg_id = ? AND subject_id = ?",
            (cb.from_user.id, sid),
        ).fetchone()
        if exists:
            conn.execute(
                "DELETE FROM user_subjects WHERE tg_id = ? AND subject_id = ?",
                (cb.from_user.id, sid),
            )
        else:
            conn.execute(
                "INSERT INTO user_subjects (tg_id, subject_id) VALUES (?, ?)",
                (cb.from_user.id, sid),
            )
            conn.execute(
                "UPDATE users SET active_subject_id = ? WHERE tg_id = ? AND active_subject_id IS NULL",
                (sid, cb.from_user.id),
            )
    await cb_edit_subjects(cb)


@dp.callback_query(F.data.startswith("subj:active:"))
async def cb_set_active_subject(cb: CallbackQuery) -> None:
    sid = int(cb.data.split(":")[2])
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET active_subject_id = ? WHERE tg_id = ?", (sid, cb.from_user.id)
        )
    await cb_my_subjects(cb)


@dp.callback_query(F.data.startswith("subj:ref:"))
async def cb_subject_ref(cb: CallbackQuery) -> None:
    sid = int(cb.data.split(":")[2])
    with get_conn() as conn:
        subj = conn.execute("SELECT * FROM subjects WHERE id = ?", (sid,)).fetchone()
    ref_text = SUBJECT_REFERENCES.get(
        subj["slug"],
        f"<b>{subj['emoji']} Справочник: {subj['title']}</b>\n\n"
        f"Длительность экзамена: <b>{subj['duration_minutes']} мин</b>.\n"
        f"Количество номеров в варианте: <b>{subj['total_numbers']}</b>.",
    )
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="⬅️ К каталогу номеров", callback_data=f"cat:{sid}:1"))
    await safe_edit(cb, ref_text, b.as_markup())


# ================= КАТАЛОГ НОМЕРОВ И СТРАНИЦА ЗАДАНИЯ =================
@dp.callback_query(F.data == "menu:fipi")
async def cb_fipi_entry(cb: CallbackQuery) -> None:
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    await show_catalog(cb, user["active_subject_id"], page=1)


@dp.callback_query(F.data.startswith("cat:"))
async def cb_catalog_page(cb: CallbackQuery) -> None:
    _, sid, page = cb.data.split(":")
    await show_catalog(cb, int(sid), int(page))


async def show_catalog(cb: CallbackQuery, subject_id: int, page: int) -> None:
    per_page = 8
    with get_conn() as conn:
        subj = conn.execute("SELECT * FROM subjects WHERE id = ?", (subject_id,)).fetchone()
        nums = conn.execute(
            "SELECT * FROM task_numbers WHERE subject_id = ? ORDER BY number", (subject_id,)
        ).fetchall()

    total_pages = max(1, (len(nums) + per_page - 1) // per_page)
    page = max(1, min(page, total_pages))
    chunk = nums[(page - 1) * per_page : page * per_page]

    b = InlineKeyboardBuilder()
    for tn in chunk:
        pct, _, _, _ = task_number_progress(cb.from_user.id, tn["id"])
        icon = "🟢" if pct >= 80 else ("🟡" if pct > 0 else "⚪")
        b.button(text=f"{icon} №{tn['number']} — {pct}%", callback_data=f"tn:{tn['id']}")
    b.adjust(2)

    nav = []
    if page > 1:
        nav.append(InlineKeyboardButton(text="◀️ Назад", callback_data=f"cat:{subject_id}:{page - 1}"))
    nav.append(InlineKeyboardButton(text=f"{page}/{total_pages}", callback_data="noop"))
    if page < total_pages:
        nav.append(InlineKeyboardButton(text="Вперёд ▶️", callback_data=f"cat:{subject_id}:{page + 1}"))
    b.row(*nav)
    b.row(
        InlineKeyboardButton(
            text=f"{subj['emoji']} Справочник предмета", callback_data=f"subj:ref:{subject_id}"
        )
    )
    b.row(
        InlineKeyboardButton(text="📚 Предметы", callback_data="menu:subjects"),
        InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home"),
    )
    await safe_edit(
        cb,
        f"<b>{subj['emoji']} {subj['title']} — Каталог номеров ЕГЭ</b>\n\n"
        f"Всего номеров: <b>{len(nums)}</b>. Выберите номер задания:",
        b.as_markup(),
    )


@dp.callback_query(F.data.startswith("tn:"))
async def cb_task_number_card(cb: CallbackQuery) -> None:
    tn_id = int(cb.data.split(":")[1])
    await render_task_number_card(cb, tn_id)


async def render_task_number_card(cb: CallbackQuery, tn_id: int) -> None:
    with get_conn() as conn:
        tn = conn.execute("SELECT * FROM task_numbers WHERE id = ?", (tn_id,)).fetchone()
        subj = conn.execute("SELECT * FROM subjects WHERE id = ?", (tn["subject_id"],)).fetchone()
        has_web = conn.execute("SELECT 1 FROM webinars WHERE task_number_id = ?", (tn_id,)).fetchone() is not None
        has_sum = conn.execute("SELECT 1 FROM summaries WHERE task_number_id = ?", (tn_id,)).fetchone() is not None
        is_fav = conn.execute(
            "SELECT 1 FROM favorites WHERE tg_id = ? AND task_number_id = ?",
            (cb.from_user.id, tn_id),
        ).fetchone() is not None

    pct, solved, total, web_done = task_number_progress(cb.from_user.id, tn_id)
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(text="🎥 Вебинар", callback_data=f"web:view:{tn_id}"),
        InlineKeyboardButton(text="📄 Конспект", callback_data=f"sum:full:{tn_id}"),
    )
    b.row(InlineKeyboardButton(text="🏛 Практика — банк ФИПИ", callback_data=f"prac:menu:{tn_id}"))
    b.row(
        InlineKeyboardButton(text="✍️ Домашнее задание", callback_data=f"hw:view:{tn_id}"),
        InlineKeyboardButton(text="✅ Контрольный тест", callback_data=f"ctrl:start:{tn_id}"),
    )
    b.row(
        InlineKeyboardButton(
            text="⭐ Убрать из избранного" if is_fav else "☆ В избранное",
            callback_data=f"fav:toggle:{tn_id}",
        )
    )
    b.row(
        InlineKeyboardButton(text="⬅️ К номерам", callback_data=f"cat:{tn['subject_id']}:1"),
        InlineKeyboardButton(text="🏠 Меню", callback_data="menu:home"),
    )

    part_text = "Часть 2 (развернутый ответ)" if tn["is_part2"] else "Часть 1 (краткий ответ)"
    web_status = "✅ просмотрен" if web_done else ("доступен" if has_web else "в разработке")
    text = (
        f"<b>{subj['emoji']} {subj['title'].upper()} → ЗАДАНИЕ №{tn['number']}</b>\n"
        f"<i>{html.escape(tn['title'])}</i>\n\n"
        f"Тип: {part_text} • Макс. балл: <b>{tn['max_score']}</b>\n"
        f"Прогресс: <code>{progress_bar(pct)}</code>\n\n"
        f"🎥 Вебинар: <b>{web_status}</b>\n"
        f"📄 Конспект: <b>{'доступен' if has_sum else 'в разработке'}</b>\n"
        f"🏛 Банк ФИПИ: <b>{solved}/{total}</b>"
    )
    await safe_edit(cb, text, b.as_markup())


# ================= ВЕБИНАРЫ И КОНСПЕКТЫ =================
@dp.callback_query(F.data == "menu:webinars")
async def cb_menu_webinars(cb: CallbackQuery) -> None:
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT w.id, w.title, tn.id AS tn_id, tn.number
            FROM webinars w
            JOIN task_numbers tn ON tn.id = w.task_number_id
            WHERE tn.subject_id = ? ORDER BY tn.number LIMIT 12""",
            (user["active_subject_id"],),
        ).fetchall()
    b = InlineKeyboardBuilder()
    for r in rows:
        b.row(
            InlineKeyboardButton(
                text=f"▶️ №{r['number']}: {r['title'][:32]}",
                callback_data=f"web:view:{r['tn_id']}",
            )
        )
    b.row(InlineKeyboardButton(text="📋 Каталог номеров", callback_data="menu:fipi"))
    b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
    text = (
        "<b>🎥 Вебинары активного предмета</b>\n\nВыберите урок:"
        if rows
        else "<b>🎥 Вебинары</b>\n\nВебинары по этому предмету сейчас в разработке. Администратор может добавить их через 🛠 Админ-панель."
    )
    await safe_edit(cb, text, b.as_markup())


@dp.callback_query(F.data.startswith("web:view:"))
async def cb_webinar_view(cb: CallbackQuery) -> None:
    tn_id = int(cb.data.split(":")[2])
    with get_conn() as conn:
        web = conn.execute("SELECT * FROM webinars WHERE task_number_id = ?", (tn_id,)).fetchone()
        done = False
        if web:
            wp = conn.execute(
                "SELECT is_completed FROM webinar_progress WHERE tg_id = ? AND webinar_id = ?",
                (cb.from_user.id, web["id"]),
            ).fetchone()
            done = bool(wp and wp["is_completed"])

    b = InlineKeyboardBuilder()
    if web and web["video_url"]:
        b.row(InlineKeyboardButton(text="▶️ Смотреть вебинар", url=web["video_url"]))
        b.row(
            InlineKeyboardButton(
                text="✅ Просмотрен (снять)" if done else "☑️ Отметить просмотренным",
                callback_data=f"web:done:{web['id']}:{tn_id}",
            )
        )
        b.row(
            InlineKeyboardButton(text="📄 Конспект", callback_data=f"sum:full:{tn_id}"),
            InlineKeyboardButton(text="🏛 Практика", callback_data=f"prac:menu:{tn_id}"),
        )
        dur = f"{web['duration_min']} мин" if web["duration_min"] else "не указана"
        text = (
            f"<b>🎥 {html.escape(web['title'])}</b>\n\n"
            f"⏱ Длительность: <b>{dur}</b>\n"
            f"📌 Статус: <b>{'просмотрен' if done else 'не завершен'}</b>"
        )
    else:
        text = (
            "<b>🎥 Вебинар в разработке</b>\n\n"
            "Видеозапись еще не загружена. Когда администратор добавит ссылку, она появится здесь."
        )
    b.row(InlineKeyboardButton(text="⬅️ К заданию", callback_data=f"tn:{tn_id}"))
    await safe_edit(cb, text, b.as_markup())


@dp.callback_query(F.data.startswith("web:done:"))
async def cb_webinar_done(cb: CallbackQuery) -> None:
    _, _, web_id_s, tn_id_s = cb.data.split(":")
    web_id, tn_id = int(web_id_s), int(tn_id_s)
    with get_conn() as conn:
        row = conn.execute(
            "SELECT is_completed FROM webinar_progress WHERE tg_id = ? AND webinar_id = ?",
            (cb.from_user.id, web_id),
        ).fetchone()
        new_val = 0 if (row and row["is_completed"]) else 1
        conn.execute(
            """INSERT INTO webinar_progress (tg_id, webinar_id, is_completed) VALUES (?, ?, ?)
            ON CONFLICT(tg_id, webinar_id) DO UPDATE SET is_completed = excluded.is_completed""",
            (cb.from_user.id, web_id, new_val),
        )
    cb.data = f"web:view:{tn_id}"
    await cb_webinar_view(cb)


@dp.callback_query(F.data == "menu:summaries")
async def cb_menu_summaries(cb: CallbackQuery) -> None:
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT s.title, tn.id AS tn_id, tn.number
            FROM summaries s
            JOIN task_numbers tn ON tn.id = s.task_number_id
            WHERE tn.subject_id = ? ORDER BY tn.number LIMIT 12""",
            (user["active_subject_id"],),
        ).fetchall()
    b = InlineKeyboardBuilder()
    for r in rows:
        b.row(
            InlineKeyboardButton(
                text=f"📄 №{r['number']}: {r['title'][:32]}",
                callback_data=f"sum:full:{r['tn_id']}",
            )
        )
    b.row(InlineKeyboardButton(text="📋 Каталог номеров", callback_data="menu:fipi"))
    b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
    text = (
        "<b>📄 Конспекты активного предмета</b>\n\nВыберите тему:"
        if rows
        else "<b>📄 Конспекты</b>\n\nКонспекты и PDF по этому предмету пока в разработке."
    )
    await safe_edit(cb, text, b.as_markup())


@dp.callback_query(F.data.startswith("sum:"))
async def cb_summary_handler(cb: CallbackQuery) -> None:
    parts = cb.data.split(":")
    action = parts[1]
    val_id = int(parts[2])

    if action == "pdf":
        with get_conn() as conn:
            row = conn.execute("SELECT * FROM summaries WHERE id = ?", (val_id,)).fetchone()
        if row and row["pdf_file_id"]:
            await cb.message.answer_document(
                row["pdf_file_id"], caption=f"📄 PDF-конспект: {row['title']}"
            )
            await cb.answer("PDF отправлен")
        else:
            await cb.answer("PDF еще не загружен", show_alert=True)
        return

    tn_id = val_id
    short_mode = action == "short"
    with get_conn() as conn:
        row = conn.execute("SELECT * FROM summaries WHERE task_number_id = ?", (tn_id,)).fetchone()

    b = InlineKeyboardBuilder()
    if row:
        if short_mode:
            b.row(InlineKeyboardButton(text="📖 Полный конспект", callback_data=f"sum:full:{tn_id}"))
            body = row["short_content"] or row["content"] or ""
            mode_label = "Краткая шпаргалка"
        else:
            if row["short_content"]:
                b.row(InlineKeyboardButton(text="⚡ Краткая шпаргалка", callback_data=f"sum:short:{tn_id}"))
            body = row["content"] or ""
            mode_label = "Полный конспект"

        if row["pdf_file_id"]:
            b.row(InlineKeyboardButton(text="📥 Скачать PDF", callback_data=f"sum:pdf:{row['id']}"))
        else:
            b.row(InlineKeyboardButton(text="⏳ PDF готовится", callback_data="noop"))

        text = f"<b>📄 {html.escape(row['title'])} ({mode_label})</b>\n\n{html.escape(body[:3500])}"
    else:
        text = "<b>📄 Конспект в разработке</b>\n\nКонспект и PDF еще не добавлены методистом."

    b.row(
        InlineKeyboardButton(text="🏛 Практика ФИПИ", callback_data=f"prac:menu:{tn_id}"),
        InlineKeyboardButton(text="⬅️ К заданию", callback_data=f"tn:{tn_id}"),
    )
    await safe_edit(cb, text, b.as_markup())


@dp.callback_query(F.data.startswith("hw:view:"))
async def cb_hw_view(cb: CallbackQuery) -> None:
    tn_id = int(cb.data.split(":")[2])
    with get_conn() as conn:
        cnt = conn.execute("SELECT COUNT(*) AS c FROM tasks WHERE task_number_id = ?", (tn_id,)).fetchone()["c"]
    b = InlineKeyboardBuilder()
    if cnt > 0:
        b.row(
            InlineKeyboardButton(
                text="🚀 Начать ДЗ (режим тренировки)",
                callback_data=f"prac:start:{tn_id}:seq:training",
            )
        )
        b.row(
            InlineKeyboardButton(
                text="✅ Итоговый мини-тест (экзамен)",
                callback_data=f"ctrl:start:{tn_id}",
            )
        )
    b.row(InlineKeyboardButton(text="⬅️ К заданию", callback_data=f"tn:{tn_id}"))
    await safe_edit(
        cb,
        f"<b>✍️ Домашнее задание</b>\n\nДоступно заданий для отработки: <b>{cnt}</b>.\n"
        "Рекомендуемый порядок: вебинар → конспект → тренировка → контрольный тест.",
        b.as_markup(),
    )


# ================= ПРАКТИКА ФИПИ И КОНТРОЛЬНЫЙ ТЕСТ =================
@dp.callback_query(F.data.startswith("prac:menu:"))
async def cb_practice_menu(cb: CallbackQuery) -> None:
    tn_id = int(cb.data.split(":")[2])
    with get_conn() as conn:
        cnt = conn.execute("SELECT COUNT(*) AS c FROM tasks WHERE task_number_id = ?", (tn_id,)).fetchone()["c"]
    b = InlineKeyboardBuilder()
    if cnt > 0:
        b.row(
            InlineKeyboardButton(
                text="📋 Подряд • Тренировка", callback_data=f"prac:start:{tn_id}:seq:training"
            )
        )
        b.row(
            InlineKeyboardButton(
                text="🎲 Случайно • Тренировка", callback_data=f"prac:start:{tn_id}:rnd:training"
            )
        )
        b.row(
            InlineKeyboardButton(
                text="⏱ Режим экзамена (проверка в конце)",
                callback_data=f"prac:start:{tn_id}:rnd:exam",
            )
        )
        text = (
            f"<b>🏛 Практика — открытый банк ФИПИ</b>\n\n"
            f"Доступно прототипов: <b>{cnt}</b>\n"
            "Выберите порядок и режим решения:"
        )
    else:
        text = (
            "<b>🏛 Банк заданий ФИПИ</b>\n\n"
            "Прототипы ФИПИ по этому номеру еще не загружены.\n"
            "Добавляйте официальные задания через <b>🛠 Админ-панель</b>."
        )
    b.row(InlineKeyboardButton(text="⬅️ К заданию", callback_data=f"tn:{tn_id}"))
    await safe_edit(cb, text, b.as_markup())


@dp.callback_query(F.data.startswith("ctrl:start:"))
async def cb_control_test_start(cb: CallbackQuery, state: FSMContext) -> None:
    tn_id = int(cb.data.split(":")[2])
    with get_conn() as conn:
        ids = [
            r["id"]
            for r in conn.execute(
                "SELECT id FROM tasks WHERE task_number_id = ?", (tn_id,)
            ).fetchall()
        ]
    if not ids:
        await cb.answer("Для контрольного теста сначала добавьте задания в этот номер", show_alert=True)
        return
    random.shuffle(ids)
    ids = ids[:5]
    await state.set_state(PracticeState.answering)
    await state.set_data(
        {
            "task_ids": ids,
            "idx": 0,
            "correct": 0,
            "tn_id": tn_id,
            "mode": "control",
            "weak_subtopics": [],
        }
    )
    await send_current_practice_task(cb, state)


@dp.callback_query(F.data.startswith("prac:start:"))
async def cb_practice_start(cb: CallbackQuery, state: FSMContext) -> None:
    _, _, tn_id_s, order, mode = cb.data.split(":")
    tn_id = int(tn_id_s)
    with get_conn() as conn:
        ids = [
            r["id"]
            for r in conn.execute(
                "SELECT id FROM tasks WHERE task_number_id = ? ORDER BY id", (tn_id,)
            ).fetchall()
        ]
    if order == "rnd":
        random.shuffle(ids)
    await state.set_state(PracticeState.answering)
    await state.set_data(
        {
            "task_ids": ids,
            "idx": 0,
            "correct": 0,
            "tn_id": tn_id,
            "mode": mode,
            "weak_subtopics": [],
        }
    )
    await send_current_practice_task(cb, state)


async def send_current_practice_task(target: Message | CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    task_ids: list[int] = data["task_ids"]
    idx: int = data["idx"]
    tn_id: int = data["tn_id"]
    mode: str = data["mode"]

    if idx >= len(task_ids):
        score = data["correct"]
        total = len(task_ids)
        pct = round((score / total) * 100) if total else 0
        weak = sorted(set(data.get("weak_subtopics", [])))
        await state.clear()

        b = InlineKeyboardBuilder()
        if mode == "control" and pct < 80:
            b.row(InlineKeyboardButton(text="📄 Повторить конспект", callback_data=f"sum:full:{tn_id}"))
            b.row(InlineKeyboardButton(text="🔁 Разобрать ошибки", callback_data="menu:mistakes"))
        b.row(InlineKeyboardButton(text="⬅️ К странице задания", callback_data=f"tn:{tn_id}"))
        b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))

        title = "🏁 Контрольный тест завершен!" if mode == "control" else "✅ Сессия завершена!"
        extra = ""
        if mode == "control":
            if pct >= 80:
                extra = "\n\n🟢 <b>Отличный результат!</b> Тема усвоена, можно переходить к следующему номеру."
            else:
                extra = "\n\n🟡 <b>Результат ниже 80%.</b> Рекомендуем повторить конспект и прорешать ошибки."
                if weak:
                    extra += f"\nСлабые подтемы: <i>{html.escape(', '.join(weak))}</i>"

        msg_text = (
            f"<b>{title}</b>\n\n"
            f"Верных ответов: <b>{score} из {total}</b> ({pct}%){extra}"
        )
        if isinstance(target, CallbackQuery):
            await safe_edit(target, msg_text, b.as_markup())
        else:
            await target.answer(msg_text, reply_markup=b.as_markup())
        return

    with get_conn() as conn:
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_ids[idx],)).fetchone()

    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="⏹ Завершить", callback_data=f"tn:{tn_id}"))
    header = f"<b>Задание {idx + 1}/{len(task_ids)}</b>"
    if task["fipi_id"]:
        header += f" • ФИПИ: <code>{html.escape(task['fipi_id'])}</code>"
    if task["subtopic"]:
        header += f"\n<i>Тема: {html.escape(task['subtopic'])}</i>"
    body = f"{header}\n\n{html.escape(task['question'])}\n\n<i>Отправьте ответ сообщением:</i>"
    if isinstance(target, CallbackQuery):
        await safe_edit(target, body, b.as_markup())
    else:
        await target.answer(body, reply_markup=b.as_markup())


@dp.message(PracticeState.answering)
async def msg_practice_answer(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    task_id = data["task_ids"][data["idx"]]
    mode = data["mode"]
    weak = list(data.get("weak_subtopics", []))

    with get_conn() as conn:
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        is_ok = 1 if normalize_answer(message.text or "") == normalize_answer(task["correct_answer"]) else 0
        conn.execute(
            "INSERT INTO attempts (tg_id, task_id, is_correct, mode, created_at) VALUES (?, ?, ?, ?, ?)",
            (message.from_user.id, task_id, is_ok, mode, datetime.now().isoformat()),
        )
        if not is_ok:
            record_mistake(conn, message.from_user.id, task_id)
            if task["subtopic"]:
                weak.append(task["subtopic"])

    await state.update_data(
        idx=data["idx"] + 1,
        correct=data["correct"] + is_ok,
        weak_subtopics=weak,
    )

    if mode in {"exam", "control"}:
        await send_current_practice_task(message, state)
        return

    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="➡️ Следующее задание", callback_data="prac:next"))
    verdict = (
        "✅ <b>Верно!</b>"
        if is_ok
        else f"❌ <b>Ошибка.</b> Правильный ответ: <code>{html.escape(task['correct_answer'])}</code>"
    )
    expl = f"\n\n<b>Разбор:</b>\n{html.escape(task['explanation'])}" if task["explanation"] else ""
    await message.answer(f"{verdict}{expl}", reply_markup=b.as_markup())


@dp.callback_query(F.data == "prac:next", PracticeState.answering)
async def cb_practice_next(cb: CallbackQuery, state: FSMContext) -> None:
    await send_current_practice_task(cb, state)


# ================= ПРОБНЫЙ ВАРИАНТ ЕГЭ =================
@dp.callback_query(F.data == "menu:mock")
async def cb_mock_menu(cb: CallbackQuery) -> None:
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    with get_conn() as conn:
        subj = conn.execute("SELECT * FROM subjects WHERE id = ?", (user["active_subject_id"],)).fetchone()
        available_nums = conn.execute(
            """SELECT COUNT(DISTINCT tn.id) AS c FROM task_numbers tn
            JOIN tasks t ON t.task_number_id = tn.id
            WHERE tn.subject_id = ?""",
            (subj["id"],),
        ).fetchone()["c"]

    b = InlineKeyboardBuilder()
    if available_nums > 0:
        b.row(InlineKeyboardButton(text="🚀 Начать пробный вариант", callback_data="mock:start"))
    b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
    await safe_edit(
        cb,
        f"<b>📝 Пробный вариант ЕГЭ — {subj['emoji']} {subj['title']}</b>\n\n"
        f"Время экзамена по спецификации: <b>{subj['duration_minutes']} мин</b>\n"
        f"Номеров с загруженными заданиями: <b>{available_nums} из {subj['total_numbers']}</b>\n\n"
        "Ответы сохраняются автоматически, проверка и подсчет первичных баллов — в конце варианта.",
        b.as_markup(),
    )


@dp.callback_query(F.data == "mock:start")
async def cb_mock_start(cb: CallbackQuery, state: FSMContext) -> None:
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    with get_conn() as conn:
        nums = conn.execute(
            "SELECT id, number, max_score FROM task_numbers WHERE subject_id = ? ORDER BY number",
            (user["active_subject_id"],),
        ).fetchall()
        variant: list[dict] = []
        for tn in nums:
            t_rows = conn.execute(
                "SELECT id FROM tasks WHERE task_number_id = ?", (tn["id"],)
            ).fetchall()
            if t_rows:
                chosen = random.choice(t_rows)
                variant.append(
                    {
                        "task_id": chosen["id"],
                        "number": tn["number"],
                        "max_score": tn["max_score"],
                    }
                )
    if not variant:
        await cb.answer("В банке еще нет заданий для этого предмета", show_alert=True)
        return

    await state.set_state(MockExamState.answering)
    await state.set_data(
        {
            "variant": variant,
            "idx": 0,
            "primary_score": 0,
            "max_primary": sum(v["max_score"] for v in variant),
            "correct_count": 0,
            "started_ts": time.time(),
            "report": [],
        }
    )
    await send_mock_question(cb, state)


async def send_mock_question(target: Message | CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    variant = data["variant"]
    idx = data["idx"]

    if idx >= len(variant):
        elapsed_min = max(1, round((time.time() - data["started_ts"]) / 60))
        report_lines = "\n".join(data["report"][:20])
        await state.clear()
        b = InlineKeyboardBuilder()
        b.row(InlineKeyboardButton(text="🔁 Разобрать ошибки", callback_data="menu:mistakes"))
        b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
        text = (
            f"<b>🏁 Пробный вариант ЕГЭ завершен!</b>\n\n"
            f"⏱ Затрачено времени: <b>{elapsed_min} мин</b>\n"
            f"🎯 Первичные баллы: <b>{data['primary_score']} из {data['max_primary']}</b>\n"
            f"✅ Верно решено заданий: <b>{data['correct_count']} из {len(variant)}</b>\n\n"
            f"<b>Разбор по номерам:</b>\n{report_lines}"
        )
        if isinstance(target, CallbackQuery):
            await safe_edit(target, text, b.as_markup())
        else:
            await target.answer(text, reply_markup=b.as_markup())
        return

    item = variant[idx]
    with get_conn() as conn:
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (item["task_id"],)).fetchone()
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="⏹ Прервать пробник", callback_data="menu:home"))
    body = (
        f"<b>📝 Пробный ЕГЭ • Задание №{item['number']}</b> ({idx + 1}/{len(variant)})\n\n"
        f"{html.escape(task['question'])}\n\n"
        "<i>Введите ответ:</i>"
    )
    if isinstance(target, CallbackQuery):
        await safe_edit(target, body, b.as_markup())
    else:
        await target.answer(body, reply_markup=b.as_markup())


@dp.message(MockExamState.answering)
async def msg_mock_answer(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    item = data["variant"][data["idx"]]
    with get_conn() as conn:
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (item["task_id"],)).fetchone()
        is_ok = 1 if normalize_answer(message.text or "") == normalize_answer(task["correct_answer"]) else 0
        conn.execute(
            "INSERT INTO attempts (tg_id, task_id, is_correct, mode, created_at) VALUES (?, ?, ?, 'mock', ?)",
            (message.from_user.id, item["task_id"], is_ok, datetime.now().isoformat()),
        )
        if not is_ok:
            record_mistake(conn, message.from_user.id, item["task_id"])

    report = list(data["report"])
    mark = "✅" if is_ok else f"❌ (верно: {html.escape(task['correct_answer'])})"
    report.append(f"№{item['number']}: {mark}")
    await state.update_data(
        idx=data["idx"] + 1,
        primary_score=data["primary_score"] + (item["max_score"] if is_ok else 0),
        correct_count=data["correct_count"] + is_ok,
        report=report,
    )
    await send_mock_question(message, state)


# ================= РАБОТА НАД ОШИБКАМИ (ИНТЕРВАЛЬНОЕ ПОВТОРЕНИЕ) =================
async def show_mistakes_screen(target: Message | CallbackQuery, tg_id: int) -> None:
    now_iso = datetime.now().isoformat()
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT m.task_id, m.error_count, m.interval_days, m.next_review_at,
                      t.question, tn.number
            FROM mistakes m
            JOIN tasks t ON t.id = m.task_id
            JOIN task_numbers tn ON tn.id = t.task_number_id
            WHERE m.tg_id = ?
            ORDER BY m.next_review_at ASC LIMIT 8""",
            (tg_id,),
        ).fetchall()

    b = InlineKeyboardBuilder()
    if not rows:
        text = "<b>🔁 Повторение ошибок</b>\n\nСписок ошибок пуст — отличная работа!"
    else:
        due = sum(1 for r in rows if not r["next_review_at"] or r["next_review_at"] <= now_iso)
        text = (
            f"<b>🔁 Мои ошибки (к повторению сейчас: {due})</b>\n\n"
            "Работает интервальное повторение (1 → 3 → 7 → 14 дней). Выберите задание:"
        )
        for r in rows:
            ready = "🔴" if (not r["next_review_at"] or r["next_review_at"] <= now_iso) else "🕒"
            b.row(
                InlineKeyboardButton(
                    text=f"{ready} №{r['number']} ({r['error_count']} ош.): {r['question'][:24]}...",
                    callback_data=f"mist:retry:{r['task_id']}",
                )
            )
    b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
    if isinstance(target, CallbackQuery):
        await safe_edit(target, text, b.as_markup())
    else:
        await target.answer(text, reply_markup=b.as_markup())


@dp.message(F.text == "🔁 Ошибки", StateFilter("*"))
async def msg_mistakes(message: Message, state: FSMContext) -> None:
    await state.clear()
    await show_mistakes_screen(message, message.from_user.id)


@dp.callback_query(F.data == "menu:mistakes")
async def cb_mistakes(cb: CallbackQuery) -> None:
    await show_mistakes_screen(cb, cb.from_user.id)


@dp.callback_query(F.data.startswith("mist:retry:"))
async def cb_mistake_retry(cb: CallbackQuery, state: FSMContext) -> None:
    task_id = int(cb.data.split(":")[2])
    with get_conn() as conn:
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
    await state.set_state(MistakeState.retrying)
    await state.set_data({"task_id": task_id, "tn_id": task["task_number_id"]})
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="📄 Открыть конспект темы", callback_data=f"sum:full:{task['task_number_id']}"))
    b.row(InlineKeyboardButton(text="⬅️ Назад к ошибкам", callback_data="menu:mistakes"))
    await safe_edit(
        cb,
        f"<b>🔁 Повторное решение</b>\n\n{html.escape(task['question'])}\n\n<i>Отправьте ответ:</i>",
        b.as_markup(),
    )


@dp.message(MistakeState.retrying)
async def msg_mistake_check(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    task_id = data["task_id"]
    with get_conn() as conn:
        task = conn.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        mist = conn.execute(
            "SELECT interval_days FROM mistakes WHERE tg_id = ? AND task_id = ?",
            (message.from_user.id, task_id),
        ).fetchone()
        is_ok = normalize_answer(message.text or "") == normalize_answer(task["correct_answer"])
        if is_ok:
            cur_int = mist["interval_days"] if mist else 1
            next_map = {1: 3, 3: 7, 7: 14}
            if cur_int in next_map:
                new_int = next_map[cur_int]
                next_dt = (datetime.now() + timedelta(days=new_int)).isoformat()
                conn.execute(
                    "UPDATE mistakes SET interval_days = ?, next_review_at = ? WHERE tg_id = ? AND task_id = ?",
                    (new_int, next_dt, message.from_user.id, task_id),
                )
                verdict = f"✅ <b>Верно!</b> Следующее закрепление через <b>{new_int} дн.</b>"
            else:
                conn.execute(
                    "DELETE FROM mistakes WHERE tg_id = ? AND task_id = ?",
                    (message.from_user.id, task_id),
                )
                verdict = "🏆 <b>Отлично!</b> Задание полностью закреплено и убрано из ошибок."
        else:
            record_mistake(conn, message.from_user.id, task_id)
            verdict = (
                f"❌ Пока неверно. Правильный ответ: <code>{html.escape(task['correct_answer'])}</code>\n\n"
                f"<b>Разбор:</b>\n{html.escape(task['explanation'] or 'Повторите конспект по теме.')}"
            )
    await state.clear()
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="🔁 К списку ошибок", callback_data="menu:mistakes"))
    await message.answer(verdict, reply_markup=b.as_markup())


# ================= СТАТИСТИКА, ПЛАН, ИЗБРАННОЕ, НАСТРОЙКИ =================
@dp.callback_query(F.data == "menu:stats")
async def cb_stats(cb: CallbackQuery) -> None:
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    with get_conn() as conn:
        subj = conn.execute("SELECT * FROM subjects WHERE id = ?", (user["active_subject_id"],)).fetchone()
        total_att = conn.execute("SELECT COUNT(*) AS c FROM attempts WHERE tg_id = ?", (cb.from_user.id,)).fetchone()["c"]
        ok_att = conn.execute("SELECT COUNT(*) AS c FROM attempts WHERE tg_id = ? AND is_correct = 1", (cb.from_user.id,)).fetchone()["c"]
        web_done = conn.execute("SELECT COUNT(*) AS c FROM webinar_progress WHERE tg_id = ? AND is_completed = 1", (cb.from_user.id,)).fetchone()["c"]
        nums = conn.execute(
            "SELECT id, number FROM task_numbers WHERE subject_id = ? ORDER BY number LIMIT 12",
            (subj["id"],),
        ).fetchall()

    acc = round((ok_att / total_att) * 100) if total_att else 0
    lines = [
        f"<b>📊 Моя статистика — {subj['emoji']} {subj['title']}</b>\n",
        f"Решено попыток: <b>{total_att}</b> • Точность: <b>{acc}%</b>",
        f"Просмотрено вебинаров: <b>{web_done}</b>\n",
        "<b>Прогресс по номерам:</b>",
    ]
    for n in nums:
        pct, s, t, _ = task_number_progress(cb.from_user.id, n["id"])
        lines.append(f"№{n['number']:02d}: <code>{progress_bar(pct, 8)}</code> ({s}/{t})")

    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="📋 Все номера предмета", callback_data=f"cat:{subj['id']}:1"))
    b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
    await safe_edit(cb, "\n".join(lines), b.as_markup())


def build_plan_payload(user: sqlite3.Row) -> tuple[str, InlineKeyboardMarkup]:
    b = InlineKeyboardBuilder()
    b.row(
        InlineKeyboardButton(text="⏱ 30 мин", callback_data="plan:min:30"),
        InlineKeyboardButton(text="⏱ 60 мин", callback_data="plan:min:60"),
        InlineKeyboardButton(text="🔥 120 мин", callback_data="plan:min:120"),
    )
    b.row(InlineKeyboardButton(text="🏛 Перейти к практике", callback_data="menu:fipi"))
    b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
    text = (
        f"<b>📅 Индивидуальный план на 6 месяцев</b>\n"
        f"Режим: <b>{user['daily_minutes']} мин/день</b> • Цель: <b>{user['target_score']}+</b>\n\n"
        "• <b>Месяц 1:</b> изучение основ и ликвидация пробелов\n"
        "• <b>Месяц 2:</b> базовые темы и типы заданий 1-й части\n"
        "• <b>Месяц 3:</b> углубленная практика по всем номерам\n"
        "• <b>Месяц 4:</b> сложные темы и 2-я часть\n"
        "• <b>Месяц 5:</b> пробные варианты ЕГЭ и работа над ошибками\n"
        "• <b>Месяц 6:</b> интенсивное повторение и итоговые пробники\n\n"
        "<i>Изменить ежедневную нагрузку:</i>"
    )
    return text, b.as_markup()


@dp.message(F.text == "📅 План", StateFilter("*"))
async def msg_plan(message: Message, state: FSMContext) -> None:
    await state.clear()
    user = ensure_user(message.from_user.id, message.from_user.full_name)
    text, kb = build_plan_payload(user)
    await message.answer(text, reply_markup=kb)


@dp.callback_query(F.data == "menu:plan")
async def cb_plan(cb: CallbackQuery) -> None:
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    text, kb = build_plan_payload(user)
    await safe_edit(cb, text, kb)


@dp.callback_query(F.data.startswith("plan:min:"))
async def cb_plan_set_min(cb: CallbackQuery) -> None:
    mins = int(cb.data.split(":")[2])
    with get_conn() as conn:
        conn.execute("UPDATE users SET daily_minutes = ? WHERE tg_id = ?", (mins, cb.from_user.id))
    await cb_plan(cb)


@dp.callback_query(F.data.startswith("fav:toggle:"))
async def cb_fav_toggle(cb: CallbackQuery) -> None:
    tn_id = int(cb.data.split(":")[2])
    with get_conn() as conn:
        exists = conn.execute(
            "SELECT 1 FROM favorites WHERE tg_id = ? AND task_number_id = ?",
            (cb.from_user.id, tn_id),
        ).fetchone()
        if exists:
            conn.execute(
                "DELETE FROM favorites WHERE tg_id = ? AND task_number_id = ?",
                (cb.from_user.id, tn_id),
            )
        else:
            conn.execute(
                "INSERT INTO favorites (tg_id, task_number_id) VALUES (?, ?)",
                (cb.from_user.id, tn_id),
            )
    await render_task_number_card(cb, tn_id)


@dp.callback_query(F.data == "menu:favorites")
async def cb_favorites(cb: CallbackQuery) -> None:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT tn.id, tn.number, tn.title, s.emoji
            FROM favorites f
            JOIN task_numbers tn ON tn.id = f.task_number_id
            JOIN subjects s ON s.id = tn.subject_id
            WHERE f.tg_id = ?""",
            (cb.from_user.id,),
        ).fetchall()
    b = InlineKeyboardBuilder()
    for r in rows:
        b.row(
            InlineKeyboardButton(
                text=f"{r['emoji']} №{r['number']} — {r['title'][:28]}",
                callback_data=f"tn:{r['id']}",
            )
        )
    b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
    text = (
        "<b>⭐ Избранное</b>\n\nСохраненные номера ЕГЭ:"
        if rows
        else "<b>⭐ Избранное</b>\n\nПока пусто. Добавляйте важные номера со страницы задания."
    )
    await safe_edit(cb, text, b.as_markup())


@dp.callback_query(F.data.in_({"menu:hw", "menu:settings"}))
async def cb_misc_menus(cb: CallbackQuery) -> None:
    b = InlineKeyboardBuilder()
    if cb.data == "menu:settings":
        b.row(InlineKeyboardButton(text="🔄 Пройти настройку заново", callback_data="onb:restart"))
        b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
        text = (
            f"<b>⚙️ Настройки</b>\n\n"
            f"Ваш Telegram ID: <code>{cb.from_user.id}</code>\n"
            "Вы можете изменить список предметов, целевой балл или время занятий."
        )
    else:
        b.row(InlineKeyboardButton(text="📋 Выбрать номер для ДЗ", callback_data="menu:fipi"))
        b.row(InlineKeyboardButton(text="🏠 Главное меню", callback_data="menu:home"))
        text = (
            "<b>✍️ Домашние задания</b>\n\n"
            "Домашние задания привязаны к каждому номеру ЕГЭ. Откройте нужный номер в каталоге:"
        )
    await safe_edit(cb, text, b.as_markup())


@dp.callback_query(F.data == "onb:restart")
async def cb_onb_restart(cb: CallbackQuery) -> None:
    await send_onboarding_step1(cb, cb.from_user.id)


# ================= АДМИН-ПАНЕЛЬ В TELEGRAM =================
def is_admin(tg_id: int) -> bool:
    return bool(ADMIN_ID and tg_id == ADMIN_ID)


@dp.callback_query(F.data == "adm:home")
async def cb_admin_home(cb: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if not is_admin(cb.from_user.id):
        await cb.answer("Доступ только для администратора", show_alert=True)
        return
    user = ensure_user(cb.from_user.id, cb.from_user.full_name)
    with get_conn() as conn:
        subj = conn.execute("SELECT emoji, title FROM subjects WHERE id = ?", (user["active_subject_id"],)).fetchone()
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="➕ Добавить задание ФИПИ", callback_data="adm:add_task"))
    b.row(InlineKeyboardButton(text="🎥 Добавить вебинар", callback_data="adm:add_web"))
    b.row(InlineKeyboardButton(text="📄 Добавить конспект + PDF", callback_data="adm:add_sum"))
    b.row(
        InlineKeyboardButton(text="📈 Статистика бота", callback_data="adm:stats"),
        InlineKeyboardButton(text="📢 Рассылка", callback_data="adm:broadcast"),
    )
    b.row(InlineKeyboardButton(text="🏠 В главное меню", callback_data="menu:home"))
    await safe_edit(
        cb,
        f"<b>🛠 Панель администратора</b>\n\n"
        f"Активный предмет для загрузки: <b>{subj['emoji']} {subj['title']}</b>\n"
        "<i>Чтобы загрузить материалы в другой предмет, сначала переключите его в «Мои предметы».</i>",
        b.as_markup(),
    )


@dp.callback_query(F.data == "adm:stats")
async def adm_stats(cb: CallbackQuery) -> None:
    if not is_admin(cb.from_user.id):
        return
    with get_conn() as conn:
        u_cnt = conn.execute("SELECT COUNT(*) AS c FROM users").fetchone()["c"]
        t_cnt = conn.execute("SELECT COUNT(*) AS c FROM tasks").fetchone()["c"]
        w_cnt = conn.execute("SELECT COUNT(*) AS c FROM webinars").fetchone()["c"]
        s_cnt = conn.execute("SELECT COUNT(*) AS c FROM summaries").fetchone()["c"]
        a_cnt = conn.execute("SELECT COUNT(*) AS c FROM attempts").fetchone()["c"]
    b = InlineKeyboardBuilder()
    b.row(InlineKeyboardButton(text="⬅️ В админ-панель", callback_data="adm:home"))
    await safe_edit(
        cb,
        f"<b>📈 Статистика платформы</b>\n\n"
        f"👤 Учеников: <b>{u_cnt}</b>\n"
        f"🏛 Заданий ФИПИ в базе: <b>{t_cnt}</b>\n"
        f"🎥 Вебинаров: <b>{w_cnt}</b>\n"
        f"📄 Конспектов: <b>{s_cnt}</b>\n"
        f"✍️ Решено попыток: <b>{a_cnt}</b>",
        b.as_markup(),
    )


@dp.callback_query(F.data == "adm:add_task")
async def adm_start_task(cb: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(cb.from_user.id):
        return
    await state.set_state(AdminState.task_choose_num)
    await cb.message.answer("Введите <b>номер задания ЕГЭ</b> (например, <code>1</code>):")
    await cb.answer()


@dp.message(AdminState.task_choose_num)
async def adm_task_num(message: Message, state: FSMContext) -> None:
    if not (message.text or "").isdigit():
        await message.answer("Введите просто число (например, 1):")
        return
    user = ensure_user(message.from_user.id, message.from_user.full_name)
    with get_conn() as conn:
        tn = conn.execute(
            "SELECT id FROM task_numbers WHERE subject_id = ? AND number = ?",
            (user["active_subject_id"], int(message.text)),
        ).fetchone()
    if not tn:
        await message.answer("Такого номера нет в активном предмете. Попробуйте снова:")
        return
    await state.update_data(tn_id=tn["id"])
    await state.set_state(AdminState.task_fipi_id)
    await message.answer("Введите <b>код задания из открытого банка ФИПИ</b> (или <code>-</code>):")


@dp.message(AdminState.task_fipi_id)
async def adm_task_fipi(message: Message, state: FSMContext) -> None:
    fipi = "" if (message.text or "").strip() == "-" else (message.text or "").strip()
    await state.update_data(fipi_id=fipi)
    await state.set_state(AdminState.task_subtopic)
    await message.answer("Введите <b>подтему</b> (например, <code>Проскок электрона</code>, или <code>-</code>):")


@dp.message(AdminState.task_subtopic)
async def adm_task_subtopic(message: Message, state: FSMContext) -> None:
    sub = "" if (message.text or "").strip() == "-" else (message.text or "").strip()
    await state.update_data(subtopic=sub)
    await state.set_state(AdminState.task_question)
    await message.answer("Отправьте <b>текст условия задания</b>:")


@dp.message(AdminState.task_question)
async def adm_task_q(message: Message, state: FSMContext) -> None:
    await state.update_data(question=message.text or "")
    await state.set_state(AdminState.task_answer)
    await message.answer("Введите <b>правильный ответ</b> (например, <code>24</code>):")


@dp.message(AdminState.task_answer)
async def adm_task_ans(message: Message, state: FSMContext) -> None:
    await state.update_data(answer=message.text or "")
    await state.set_state(AdminState.task_explanation)
    await message.answer("Введите <b>подробное объяснение решения</b>:")


@dp.message(AdminState.task_explanation)
async def adm_task_save(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO tasks (task_number_id, fipi_id, subtopic, question, correct_answer, explanation)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (
                data["tn_id"],
                data["fipi_id"],
                data["subtopic"],
                data["question"],
                data["answer"],
                message.text or "",
            ),
        )
    await state.clear()
    await message.answer("✅ Задание добавлено в банк! Нажмите «🏠 Главное меню».")


@dp.callback_query(F.data == "adm:add_web")
async def adm_start_web(cb: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(cb.from_user.id):
        return
    await state.set_state(AdminState.web_choose_num)
    await cb.message.answer("Введите <b>номер задания ЕГЭ</b> для вебинара:")
    await cb.answer()


@dp.message(AdminState.web_choose_num)
async def adm_web_num(message: Message, state: FSMContext) -> None:
    if not (message.text or "").isdigit():
        await message.answer("Введите число:")
        return
    user = ensure_user(message.from_user.id, message.from_user.full_name)
    with get_conn() as conn:
        tn = conn.execute(
            "SELECT id FROM task_numbers WHERE subject_id = ? AND number = ?",
            (user["active_subject_id"], int(message.text)),
        ).fetchone()
    if not tn:
        await message.answer("Номер не найден.")
        return
    await state.update_data(tn_id=tn["id"])
    await state.set_state(AdminState.web_title)
    await message.answer("Введите <b>название вебинара</b>:")


@dp.message(AdminState.web_title)
async def adm_web_title(message: Message, state: FSMContext) -> None:
    await state.update_data(title=message.text or "")
    await state.set_state(AdminState.web_duration)
    await message.answer("Введите <b>длительность в минутах</b> (например, <code>45</code>):")


@dp.message(AdminState.web_duration)
async def adm_web_dur(message: Message, state: FSMContext) -> None:
    dur = int(message.text) if (message.text or "").isdigit() else 0
    await state.update_data(duration_min=dur)
    await state.set_state(AdminState.web_url)
    await message.answer("Отправьте <b>ссылку на видео</b> (YouTube / Rutube / VK Видео):")


@dp.message(AdminState.web_url)
async def adm_web_save(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO webinars (task_number_id, title, video_url, duration_min)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(task_number_id) DO UPDATE SET
                title = excluded.title,
                video_url = excluded.video_url,
                duration_min = excluded.duration_min""",
            (data["tn_id"], data["title"], (message.text or "").strip(), data["duration_min"]),
        )
    await state.clear()
    await message.answer("✅ Вебинар опубликован!")


@dp.callback_query(F.data == "adm:add_sum")
async def adm_start_sum(cb: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(cb.from_user.id):
        return
    await state.set_state(AdminState.sum_choose_num)
    await cb.message.answer("Введите <b>номер задания ЕГЭ</b> для конспекта:")
    await cb.answer()


@dp.message(AdminState.sum_choose_num)
async def adm_sum_num(message: Message, state: FSMContext) -> None:
    if not (message.text or "").isdigit():
        await message.answer("Введите число:")
        return
    user = ensure_user(message.from_user.id, message.from_user.full_name)
    with get_conn() as conn:
        tn = conn.execute(
            "SELECT id, title FROM task_numbers WHERE subject_id = ? AND number = ?",
            (user["active_subject_id"], int(message.text)),
        ).fetchone()
    if not tn:
        await message.answer("Номер не найден.")
        return
    await state.update_data(tn_id=tn["id"], title=tn["title"])
    await state.set_state(AdminState.sum_text)
    await message.answer("Отправьте <b>полный текст конспекта</b>:")


@dp.message(AdminState.sum_text)
async def adm_sum_text(message: Message, state: FSMContext) -> None:
    await state.update_data(content=message.text or "")
    await state.set_state(AdminState.sum_short)
    await message.answer("Отправьте <b>краткую шпаргалку</b> для быстрого повторения (или <code>-</code>):")


@dp.message(AdminState.sum_short)
async def adm_sum_short(message: Message, state: FSMContext) -> None:
    short = "" if (message.text or "").strip() == "-" else (message.text or "")
    await state.update_data(short_content=short)
    await state.set_state(AdminState.sum_pdf)
    await message.answer("Прикрепите <b>PDF-файл конспекта</b> (или напишите <code>пропустить</code>):")


@dp.message(AdminState.sum_pdf)
async def adm_sum_save(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    pdf_id = message.document.file_id if message.document else None
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO summaries (task_number_id, title, content, short_content, pdf_file_id)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(task_number_id) DO UPDATE SET
                content = excluded.content,
                short_content = excluded.short_content,
                pdf_file_id = excluded.pdf_file_id""",
            (data["tn_id"], data["title"], data["content"], data["short_content"], pdf_id),
        )
    await state.clear()
    await message.answer("✅ Конспект сохранен!")


@dp.callback_query(F.data == "adm:broadcast")
async def adm_start_broadcast(cb: CallbackQuery, state: FSMContext) -> None:
    if not is_admin(cb.from_user.id):
        return
    await state.set_state(AdminState.broadcast_text)
    await cb.message.answer("Введите <b>текст объявления</b> для всех учеников (или нажмите «🏠 Главное меню» для отмены):")
    await cb.answer()


@dp.message(AdminState.broadcast_text)
async def adm_send_broadcast(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.clear()
    with get_conn() as conn:
        user_ids = [r["tg_id"] for r in conn.execute("SELECT tg_id FROM users").fetchall()]
    sent = 0
    for uid in user_ids:
        try:
            await bot.send_message(uid, f"📢 <b>Объявление:</b>\n\n{html.escape(message.text or '')}")
            sent += 1
        except Exception:
            pass
    await message.answer(f"✅ Рассылка завершена. Доставлено: <b>{sent} из {len(user_ids)}</b>.")


@dp.callback_query(F.data == "noop")
async def cb_noop(cb: CallbackQuery) -> None:
    await cb.answer()


async def main() -> None:
    logging.basicConfig(level=logging.INFO)
    if not BOT_TOKEN:
        raise RuntimeError(
            "Переменная окружения BOT_TOKEN не задана! "
            "Добавьте BOT_TOKEN в настройках хостинга и перезапустите бота."
        )
    init_db()
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
