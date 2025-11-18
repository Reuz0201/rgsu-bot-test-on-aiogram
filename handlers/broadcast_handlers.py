import json
import os
from aiogram import types
from aiogram.types import ReplyKeyboardRemove
from aiogram.filters import Command

from config import ADMIN_ID, broadcast_text
from database.user_manager import get_all_users
from keyboards.menus import confirm_keyboard, main_menu
from utils.formatters import format_broadcast_message

# Выносим функции, которые используются в обработчиках
def save_last_broadcast(user_id, message_id):
    try:
        if os.path.exists("last_broadcast.json"):
            with open("last_broadcast.json", "r") as f:
                data = json.load(f)
        else:
            data = {}

        data[str(user_id)] = message_id

        with open("last_broadcast.json", "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        print(f"Ошибка при сохранении последней рассылки: {e}")

async def delete_last_broadcast(bot):
    try:
        if os.path.exists("last_broadcast.json"):
            with open("last_broadcast.json", "r") as f:
                data = json.load(f)
        else:
            return 0, 0

        total_users = len(data)
        success_count = 0
        failed_count = 0

        for user_id, message_id in data.items():
            try:
                await bot.delete_message(user_id, message_id)
                success_count += 1
            except Exception as e:
                failed_count += 1

        with open("last_broadcast.json", "w") as f:
            json.dump({}, f, indent=4)

        return success_count, failed_count
    except Exception as e:
        print(f"Ошибка при удалении рассылки: {e}")
        return 0, 0

async def send_broadcast(message: types.Message, text, bot):
    try:
        users = get_all_users()
        total_users = len(users)
        success_count = 0
        failed_count = 0

        formatted_message = format_broadcast_message(text)

        for user_id in users.keys():
            try:
                sent_message = await bot.send_message(user_id, formatted_message, parse_mode="Markdown")
                save_last_broadcast(user_id, sent_message.message_id)
                success_count += 1
            except Exception as e:
                failed_count += 1

        report = (
            f"✅ Рассылка завершена.\n"
            f"Всего пользователей: {total_users}\n"
            f"Успешно отправлено: {success_count}\n"
            f"Не удалось отправить: {failed_count}"
        )
        await message.answer(report, reply_markup=main_menu())
    except Exception as e:
        await message.answer(f"❌ Ошибка при рассылке: {e}")
    finally:
        global broadcast_text
        broadcast_text = None

def setup_broadcast_handlers(dp):
    """Регистрирует обработчики рассылки"""

    @dp.message(Command("broadcast"))
    async def broadcast_message(message: types.Message):
        if message.from_user.id == ADMIN_ID:
            await message.answer("Введите сообщение для рассылки:")
            # В aiogram нет register_next_step_handler, используем FSM или просто ждем следующего сообщения
            # Для простоты, сделаем глобальную переменную для состояния
            global waiting_for_broadcast_text
            waiting_for_broadcast_text = True
        else:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")

    @dp.message(lambda message: getattr(globals().get('waiting_for_broadcast_text', None), False, False))
    async def confirm_broadcast(message: types.Message):
        global broadcast_text, waiting_for_broadcast_text
        broadcast_text = message.text
        waiting_for_broadcast_text = False
        await message.answer(f"Вы хотите отправить это сообщение всем пользователям?\n\n{broadcast_text}",
                          reply_markup=confirm_keyboard())

    @dp.message(lambda message: message.text in ["✅ Да", "❌ Нет"])
    async def handle_confirmation(message: types.Message):
        global broadcast_text
        if message.text == "✅ Да":
            await message.answer("Рассылка началась...", reply_markup=ReplyKeyboardRemove())
            await send_broadcast(message, broadcast_text, message.bot)
        else:
            await message.answer("Рассылка отменена.", reply_markup=ReplyKeyboardRemove())
            broadcast_text = None

    @dp.message(Command("delete_last_broadcast"))
    async def handle_delete_last_broadcast(message: types.Message):
        if message.from_user.id == ADMIN_ID:
            success_count, failed_count = await delete_last_broadcast(message.bot)
            report = (
                f"✅ Удаление последнего сообщения рассылки завершено.\n"
                f"Всего пользователей: {success_count + failed_count}\n"
                f"Успешно удалено: {success_count}\n"
                f"Не удалось удалить: {failed_count}"
            )
            await message.answer(report, reply_markup=main_menu())
        else:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")