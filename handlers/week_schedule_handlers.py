from aiogram import types
from keyboards.menus import express_functions_menu, week_schedule_menu, main_menu
from utils.week_schedule_parser import get_week_schedule
from utils.teacher_week_schedule_parser import get_teacher_week_schedule
from database.user_manager import get_user_info, find_group_id, get_user_type

def setup_week_schedule_handlers(dp):
    @dp.message(lambda message: message.text == "🛠️ Эксперементальные функции")
    async def handle_express_functions(message: types.Message):
        user_type = get_user_type(message.from_user.id)
        await message.answer("Эксперементальные функции:", reply_markup=express_functions_menu())

    @dp.message(lambda message: message.text == "↩️ Назад")
    async def handle_back_from_express(message: types.Message):
        user_type = get_user_type(message.from_user.id)
        if user_type in ["student", "teacher"]:
            await message.answer("Главное меню:", reply_markup=main_menu(user_type))