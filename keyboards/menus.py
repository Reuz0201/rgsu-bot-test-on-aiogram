from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder

def user_type_keyboard():
    """Клавиатура для выбора типа пользователя"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="🎓 Я студент"))
    builder.add(KeyboardButton(text="👨‍🏫 Я преподаватель"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)

def main_menu(user_type="student"):
    """Главное меню в зависимости от типа пользователя"""
    builder = ReplyKeyboardBuilder()

    if user_type == "teacher":
        # Меню для преподавателя
        builder.add(KeyboardButton(text="📅 Расписание"))
        builder.add(KeyboardButton(text="📅 Недельное расписание"))
        builder.add(KeyboardButton(text="⚙️ Настройки"))
        builder.add(KeyboardButton(text="⌛ Бот ещё в бета-тесте"))
    else:
        # Меню для студента (по умолчанию)
        builder.add(KeyboardButton(text="📅 Расписание"))
        builder.add(KeyboardButton(text="📅 Недельное расписание"))
        builder.add(KeyboardButton(text="👨‍🏫 Где сейчас преподаватель"))
        builder.add(KeyboardButton(text="⚙️ Настройки"))
        builder.add(KeyboardButton(text="⌛ Бот ещё в бета-тесте"))

    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)

def schedule_date_menu():
    """Меню выбора даты для расписания"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="📅 Сегодня"))
    builder.add(KeyboardButton(text="📅 Завтра"))
    builder.add(KeyboardButton(text="📅 Указать дату"))
    builder.add(KeyboardButton(text="↩️ Назад"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)

def express_functions_menu():
    """Меню экспресс-функций"""
    builder = ReplyKeyboardBuilder()
    # Пока пустое, можно добавить другие функции позже
    builder.add(KeyboardButton(text="↩️ Назад"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)

def week_schedule_menu():
    """Меню выбора недели"""
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="📅 Текущая неделя"))
    builder.add(KeyboardButton(text="📅 Следующая неделя"))
    builder.add(KeyboardButton(text="↩️ Назад"))
    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)

def settings_menu(user_type="student"):
    """Меню настроек в зависимости от типа пользователя"""
    builder = ReplyKeyboardBuilder()

    if user_type == "teacher":
        builder.add(KeyboardButton(text="❓ Связь с разработчиком"))
        builder.add(KeyboardButton(text="📌 Указать ФИО"))
        builder.add(KeyboardButton(text="🔃 Поменять студент/преподаватель"))
        builder.add(KeyboardButton(text="↩️ Назад"))
    else:
        builder.add(KeyboardButton(text="❓ Связь с разработчиком"))
        builder.add(KeyboardButton(text="📌 Указать группу"))
        builder.add(KeyboardButton(text="🔃 Поменять студент/преподаватель"))
        builder.add(KeyboardButton(text="↩️ Назад"))

    builder.adjust(1)
    return builder.as_markup(resize_keyboard=True)


def confirm_keyboard():
    builder = ReplyKeyboardBuilder()
    builder.add(KeyboardButton(text="✅ Да"), KeyboardButton(text="❌ Нет"))
    builder.adjust(2)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)