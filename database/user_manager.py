import json
import os
from datetime import datetime

def load_users():
    """Загружает пользователей из JSON файла"""
    try:
        if os.path.exists("All sources/users.json"):
            with open("All sources/users.json", "r", encoding="utf-8") as f:
                return json.load(f)
        return {}
    except Exception as e:
        print(f"Ошибка при загрузке пользователей: {e}")
        return {}

def save_users(users):
    """Сохраняет пользователей в JSON файл"""
    try:
        os.makedirs("All sources", exist_ok=True)
        with open("All sources/users.json", "w", encoding="utf-8") as f:
            json.dump(users, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Ошибка при сохранении пользователей: {e}")

def update_user_data(user_id, first_name, last_name, username, user_type=None, group=None, teacher_name=None):
    """Обновляет или создает данные пользователя"""
    users = load_users()
    user_id_str = str(user_id)
    
    full_name = f"{first_name or ''} {last_name or ''}".strip()
    
    if user_id_str not in users:
        users[user_id_str] = {
            "Name": full_name,
            "User": f"@{username}" if username else "Не указан",
            "UserType": user_type or "student",  # По умолчанию студент
            "Group": group or "",
            "TeacherName": teacher_name or "",
            "RegistrationDate": datetime.now().isoformat(),
            "LastActivity": datetime.now().isoformat()
        }
    else:
        users[user_id_str]["Name"] = full_name
        users[user_id_str]["User"] = f"@{username}" if username else users[user_id_str].get("User", "Не указан")
        users[user_id_str]["LastActivity"] = datetime.now().isoformat()
        
        # Обновляем тип пользователя, если передан
        if user_type is not None:
            users[user_id_str]["UserType"] = user_type
            
        # Обновляем группу, если передана
        if group is not None:
            users[user_id_str]["Group"] = group
            
        # Обновляем ФИО преподавателя, если передано
        if teacher_name is not None:
            users[user_id_str]["TeacherName"] = teacher_name
    
    save_users(users)

def update_user_group(user_id, group_name):
    """Обновляет только группу пользователя"""
    users = load_users()
    user_id_str = str(user_id)
    
    if user_id_str in users:
        users[user_id_str]["Group"] = group_name
        users[user_id_str]["LastActivity"] = datetime.now().isoformat()
        save_users(users)

def update_teacher_name(user_id, teacher_name):
    """Обновляет только ФИО преподавателя"""
    users = load_users()
    user_id_str = str(user_id)
    
    if user_id_str in users:
        users[user_id_str]["TeacherName"] = teacher_name
        users[user_id_str]["LastActivity"] = datetime.now().isoformat()
        save_users(users)

def get_all_users():
    """Возвращает всех пользователей"""
    return load_users()

def get_user_info(user_id):
    """Возвращает информацию о конкретном пользователе"""
    users = load_users()
    return users.get(str(user_id))

def get_user_type(user_id):
    """Возвращает тип пользователя"""
    user_info = get_user_info(user_id)
    return user_info.get("UserType", "student") if user_info else "student"

def load_groups_data():
    """Загружает данные о группах из JSON файла"""
    try:
        with open("All Sources/groups_data.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Ошибка при загрузке данных групп: {e}")
        return {}

def find_group_id(group_name):
    """Находит ID группы по её названию"""
    groups_data = load_groups_data()
    for group_id, name in groups_data.items():
        if name == group_name:
            return group_id
    return None

def get_schedule_url(user_id, date=None):
    """Генерирует URL расписания для пользователя (студента)"""
    user_info = get_user_info(user_id)
    if not user_info:
        return None, "❌ Ваши данные не найдены. Нажмите /start"
    
    group_name = user_info.get("Group", "")
    if not group_name:
        return None, "❌ У вас не указана группа. Нажмите '📌 Указать группу'"
    
    group_id = find_group_id(group_name)
    if not group_id:
        return None, f"❌ Группа '{group_name}' не найдена в базе данных"
    
    # Используем переданную дату или сегодняшнюю
    if date is None:
        date = datetime.now().strftime("%Y-%m-%d")
    
    # Формируем URL
    url = f"https://rgsu.net/students/schedule/?period=day&dateStart={date}&group={group_id}"
    return url, None

def switch_user_type(user_id):
    """Меняет тип пользователя на противоположный и возвращает новый тип"""
    users = load_users()
    user_id_str = str(user_id)
    
    if user_id_str not in users:
        return None
    
    current_type = users[user_id_str].get("UserType", "student")
    new_type = "teacher" if current_type == "student" else "student"
    
    users[user_id_str]["UserType"] = new_type
    users[user_id_str]["LastActivity"] = datetime.now().isoformat()
    
    # Очищаем специфичные данные при смене типа
    if new_type == "student":
        users[user_id_str]["TeacherName"] = ""
    else:
        users[user_id_str]["Group"] = ""
    
    save_users(users)
    return new_type

def change_user_type(user_id, new_user_type):
    """Меняет тип пользователя"""
    users = load_users()
    user_id_str = str(user_id)
    
    if user_id_str in users:
        users[user_id_str]["UserType"] = new_user_type
        users[user_id_str]["LastActivity"] = datetime.now().isoformat()
        save_users(users)
        return True
    return False