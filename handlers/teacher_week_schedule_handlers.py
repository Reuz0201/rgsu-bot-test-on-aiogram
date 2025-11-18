from aiogram import types
from keyboards.menus import express_functions_menu, week_schedule_menu, main_menu
from utils.teacher_week_schedule_parser import get_teacher_week_schedule
from database.user_manager import get_user_info, get_user_type

def setup_teacher_week_schedule_handlers(dp):
    @dp.message(lambda message: message.text == "🛠️ Эксперементальные функции" and get_user_type(message.from_user.id) == "teacher")
    async def handle_teacher_express_functions(message: types.Message):
        await message.answer("Экспресс-функции:", reply_markup=express_functions_menu())

    @dp.message(lambda message: message.text == "📅 Расписание на неделю" and get_user_type(message.from_user.id) == "teacher")
    async def handle_teacher_week_schedule(message: types.Message):
        await message.answer("Выберите неделю:", reply_markup=week_schedule_menu())

    @dp.message(lambda message: message.text in ["📅 Текущая неделя", "📅 Следующая неделя"] and get_user_type(message.from_user.id) == "teacher")
    async def handle_teacher_week_choice(message: types.Message):
        chat_id = message.chat.id
        user_id = message.from_user.id

        # Получаем информацию о пользователе
        user_info = get_user_info(user_id)

        if not user_info:
            await message.answer("❌ Ваши данные не найдены. Нажмите /start", reply_markup=express_functions_menu())
            return

        # Получаем ФИО преподавателя
        teacher_name = user_info.get("TeacherName", "")
        if not teacher_name:
            await message.answer("❌ Сначала укажите свое ФИО в настройках.", reply_markup=express_functions_menu())
            return

        week_offset = 0 if message.text == "📅 Текущая неделя" else 1

        await message.answer("⏳ Загружаю расписание...")

        try:
            # Получаем расписание преподавателя на неделю
            messages = get_teacher_week_schedule(teacher_name, week_offset)

            # Отправляем каждое сообщение (по дням)
            for msg in messages:
                await message.answer(msg, parse_mode='Markdown')

        except Exception as e:
            await message.answer(f"❌ Ошибка при получении расписания: {str(e)}")

        # Возвращаем меню экспресс-функций
        await message.answer("Выберите действие:", reply_markup=express_functions_menu())

    @dp.message(lambda message: message.text == "↩️ Назад" and get_user_type(message.from_user.id) == "teacher")
    async def handle_teacher_back_from_week_schedule(message: types.Message):
        await message.answer("Главное меню:", reply_markup=main_menu("teacher"))