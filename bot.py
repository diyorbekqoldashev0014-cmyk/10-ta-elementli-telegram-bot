import json
import os
import telebot
from telebot.types import InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

TOKEN = os.getenv("BOT_TOKEN")
ADMIN_CHAT_ID = os.getenv("ADMIN_CHAT_ID")
if not TOKEN:
    raise SystemExit("BOT_TOKEN topilmadi! .env yoki Render Environment sozlamasini tekshiring.")

bot = telebot.TeleBot(TOKEN)

DB_FILE = "data.json"


def load():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"quizzes": {}, "polls": {}, "forms": [], "results": {}, "next_id": 1}


def save():
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(db, f, ensure_ascii=False, indent=2)


def new_id():
    i = db["next_id"]
    db["next_id"] += 1
    return str(i)


db = load()
sessions = {}

B1 = "📝 Quiz tuzish"
B2 = "✔️ Quiz yechish"
B3 = "🗳️ Ovoz berish yaratish"
B4 = "🙋🏼‍♂️ Ovoz berish"
B5 = "🗒️ Anketa to'ldirish"
B6 = "🏆 Reyting"
B7 = "📊 Mening natijalarim"
B8 = "📚 Mening quizlarim"
B9 = "🧑🏻‍✈️ Profil"
B10 = "❗ Yordam"


def main_menu():
    kb = ReplyKeyboardMarkup(resize_keyboard=True, row_width=2)
    kb.add(B1, B2, B3, B4, B5, B6, B7, B8, B9, B10)
    return kb


@bot.message_handler(commands=["start"])
def start(m):
    bot.send_message(
        m.chat.id,
        f"Salom, {m.from_user.first_name}! 🐴\nQuyidagi bo'limlardan birini tanlang:",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text in [B1, B2, B3, B4, B5, B6, B7, B8, B9, B10])
def menu_router(m):
    t = m.text
    if t == B1:
        section1_quiz_create(m)
    elif t == B2:
        section2_quiz_list(m)
    elif t == B3:
        section3_poll_create(m)
    elif t == B4:
        section4_poll_list(m)
    elif t == B5:
        section5_from(m)
    elif t == B6:
        section6_rating(m)
    elif t == B7:
        section7_my_results(m)
    elif t == B8:
        section8_my_quizzes(m)
    elif t == B9:
        section9_profile(m)
    elif t == B10:
        section10_help(m)


# 1-BO'LIM: QUIZ TUZISH
def section1_quiz_create(m):
    msg = bot.send_message(m.chat.id, "Quiz nomini yozing:")
    bot.register_next_step_handler(msg, q_title)


def q_title(m):
    draft = {"title": (m.text or "").strip() or "Nomsiz quiz", "owner": str(m.from_user.id), "questions": []}
    ask_question(m.chat.id, draft)


def ask_question(chat_id, draft):
    msg = bot.send_message(chat_id, f"{len(draft['questions']) + 1}-savol matnini yozing.\nTugatish uchun: /tugat")
    bot.register_next_step_handler(msg, q_text, draft)


def q_text(m, draft):
    if m.text == "/tugat":
        if not draft["questions"]:
            bot.send_message(m.chat.id, "Hech bo'lmasa 1 ta savol kerak. Qaytadan boshlang.")
            return
        qid = new_id()
        db["quizzes"][qid] = draft
        save()
        bot.send_message(m.chat.id, f"✔️ Quiz saqlandi! Raqami: {qid}")
        return
    question = {"text": m.text or ""}
    msg = bot.send_message(m.chat.id, "Variantlarni yozing, HAR BIRINI YANGI QATORDAN (2 tadan 6 tagacha):")
    bot.register_next_step_handler(msg, q_options, draft, question)


def q_options(m, draft, question):
    options = [x.strip() for x in (m.text or "").split("\n") if x.strip()]
    if not 2 <= len(options) <= 6:
        msg = bot.send_message(m.chat.id, "❌ 2 dan 6 gacha variant kerak. Qayta yozing:")
        bot.register_next_step_handler(msg, q_options, draft, question)
        return
    question["options"] = options
    msg = bot.send_message(m.chat.id, "To'g'ri javob raqamini yozing (masalan: 2):")
    bot.register_next_step_handler(msg, q_correct, draft, question)


