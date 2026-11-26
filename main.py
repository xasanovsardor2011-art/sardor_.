
import asyncio
import os
import re

from dotenv import load_dotenv

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton

from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext

from openai import AsyncOpenAI


# ==================================
# SOZLAMALAR
# ==================================

load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not TOKEN:
    raise ValueError("BOT_TOKEN topilmadi!")

if not GROQ_API_KEY:
    raise ValueError("GROQ_API_KEY topilmadi!")

bot = Bot(token=TOKEN)
dp = Dispatcher()

client = AsyncOpenAI(
    api_key=GROQ_API_KEY,
    base_url="https://api.groq.com/openai/v1"
)


# ==================================
# ASOSIY MENYU
# ==================================

menu = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📖 Referat"),
            KeyboardButton(text="✍️ Insho")
        ],
        [
            KeyboardButton(text="📝 Esse"),
            KeyboardButton(text="📊 Loyiha ishi")
        ]
    ],
    resize_keyboard=True
)


# ==================================
# HOLATLAR
# ==================================

class Form(StatesGroup):
    fullname = State()
    school = State()
    subject_topic = State()
    pages = State()
    language = State()


# ==================================
# BOSHLASH
# ==================================

@dp.message(CommandStart())
async def start(message: Message, state: FSMContext):
    await state.clear()

    await message.answer(
        "Assalomu alaykum! 👋\n\n"
        "🎓 Referent AI botiga xush kelibsiz!\n\n"
        "📚 Kerakli ish turini tanlang:",
        reply_markup=menu
    )


# ==================================
# ISH TURINI TANLASH
# ==================================

@dp.message(F.text.in_([
    "📖 Referat",
    "✍️ Insho",
    "📝 Esse",
    "📊 Loyiha ishi"
]))
async def choose_type(message: Message, state: FSMContext):

    await state.clear()

    await state.update_data(work_type=message.text)

    await state.set_state(Form.fullname)

    await message.answer(
        "👤 1. Ism-familiyangizni kiriting:"
    )


# ==================================
# 1. ISM FAMILIYA
# ==================================

@dp.message(Form.fullname)
async def get_fullname(message: Message, state: FSMContext):

    await state.update_data(fullname=message.text)

    await state.set_state(Form.school)

    await message.answer(
        "🏫 2. Sinfingiz va maktabingizni birga yozing.\n\n"
        "Masalan: 9-sinf, 12-maktab"
    )


# ==================================
# 2. SINF VA MAKTAB
# ==================================

@dp.message(Form.school)
async def get_school(message: Message, state: FSMContext):

    await state.update_data(school=message.text)

    await state.set_state(Form.subject_topic)

    await message.answer(
        "📚 3. Fan nomi va mavzuni birga yozing.\n\n"
        "Masalan: Tarix — Amir Temur davlati"
    )


# ==================================
# 3. FAN VA MAVZU
# ==================================

@dp.message(Form.subject_topic)
async def get_subject_topic(message: Message, state: FSMContext):

    await state.update_data(subject_topic=message.text)

    await state.set_state(Form.pages)

    await message.answer(
        "📄 4. Nechta bet kerak?\n\n"
        "Masalan: 5 bet"
    )


# ==================================
# 4. BETLAR SONI
# ==================================

@dp.message(Form.pages)
async def get_pages(message: Message, state: FSMContext):

    pages = re.search(r"\d+", message.text or "")

    if not pages:
        await message.answer(
            "❗ Iltimos, betlar sonini raqam bilan yozing.\n"
            "Masalan: 5"
        )
        return

    pages = int(pages.group())

    if pages < 1 or pages > 20:
        await message.answer(
            "❗ Betlar soni 1 dan 20 gacha bo‘lishi kerak."
        )
        return

    await state.update_data(pages=pages)

    await state.set_state(Form.language)

    await message.answer(
        "🌐 5. Qaysi tilda tayyorlaymiz?\n\n"
        "Masalan: O‘zbek tilida"
    )


