from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from datetime import datetime, timedelta

def create_schedule_navigation(current_date, user_type, user_id=None, teacher_name=None):
    """Создает клавиатуру навигации по дням для расписания"""
    keyboard = InlineKeyboardMarkup(row_width=2)
    
    # Преобразуем текущую дату в datetime объект
    current_dt = datetime.strptime(current_date, "%Y-%m-%d")
    
    # Даты для кнопок
    prev_date = (current_dt - timedelta(days=1)).strftime("%Y-%m-%d")
    next_date = (current_dt + timedelta(days=1)).strftime("%Y-%m-%d")
    today = datetime.now().strftime("%Y-%m-%d")
    
    # Упрощаем callback данные для избежания превышения лимита
    if user_type == "teacher":
        # Для преподавателей используем user_id вместо полного имени
        callback_data_prev = f"tch:{user_id}:{prev_date}"
        callback_data_next = f"tch:{user_id}:{next_date}"
        callback_data_today = f"tch:{user_id}:{today}"
    else:
        # Для студентов
        callback_data_prev = f"std:{user_id}:{prev_date}"
        callback_data_next = f"std:{user_id}:{next_date}"
        callback_data_today = f"std:{user_id}:{today}"
    
    # Проверяем длину callback_data (должна быть <= 64 байта)
    max_length = 64
    for data in [callback_data_prev, callback_data_next, callback_data_today]:
        if len(data.encode('utf-8')) > max_length:
            print(f"⚠️ Предупреждение: callback_data превышает лимит: {data}")
    
    # Добавляем кнопки
    keyboard.add(
        InlineKeyboardButton("◀️ Пред. день", callback_data=callback_data_prev),
        InlineKeyboardButton("След. день ▶️", callback_data=callback_data_next)
    )
    
    # Добавляем кнопку "Сегодня", если текущая дата не сегодня
    if current_date != today:
        keyboard.add(InlineKeyboardButton("📅 Сегодня", callback_data=callback_data_today))
    
    return keyboard