def q_correct(m, draft, question):
    text = (m.text or "").strip()
    if not text.isdigit() or not 1 <= int(text) <= len(question["options"]):
        msg = bot.send_message(m.chat.id, "❌ Noto'g'ri raqam. Qayta yozing:")
        bot.register_next_step_handler(msg, q_correct, draft, question)
        return
    question["correct"] = int(text) - 1
    draft["questions"].append(question)
    ask_question(m.chat.id, draft)


# 2-BO'LIM: QUIZ YECHISH
def section2_quiz_list(m):
    if not db["quizzes"]:
        bot.send_message(m.chat.id, "Hozircha quiz yo'q. Avval 📝 Quiz tuzing.")
        return
    kb = InlineKeyboardMarkup(row_width=1)
    for qid, quiz in db["quizzes"].items():
        kb.add(InlineKeyboardButton(f"{quiz['title']} ({len(quiz['questions'])} ta savol)", callback_data=f"solve:{qid}"))
    bot.send_message(m.chat.id, "Quizni tanlang:", reply_markup=kb)


def show_question(chat_id, uid, msg_id=None):
    s = sessions[uid]
    quiz = db["quizzes"][s["qid"]]
    q = quiz["questions"][s["i"]]
    kb = InlineKeyboardMarkup(row_width=1)
    for i, option in enumerate(q["options"]):
        kb.add(InlineKeyboardButton(option, callback_data=f"ans:{i}"))
    text = f"❓ {s['i'] + 1}/{len(quiz['questions'])}\n\n{q['text']}"
    if msg_id:
        bot.edit_message_text(text, chat_id, msg_id, reply_markup=kb)
    else:
        bot.send_message(chat_id, text, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data.startswith("solve:"))
def solve_start(c):
    qid = c.data.split(":", 1)[1]
    if qid not in db["quizzes"]:
        bot.answer_callback_query(c.id, "Quiz topilmadi")
        return
    uid = str(c.from_user.id)
    sessions[uid] = {"qid": qid, "i": 0, "score": 0}
    bot.answer_callback_query(c.id)
    show_question(c.message.chat.id, uid)


@bot.callback_query_handler(func=lambda c: c.data.startswith("ans:"))
def solve_answer(c):
    uid = str(c.from_user.id)
    s = sessions.get(uid)
    if not s or s["qid"] not in db["quizzes"]:
        bot.answer_callback_query(c.id, "Sessiya topilmadi, qaytadan boshlang")
        return
    quiz = db["quizzes"][s["qid"]]
    q = quiz["questions"][s["i"]]
    chosen = int(c.data.split(":", 1)[1])
    if chosen == q["correct"]:
        s["score"] += 1
        bot.answer_callback_query(c.id, "✔️ To'g'ri!")
    else:
        bot.answer_callback_query(c.id, f"❌ Noto'g'ri. To'g'ri: {q['options'][q['correct']]}", show_alert=True)
    s["i"] += 1
    if s["i"] >= len(quiz["questions"]):
        total = len(quiz["questions"])
        db["results"].setdefault(uid, []).append({
            "title": quiz["title"],
            "score": s["score"],
            "total": total,
            "name": c.from_user.first_name or "Foydalanuvchi",
        })
        save()
        bot.edit_message_text(
            f"🏁 Quiz tugadi!\n{quiz['title']}\nNatija: {s['score']}/{total}",
            c.message.chat.id,
            c.message.message_id,
        )
        del sessions[uid]
    else:
        show_question(c.message.chat.id, uid, c.message.message_id)


# 3-BO'LIM: OVOZ BERISH YARATISH
def section3_poll_create(m):
    msg = bot.send_message(m.chat.id, "Ovoz berish mavzusini yozing:")
    bot.register_next_step_handler(msg, poll_title)