# ==================================
# MATNNI TOZALASH
# ==================================

def clean_text(text):
    text = re.sub(r"\*\*|__|`", "", text)
    text = re.sub(r"(?m)^#{1,6}\s*", "", text)
    text = re.sub(r"(?m)^\s*[-*]\s+", "• ", text)

    return text.strip()


# ==================================
# UZUN MATNNI BO'LISH
# ==================================

def split_text(text, limit=3900):

    parts = []

    while len(text) > limit:

        position = text.rfind("\n", 0, limit)

        if position == -1:
            position = limit

        parts.append(text[:position])

        text = text[position:].strip()

    if text:
        parts.append(text)

    return parts


# ==================================
# GROQ AI ORQALI ISH TAYYORLASH
# ==================================

async def generate_text(data):

    work_type = data["work_type"]
    pages = data["pages"]

    prompt = f"""
Sen professional ta'limiy ishlar tayyorlovchi yordamchisan.

Quyidagi ma'lumotlar asosida to'liq va sifatli ish yoz.

ISH TURI: {work_type}
O'QUVCHI: {data['fullname']}
SINF VA MAKTAB: {data['school']}
FAN VA MAVZU: {data['subject_topic']}
BETLAR SONI: {pages}
TIL: {data['language']}

TALABLAR:

1. Ishni mavzuga mos qilib to'liq yoz.
2. Faqat reja yoki qisqa ma'lumot bilan cheklanma.
3. Kirish, asosiy qism va xulosa bo'lsin.
4. Foydalanilgan adabiyotlar ro'yxatini qo'sh.
5. Har bir betni alohida ajrat.
6. Betlarni quyidagicha belgilagin:

📄 1-BET
Matn...

📄 2-BET
Matn...

7. So'ralgan betlar soniga mos ravishda yoz.
8. Har bir bet mazmunli va yetarlicha batafsil bo'lsin.
9. Ism, sinf, maktab va fan ma'lumotlarini boshida ko'rsat.
10. Matnda Markdown belgilaridan foydalanma.
11. Sarlavhalar oddiy, tushunarli va chiroyli bo'lsin.
12. Mavzuga mos emojilarni me'yorida ishlat.
13. O'zbek tilida grammatik xatolarsiz yoz.
14. Bir xil gaplarni takrorlama.
15. Haqiqiy bo'lmagan manbalarni to'qib chiqarma.

Ishni tayyor holatda yozishni boshlagin.
"""

    response = await client.chat.completions.create(

        model="llama-3.3-70b-versatile",

        messages=[
            {
                "role": "system",
                "content": "Sen sifatli va batafsil ta'limiy ishlar tayyorlovchi yordamchisan."
            },
            {
                "role": "user",
                "content": prompt
            }
        ],

        max_tokens=7000
    )

    result = response.choices[0].message.content

    return clean_text(
        result or "Ishni tayyorlashda xatolik yuz berdi."
    )


# ==================================
# 5. TIL VA ISHNI TAYYORLASH
# ==================================

@dp.message(Form.language)
async def get_language(message: Message, state: FSMContext):

    await state.update_data(language=message.text)

    await message.answer(
        "⏳ Ma'lumotlaringiz qabul qilindi.\n"
        "AI ish tayyorlamoqda, biroz kuting..."
    )

    data = await state.get_data()

    try:

        result = await generate_text(data)

        for part in split_text(result):
            await message.answer(part)

    except Exception as e:

        print("AI XATOLIGI:", repr(e))

        await message.answer(
            "❌ AI bilan bog'lanishda xatolik yuz berdi.\n\n"
            "Birozdan keyin qayta urinib ko'ring."
        )

    finally:

        await state.clear()


# ==================================
# BOTNI ISHGA TUSHIRISH
# ==================================

async def main():

    print("REFERENT AI ISHGA TUSHDI!")

    await dp.start_polling(bot)


if __name__ == "__main__":

    asyncio.run(main())
