from datetime import datetime
from aiogram import types
from database.user_manager import get_user_info
from utils.schedule_parser import get_schedule_from_url
from keyboards.schedule_keyboards import create_schedule_navigation
from keyboards.menus import main_menu

async def handle_teacher_schedule(message: types.Message, date=None):
    """Обработчик расписания для обычных пользователей-преподавателей"""
    user_id = message.from_user.id
    user_info = get_user_info(user_id)
    
    if not user_info:
        await message.answer("❌ Ваши данные не найдены. Нажмите /start", reply_markup=main_menu("teacher"))
        return

    teacher_name = user_info.get("TeacherName", "")
    if not teacher_name:
        await message.answer("❌ У вас не указано ФИО. Нажмите '👤 Указать ФИО'", reply_markup=main_menu("teacher"))
        return

    # Используем переданную дату или сегодняшнюю
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")

    # Форматируем ФИО для URL
    teacher_name_url = teacher_name.replace(' ', '+')

    # Формируем URL для расписания преподавателя
    url = f"https://rgsu.net/students/schedule/?period=day&dateStart={date}&teacher={teacher_name_url}"

    loading_msg = await message.answer(f"🔄 Загружаю расписание для преподавателя {teacher_name}...")

    try:
        # Используем существующую функцию для парсинга расписания
        title = f"преподавателя {teacher_name}"
        schedule_info = get_schedule_from_url(url, title, date)

        await message.bot.delete_message(message.chat.id, loading_msg.message_id)

        # Создаем клавиатуру навигации
        keyboard = create_schedule_navigation(date, "teacher", user_id=user_id)

        # Отправляем расписание с кнопками навигации
        if len(schedule_info) > 4096:
            parts = [schedule_info[i:i+4096] for i in range(0, len(schedule_info), 4096)]
            for part in parts[:-1]:
                await message.answer(part, parse_mode="Markdown")
            # Последнюю часть отправляем с кнопками
            await message.answer(parts[-1], parse_mode="Markdown", reply_markup=keyboard)
        else:
            await message.answer(schedule_info, parse_mode="Markdown", reply_markup=keyboard)

    except Exception as e:
        try:
            await message.bot.delete_message(message.chat.id, loading_msg.message_id)
        except:
            pass
        await message.answer(f"❌ Произошла ошибка при загрузке расписания: {e}", reply_markup=main_menu("teacher"))

def setup_teacher_schedule_handlers(dp):
    """Настраивает обработчики расписания преподавателей"""

    @dp.callback_query(lambda call: call.data.startswith('tch:'))
    async def handle_teacher_schedule_callback(call: types.CallbackQuery):
        """Обработчик callback для навигации по расписанию преподавателя"""
        # Разбираем callback_data: tch:user_id:date
        parts = call.data.split(':')
        if len(parts) != 3:
            await call.answer("❌ Ошибка в данных")
            return

        user_id = parts[1]
        date = parts[2]

        # Проверяем, что пользователь имеет доступ к этому расписанию
        if str(call.from_user.id) != user_id:
            await call.answer("❌ Нет доступа к этому расписанию")
            return

        # Получаем информацию о пользователе
        user_info = get_user_info(user_id)
        if not user_info:
            await call.answer("❌ Данные пользователя не найдены")
            return

        teacher_name = user_info.get("TeacherName", "")
        if not teacher_name:
            await call.answer("❌ ФИО преподавателя не найдено")
            return

        # Форматируем ФИО для URL
        teacher_name_url = teacher_name.replace(' ', '+')

        # Формируем URL
        url = f"https://rgsu.net/students/schedule/?period=day&dateStart={date}&teacher={teacher_name_url}"

        # Показываем загрузку
        await call.answer("🔄 Загружаем расписание...")

        try:
            # Получаем расписание
            title = f"преподавателя {teacher_name}"
            schedule_info = get_schedule_from_url(url, title, date)

            # Создаем новую клавиатуру навигации
            keyboard = create_schedule_navigation(date, "teacher", user_id=user_id)

            # Обновляем сообщение
            if len(schedule_info) > 4096:
                # Если сообщение слишком длинное, отправляем новое
                await call.bot.delete_message(call.message.chat.id, call.message.message_id)
                parts = [schedule_info[i:i+4096] for i in range(0, len(schedule_info), 4096)]
                for part in parts[:-1]:
                    await call.bot.send_message(call.message.chat.id, part, parse_mode="Markdown")
                await call.bot.send_message(call.message.chat.id, parts[-1], parse_mode="Markdown", reply_markup=keyboard)
            else:
                # Обновляем существующее сообщение
                await call.bot.edit_message_text(
                    chat_id=call.message.chat.id,
                    message_id=call.message.message_id,
                    text=schedule_info,
                    parse_mode="Markdown",
                    reply_markup=keyboard
                )

        except Exception as e:
            await call.answer(f"❌ Ошибка: {e}")

    return handle_teacher_schedule