def poll_title(m):
    msg = bot.send_message(m.chat.id, "Variantlarni yozing, HAR BIRINI YANGI QATORDAN (2 tadan 8 tagacha):")
    bot.register_next_step_handler(msg, poll_options, (m.text or "").strip())


def poll_options(m, title):
    options = [x.strip() for x in (m.text or "").split("\n") if x.strip()]
    if not 2 <= len(options) <= 8:
        msg = bot.send_message(m.chat.id, "❌ 2 dan 8 gacha variant kerak. Qayta yozing:")
        bot.register_next_step_handler(msg, poll_options, title)
        return
    pid = new_id()
    db["polls"][pid] = {"title": title or "So'rovnoma", "options": options, "votes": {}, "owner": str(m.from_user.id)}
    save()
    bot.send_message(m.chat.id, f"✔️ Ovoz berish yaratildi! Raqami: {pid}")


# 4-BO'LIM: OVOZ BERISH
def section4_poll_list(m):
    if not db["polls"]:
        bot.send_message(m.chat.id, "Hozircha ovoz berish yo'q.")
        return
    kb = InlineKeyboardMarkup(row_width=1)
    for pid, poll in db["polls"].items():
        kb.add(InlineKeyboardButton(poll["title"], callback_data=f"poll:{pid}"))
    bot.send_message(m.chat.id, "Mavzuni tanlang:", reply_markup=kb)


def poll_result_text(poll):
    total = len(poll["votes"])
    lines = [f"🗳️ {poll['title']}\n"]
    counts = list(poll["votes"].values())
    for i, option in enumerate(poll["options"]):
        count = counts.count(i)
        percent = round(count * 100 / total) if total else 0
        lines.append(f"{option}: {count} ta ({percent}%)")
    lines.append(f"\nJami ovoz: {total}")
    return "\n".join(lines)


@bot.callback_query_handler(func=lambda c: c.data.startswith("poll:"))
def poll_show(c):
    pid = c.data.split(":", 1)[1]
    poll = db["polls"].get(pid)
    if not poll:
        bot.answer_callback_query(c.id, "Topilmadi")
        return
    bot.answer_callback_query(c.id)
    uid = str(c.from_user.id)
    if uid in poll["votes"]:
        bot.send_message(c.message.chat.id, "Siz ovoz bergansiz ✔️\n\n" + poll_result_text(poll))
        return
    kb = InlineKeyboardMarkup(row_width=1)
    for i, option in enumerate(poll["options"]):
        kb.add(InlineKeyboardButton(option, callback_data=f"vote:{pid}:{i}"))
    bot.send_message(c.message.chat.id, f"🗳️ {poll['title']}", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data.startswith("vote:"))
def poll_vote(c):
    _, pid, idx = c.data.split(":", 2)
    poll = db["polls"].get(pid)
    uid = str(c.from_user.id)
    if not poll or uid in poll["votes"]:
        bot.answer_callback_query(c.id, "Siz allaqachon ovoz bergansiz")
        return
    poll["votes"][uid] = int(idx)
    save()
    bot.answer_callback_query(c.id, "Ovozingiz qabul qilindi ✔️")
    bot.edit_message_text(poll_result_text(poll), c.message.chat.id, c.message.message_id)


# 5-BO'LIM: ANKETA
FORM_QUESTIONS = [
    "Ismingiz va familiyangiz?",
    "Yoshingiz?",
    "Telefon raqamingiz?",
    "Manzilingiz?",
    "Bot haqida fikringiz?",
]


def section5_from(m):
    ask_from(m.chat.id, m.from_user, [])


