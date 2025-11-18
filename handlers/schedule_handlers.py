from datetime import datetime
import time
from aiogram import types
from database.user_manager import get_user_info, get_schedule_url
from utils.schedule_parser import get_schedule_from_url
from keyboards.schedule_keyboards import create_schedule_navigation
from keyboards.menus import main_menu

async def handle_schedule(message: types.Message, date=None):
    """Обработчик кнопки расписания для студентов"""
    user_id = message.from_user.id

    # Используем переданную дату или сегодняшнюю
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")

    # Получаем URL расписания
    url, error = get_schedule_url(user_id, date)

    if error:
        await message.answer(error, reply_markup=main_menu("student"))
        return

    user_info = get_user_info(user_id)
    group_name = user_info.get("Group", "неизвестной группы") if user_info else "неизвестной группы"

    start_time = time.time()

    try:
        schedule_info = get_schedule_from_url(url, group_name, date)

        # Отправляем расписание без кнопок для скорости
        if len(schedule_info) > 4096:
            parts = [schedule_info[i:i+4096] for i in range(0, len(schedule_info), 4096)]
            for part in parts:
                await message.answer(part)
        else:
            await message.answer(schedule_info)

        end_time = time.time()
        print(f"Общее время дневного расписания: {end_time - start_time:.2f} секунд")

    except Exception as e:
        await message.answer(f"❌ Произошла ошибка при загрузке расписания: {e}", reply_markup=main_menu("student"))

def setup_schedule_handlers(dp):
    """Настраивает обработчики расписания"""

    @dp.callback_query(lambda call: call.data.startswith('std:'))
    async def handle_student_schedule_callback(call: types.CallbackQuery):
        """Обработчик callback для навигации по расписанию студента"""
        # Разбираем callback_data: std:user_id:date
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

        group_name = user_info.get("Group", "неизвестной группы")

        # Получаем URL расписания
        url, error = get_schedule_url(user_id, date)

        if error:
            await call.answer(error)
            return

        # Показываем загрузку
        await call.answer("🔄 Загружаем расписание...")

        try:
            # Получаем расписание
            schedule_info = get_schedule_from_url(url, group_name, date)

            # Создаем новую клавиатуру навигации
            keyboard = create_schedule_navigation(date, "student", user_id=user_id)

            # Проверяем длину сообщения
            if len(schedule_info) > 4096:
                # Если сообщение слишком длинное, отправляем новое разбитое на части
                await call.bot.delete_message(call.message.chat.id, call.message.message_id)
                parts = [schedule_info[i:i+4096] for i in range(0, len(schedule_info), 4096)]
                for part in parts[:-1]:
                    await call.bot.send_message(call.message.chat.id, part)
                await call.bot.send_message(call.message.chat.id, parts[-1], reply_markup=keyboard)
            else:
                try:
                    # Пытаемся обновить существующее сообщение
                    await call.bot.edit_message_text(
                        chat_id=call.message.chat.id,
                        message_id=call.message.message_id,
                        text=schedule_info,
                        reply_markup=keyboard
                    )
                except Exception as edit_error:
                    # Если не удалось отредактировать (например, сообщение слишком длинное или не изменено),
                    # удаляем старое и отправляем новое
                    if "message is not modified" in str(edit_error):
                        # Сообщение не изменилось - просто выходим
                        await call.answer("ℹ️ Расписание не изменилось")
                        return
                    else:
                        # Другие ошибки редактирования - удаляем и отправляем заново
                        await call.bot.delete_message(call.message.chat.id, call.message.message_id)
                        await call.bot.send_message(call.message.chat.id, schedule_info, reply_markup=keyboard)

        except Exception as e:
            # Обрабатываем ошибку и отправляем короткое сообщение в callback
            error_message = str(e)
            if len(error_message) > 200:
                error_message = error_message[:197] + "..."
            await call.answer(f"❌ Ошибка: {error_message}")

    return handle_schedule