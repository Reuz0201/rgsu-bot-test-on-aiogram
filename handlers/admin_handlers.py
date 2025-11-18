import json
import os
from datetime import datetime
from aiogram import types
from aiogram.types import ReplyKeyboardRemove
from aiogram.filters import Command

from database.user_manager import get_schedule_url

from config import ADMIN_ID, users_messages_ids
from database.user_manager import get_all_users, find_group_id, get_user_info
from keyboards.menus import main_menu
from utils.formatters import format_date

def setup_admin_handlers(dp):
    """Регистрирует обработчики команд администратора"""

    @dp.message(Command("admin_help"))
    async def sender_admin_help_menu(message: types.Message):
        help_text = (
            "Доступные команды:\n"
            "/broadcast - Рассылка\n"
            "/delete_last_broadcast - Удалить последнюю рассылку\n"
            "/users - Список пользователей\n"
            "/user_info - Информация о пользователе\n"
            "/find_group - Найти ID группы\n"
            "/schedule_teachers - Расписание преподавателей\n"
            "/test_url - Тест URL расписания"
        )
        await message.answer(help_text)

    @dp.message(Command("find_group"))
    async def find_group_command(message: types.Message):
        """Поиск ID группы по названию"""
        if message.from_user.id != ADMIN_ID:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")
            return

        if len(message.text.split()) > 1:
            group_name = " ".join(message.text.split()[1:])
            group_id = find_group_id(group_name)

            if group_id:
                await message.answer(f"✅ Группа: {group_name}\n🆔 ID: {group_id}")
            else:
                await message.answer(f"❌ Группа '{group_name}' не найдена")
        else:
            await message.answer("❌ Укажите название группы: /find_group <название группы>")

    @dp.message(Command("users"))
    async def show_users(message: types.Message):
        if message.from_user.id == ADMIN_ID:
            users = get_all_users()
            if not users:
                await message.answer("❌ Нет пользователей.")
                return

            # Очищаем предыдущий список сообщений
            global users_messages_ids
            users_messages_ids = []

            # Преобразуем пользователей в список для удобства
            users_list = []
            for user_id, user_data in users.items():
                users_list.append({
                    "id": user_id,
                    "name": user_data.get("Name", "Не указано"),
                    "username": user_data.get("User", "Не указан"),
                    "group": user_data.get("Group", "Не указана"),
                    "reg_date": user_data.get("RegistrationDate", "Неизвестно")
                })

            # Получаем общее количество пользователей
            total_users = len(users_list)

            # Разбиваем на части по 15 пользователей
            chunk_size = 15
            total_chunks = (len(users_list) + chunk_size - 1) // chunk_size

            for i in range(total_chunks):
                start_idx = i * chunk_size
                end_idx = min((i + 1) * chunk_size, len(users_list))
                chunk = users_list[start_idx:end_idx]

                # Формируем сообщение для текущей части
                user_list = f"📊 Список пользователей ({i+1}/{total_chunks}):\n\n"

                for user in chunk:
                    # Форматируем дату
                    reg_date = user["reg_date"]
                    try:
                        reg_date = datetime.fromisoformat(reg_date).strftime("%d.%m.%Y %H:%M")
                    except:
                        pass

                    user_list += f"🆔 ID: {user['id']}\n"
                    user_list += f"👤 Имя: {user['name']}\n"
                    user_list += f"📱 Юзернейм: {user['username']}\n"
                    user_list += f"🎓 Группа: {user['group']}\n"
                    user_list += f"📅 Регистрация: {reg_date}\n"
                    user_list += "─" * 30 + "\n"

                # Добавляем информацию об общем количестве пользователей в последнее сообщение
                if i == total_chunks - 1:
                    user_list += f"\n👥 Всего пользователей в боте: {total_users}"

                # Отправляем сообщение и сохраняем его ID
                sent_message = await message.answer(user_list)
                users_messages_ids.append(sent_message.message_id)
        else:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")

    @dp.message(Command("delete_users"))
    async def delete_users_messages(message: types.Message):
        if message.from_user.id != ADMIN_ID:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")
            return

        global users_messages_ids

        if not users_messages_ids:
            await message.answer("ℹ️ Нет сообщений с пользователями для удаления.")
            return

        deleted_count = 0
        failed_count = 0

        for msg_id in users_messages_ids:
            try:
                await message.bot.delete_message(message.chat.id, msg_id)
                deleted_count += 1
            except Exception as e:
                failed_count += 1
                print(f"Ошибка при удалении сообщения {msg_id}: {e}")

        users_messages_ids = []

        report = f"✅ Удалено сообщений: {deleted_count}\n❌ Не удалось удалить: {failed_count}"
        await message.answer(report)

    @dp.message(Command("teacher_list"))
    async def show_teachers_list(message: types.Message):
        if message.from_user.id != ADMIN_ID:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")
            return

        users = get_all_users()
        if not users:
            await message.answer("❌ Нет пользователей.")
            return

        # Фильтруем только преподавателей
        teachers = {user_id: user_data for user_id, user_data in users.items()
                   if user_data.get("UserType") == "teacher"}

        if not teachers:
            await message.answer("❌ Нет зарегистрированных преподавателей.")
            return

        # Очищаем предыдущий список сообщений
        global teachers_messages_ids
        teachers_messages_ids = []

        # Преобразуем преподавателей в список для удобства
        teachers_list = []
        for user_id, user_data in teachers.items():
            teachers_list.append({
                "id": user_id,
                "name": user_data.get("Name", "Не указано"),
                "username": user_data.get("User", "Не указан"),
                "teacher_name": user_data.get("TeacherName", "Не указано"),
                "reg_date": user_data.get("RegistrationDate", "Неизвестно"),
                "last_activity": user_data.get("LastActivity", "Неизвестно")
            })

        # Разбиваем на части по 15 преподавателей
        chunk_size = 15
        total_chunks = (len(teachers_list) + chunk_size - 1) // chunk_size

        for i in range(total_chunks):
            start_idx = i * chunk_size
            end_idx = min((i + 1) * chunk_size, len(teachers_list))
            chunk = teachers_list[start_idx:end_idx]

            # Формируем сообщение для текущей части
            teacher_list_text = f"👨‍🏫 Список преподавателей ({i+1}/{total_chunks}):\n\n"

            for teacher in chunk:
                # Форматируем даты
                reg_date = format_date(teacher["reg_date"])
                last_activity = format_date(teacher["last_activity"])

                teacher_list_text += f"🆔 ID: {teacher['id']}\n"
                teacher_list_text += f"👤 Имя в TG: {teacher['name']}\n"
                teacher_list_text += f"📱 Юзернейм: {teacher['username']}\n"
                teacher_list_text += f"📛 ФИО преподавателя: {teacher['teacher_name']}\n"
                teacher_list_text += f"📅 Регистрация: {reg_date}\n"
                teacher_list_text += f"🕐 Последняя активность: {last_activity}\n"
                teacher_list_text += "─" * 30 + "\n"

            # Отправляем сообщение и сохраняем его ID
            sent_message = await message.answer(teacher_list_text)
            teachers_messages_ids.append(sent_message.message_id)

    @dp.message(Command("delete_teacher_list"))
    async def delete_teachers_messages(message: types.Message):
        if message.from_user.id != ADMIN_ID:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")
            return

        global teachers_messages_ids

        if not teachers_messages_ids:
            await message.answer("ℹ️ Нет сообщений со списком преподавателей для удаления.")
            return

        deleted_count = 0
        failed_count = 0

        # Пытаемся удалить все сообщения из списка
        for msg_id in teachers_messages_ids:
            try:
                await message.bot.delete_message(message.chat.id, msg_id)
                deleted_count += 1
            except Exception as e:
                failed_count += 1
                print(f"Ошибка при удалении сообщения {msg_id}: {e}")

        # Очищаем список
        teachers_messages_ids = []

        # Отправляем отчет
        report = f"✅ Удалено сообщений: {deleted_count}\n❌ Не удалось удалить: {failed_count}"
        await message.answer(report)

    @dp.message(Command("test_url"))
    async def test_url_command(message: types.Message):
        """Команда для тестирования URL расписания"""
        user_id = message.from_user.id
        url, error = get_schedule_url(user_id)

        if error:
            await message.answer(error)
        else:
            await message.answer(f"🔗 Ваш URL расписания:\n{url}")

    @dp.message(lambda message: message.reply_to_message and message.from_user.id == ADMIN_ID)
    async def handle_admin_reply(message: types.Message):
        admin_reply = message.text
        original_message = message.reply_to_message.text

        if "🆔 ID:" not in original_message or "💬 Сообщение:" not in original_message:
            await message.bot.send_message(ADMIN_ID, "❌ Не удалось определить пользователя. Сообщение имеет неверный формат.")
            return

        try:
            user_id_part = original_message.split("🆔 ID: ")[1]
            user_id = int(user_id_part.split("\n")[0])
        except (IndexError, ValueError) as e:
            await message.bot.send_message(ADMIN_ID, f"❌ Не удалось определить ID пользователя. Ошибка: {e}")
            return

        try:
            sent_message = await message.bot.send_message(user_id, f"📨 Ответ от разработчика:\n\n{admin_reply}")

            if hasattr(sent_message, 'message_id'):
                await message.bot.send_message(ADMIN_ID, f"✅ Ответ пользователю {user_id} успешно доставлен.")
            else:
                await message.bot.send_message(ADMIN_ID, f"❌ Не удалось доставить ответ пользователю {user_id}. Ошибка: {sent_message}")
        except Exception as e:
            await message.bot.send_message(ADMIN_ID, f"❌ Не удалось доставить ответ пользователю {user_id}. Ошибка: {e}")

def get_schedule_url(user_id):
    """Генерирует URL расписания для пользователя"""
    user_info = get_user_info(user_id)
    if not user_info:
        return None, "❌ Ваши данные не найдены. Нажмите /start"
    
    group_name = user_info.get("Group", "")
    if not group_name:
        return None, "❌ У вас не указана группа. Нажмите '📌 Указать группу'"
    
    group_id = find_group_id(group_name)
    if not group_id:
        return None, f"❌ Группа '{group_name}' не найдена в базе данных"
    
    today = datetime.now().strftime("%Y-%m-%d")
    url = f"https://rgsu.net/students/schedule/?period=day&dateStart={today}&group={group_id}"
    return url, None