def ask_from(chat_id, user, answers):
    if len(answers) == len(FORM_QUESTIONS):
        db["forms"].append({"user_id": str(user.id), "answers": answers})
        save()
        bot.send_message(chat_id, "✔️ Anketa to'ldirildi. Rahmat!")
        if ADMIN_CHAT_ID:
            try:
                summary = "\n".join(f"• {q}: {a}" for q, a in zip(FORM_QUESTIONS, answers))
                bot.send_message(ADMIN_CHAT_ID, f"📩 Yangi anketa ({user.id}):\n{summary}")
            except Exception:
                pass
        return
    idx = len(answers)
    msg = bot.send_message(chat_id, f"{idx + 1}/{len(FORM_QUESTIONS)} — {FORM_QUESTIONS[idx]}")
    bot.register_next_step_handler(msg, from_answer, user, answers)


def from_answer(m, user, answers):
    answers.append((m.text or "-").strip() or "-")
    ask_from(m.chat.id, user, answers)


# 6-BO'LIM: REYTING
def section6_rating(m):
    totals = {}
    for _, items in db["results"].items():
        if not items:
            continue
        name = items[-1].get("name", "Foydalanuvchi")
        totals[name] = totals.get(name, 0) + sum(x["score"] for x in items)
    if not totals:
        bot.send_message(m.chat.id, "Hali natijalar yo'q.")
        return
    top = sorted(totals.items(), key=lambda x: x[1], reverse=True)[:10]
    lines = ["🏆 TOP 10:\n"]
    for place, (name, score) in enumerate(top, 1):
        lines.append(f"{place}. {name} — {score} ball")
    bot.send_message(m.chat.id, "\n".join(lines))


# 7-BO'LIM: MENING NATIJALARIM
def section7_my_results(m):
    items = db["results"].get(str(m.from_user.id), [])
    if not items:
        bot.send_message(m.chat.id, "Siz hali quiz yechmagansiz.")
        return
    lines = ["📊 Oxirgi natijalaringiz:\n"]
    for x in items[-10:]:
        lines.append(f"• {x['title']}: {x['score']}/{x['total']}")
    bot.send_message(m.chat.id, "\n".join(lines))


# 8-BO'LIM: MENING QUIZLARIM
def section8_my_quizzes(m):
    uid = str(m.from_user.id)
    mine = {k: v for k, v in db["quizzes"].items() if v.get("owner") == uid}
    if not mine:
        bot.send_message(m.chat.id, "Siz hali quiz tuzmagansiz.")
        return
    kb = InlineKeyboardMarkup(row_width=1)
    for qid, quiz in mine.items():
        kb.add(InlineKeyboardButton(f"🗑️ {quiz['title']}", callback_data=f"del:{qid}"))
    bot.send_message(m.chat.id, "O'chirish uchun quizni bosing:", reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data.startswith("del:"))
def delete_quiz(c):
    qid = c.data.split(":", 1)[1]
    uid = str(c.from_user.id)
    quiz = db["quizzes"].get(qid)
    if not quiz:
        bot.answer_callback_query(c.id, "Topilmadi")
        return
    if quiz.get("owner") != uid:
        bot.answer_callback_query(c.id, "Faqat muallif o'chira oladi", show_alert=True)
        return
    del db["quizzes"][qid]
    save()
    bot.answer_callback_query(c.id, "O'chirildi ✔️")
    bot.edit_message_text("Quiz o'chirildi.", c.message.chat.id, c.message.message_id)


# 9-BO'LIM: PROFIL
def section9_profile(m):
    uid = str(m.from_user.id)
    quiz_count = sum(1 for v in db["quizzes"].values() if v.get("owner") == uid)
    result_count = len(db["results"].get(uid, []))
    bot.send_message(
        m.chat.id,
        f"🧑🏻‍✈️ Profil\nID: {uid}\nIsm: {m.from_user.first_name}\nTuzilgan quizlar: {quiz_count}\nYechilgan quizlar: {result_count}",
    )


# 10-BO'LIM: YORDAM
def section10_help(m):
    bot.send_message(
        m.chat.id,
        "❗ Yordam\n• Quiz tuzishda savollar tugagach /tugat yuboring.\n• Anketa to'ldirilgach (agar sozlangan bo'lsa) adminga xabar yuboriladi.",
    )


if __name__ == "__main__":
    bot.infinity_polling(skip_pending=True)
