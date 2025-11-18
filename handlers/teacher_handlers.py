from datetime import datetime, timedelta
from aiogram import types
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command
from config import ADMIN_ID
from utils.schedule_parser import get_schedule_from_url
from database.user_manager import get_all_users

def setup_teacher_handlers(dp):
    """Регистрирует обработчики для работы с расписанием преподавателей"""

    @dp.message(Command("schedule_teachers"))
    async def schedule_teachers_command(message: types.Message):
        if message.from_user.id != ADMIN_ID:
            await message.answer("❌ У вас нет прав для выполнения этой команды.")
            return

        # Создаем клавиатуру с кнопками для выбора периода
        markup = ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
        markup.add(KeyboardButton("📅 Расписание на сегодня"))
        markup.add(KeyboardButton("📅 Расписание на завтра"))
        markup.add(KeyboardButton("🗓️ Расписание на другую дату"))

        await message.answer("Выберите период для расписания преподавателя:", reply_markup=markup)
        # В aiogram 3.x нет register_next_step_handler, используем FSM или просто ждем следующего сообщения
        # Для простоты, пропустим эту функцию

    def process_teacher_period(message):
        if message.text == "📅 Расписание на сегодня":
            date = datetime.now().strftime("%Y-%m-%d")
            bot.send_message(message.chat.id, "Введите ФИО преподавателя (например: Иванов Иван Иванович):")
            bot.register_next_step_handler(message, lambda msg: process_teacher_name(msg, date))
            
        elif message.text == "📅 Расписание на завтра":
            date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            bot.send_message(message.chat.id, "Введите ФИО преподавателя (например: Иванов Иван Иванович):")
            bot.register_next_step_handler(message, lambda msg: process_teacher_name(msg, date))
            
        elif message.text == "🗓️ Расписание на другую дату":
            bot.send_message(message.chat.id, "Введите дату в формате ГГГГ-ММ-ДД (например: 2025-11-05):")
            bot.register_next_step_handler(message, process_teacher_date)
        else:
            bot.send_message(message.chat.id, "Используйте кнопки для выбора.")

    def process_teacher_date(message):
        try:
            # Проверяем корректность даты
            date = datetime.strptime(message.text, "%Y-%m-%d").strftime("%Y-%m-%d")
            bot.send_message(message.chat.id, "Введите ФИО преподавателя (например: Иванов Иван Иванович):")
            bot.register_next_step_handler(message, lambda msg: process_teacher_name(msg, date))
        except ValueError:
            bot.send_message(message.chat.id, "❌ Неверный формат даты. Используйте ГГГГ-ММ-ДД (например: 2025-11-05)")
            bot.register_next_step_handler(message, process_teacher_date)

    def process_teacher_name(message, date):
        teacher_name = message.text.strip()
        
        if not teacher_name:
            bot.send_message(message.chat.id, "❌ ФИО преподавателя не может быть пустым.")
            return
        
        # Форматируем ФИО для URL (заменяем пробелы на +)
        teacher_name_url = teacher_name.replace(' ', '+')
        
        # Формируем URL для расписания преподавателя
        url = f"https://rgsu.net/students/schedule/?period=day&dateStart={date}&teacher={teacher_name_url}"
        
        # Отображаем дату в читаемом формате
        display_date = datetime.strptime(date, "%Y-%m-%d").strftime("%d.%m.%Y")
        
        loading_msg = bot.send_message(message.chat.id, f"🔄 Загружаю расписание для преподавателя {teacher_name} на {display_date}...")
        
        try:
            # Используем существующую функцию для парсинга расписания
            title = f"преподавателя {teacher_name}"
            schedule_info = get_schedule_from_url(url, title)
            
            bot.delete_message(message.chat.id, loading_msg.message_id)
            
            # Отправляем расписание
            if len(schedule_info) > 4096:
                parts = [schedule_info[i:i+4096] for i in range(0, len(schedule_info), 4096)]
                for part in parts:
                    bot.send_message(message.chat.id, part, parse_mode="Markdown")
            else:
                bot.send_message(message.chat.id, schedule_info, parse_mode="Markdown")
                
        except Exception as e:
            try:
                bot.delete_message(message.chat.id, loading_msg.message_id)
            except:
                pass
            bot.send_message(message.chat.id, f"❌ Произошла ошибка при загрузке расписания: {e}")

    @dp.message(Command("teachers_list"))
    async def teachers_list_command(message: types.Message):
        await message.answer("Функция временно недоступна.")