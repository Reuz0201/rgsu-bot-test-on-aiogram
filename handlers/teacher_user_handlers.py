from datetime import datetime
from database.user_manager import get_user_info
from utils.schedule_parser import get_schedule_from_url

def handle_teacher_schedule(bot, message):
    """Обработчик расписания для обычных пользователей-преподавателей"""
    user_id = message.from_user.id
    user_info = get_user_info(user_id)
    
    if not user_info:
        bot.send_message(message.chat.id, "❌ Ваши данные не найдены. Нажмите /start")
        return
    
    teacher_name = user_info.get("TeacherName", "")
    if not teacher_name:
        bot.send_message(message.chat.id, "❌ У вас не указано ФИО. Нажмите '👤 Указать ФИО'")
        return
    
    # Получаем расписание на сегодня
    date = datetime.now().strftime("%Y-%m-%d")
    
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