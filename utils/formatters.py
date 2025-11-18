from datetime import datetime

def format_date(date_string):
    """Форматирует дату из ISO формата в читаемый вид"""
    try:
        if date_string and date_string != "Неизвестно":
            dt = datetime.fromisoformat(date_string.replace('Z', '+00:00'))
            return dt.strftime("%d.%m.%Y %H:%M")
        return "Не указана"
    except:
        return "Не указана"

def format_broadcast_message(text):
    return (
        "📢 *Уведомление от разработчиков*\n\n"
        f"💬 {text}\n\n"
    )

def format_schedule_for_user(schedule_data, title, specific_date=None):
    """Форматирует расписание для отправки пользователю"""
    if not schedule_data:
        date_display = format_display_date(specific_date) if specific_date else "сегодня"
        return f"🎉 На {date_display} пар нет! Отдыхайте!"
    
    # Используем переданную дату или текущую
    if specific_date:
        display_date = datetime.strptime(specific_date, "%Y-%m-%d").strftime("%d.%m.%Y")
    else:
        display_date = datetime.now().strftime("%d.%m.%Y")
    
    message = f"📅 **Расписание {title} на {display_date}:**\n\n"
    
    for lesson in schedule_data:
        message += f"**{lesson['number']} пара**\n"
        message += f"⏰ **Время:** {lesson.get('time', 'Не указано')}\n"
        message += f"📚 **Предмет:** {lesson.get('name', 'Не указан')}\n"
        message += f"🎯 **Тип:** {lesson.get('type', 'Не указан')}\n"
        message += f"🚪 **Аудитория:** {lesson.get('room', 'Не указан')}\n"
        
        # Для преподавателя показываем группы
        if "преподавателя" in title.lower():
            groups = lesson.get('groups', [])
            if groups:
                groups_text = ', '.join(groups)
                message += f"👥 **Группы:** {groups_text}\n"
            else:
                message += f"👥 **Группы:** Не указаны\n"
        else:
            # Для студента показываем преподавателя
            message += f"👨‍🏫 **Преподаватель:** {lesson.get('teacher', 'Не указан')}\n"
        
        message += "────────────────────\n\n"
    
    return message

def format_display_date(date_string):
    """Форматирует дату для отображения"""
    if date_string:
        try:
            dt = datetime.strptime(date_string, "%Y-%m-%d")
            return dt.strftime("%d.%m.%Y")
        except:
            return "сегодня"
    return "сегодня"