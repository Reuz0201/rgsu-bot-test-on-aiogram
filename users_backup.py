import re
import json
from datetime import datetime

def parse_users_to_json(text_data):
    users_dict = {}
    
    # Разбиваем текст на блоки пользователей
    user_blocks = re.split(r'─+\n', text_data)
    
    for block in user_blocks:
        if not block.strip():
            continue
            
        user_data = {}
        user_id = None
        
        # Парсим каждую строку блока
        for line in block.strip().split('\n'):
            line = line.strip()
            
            # ID
            if line.startswith('🆔 ID:'):
                user_id = re.search(r'🆔 ID: (\d+)', line).group(1)
            
            # Имя
            elif line.startswith('👤 Имя:'):
                name = re.search(r'👤 Имя: (.+)', line).group(1)
                user_data['Name'] = name
            
            # Юзернейм
            elif line.startswith('📱 Юзернейм:'):
                username_match = re.search(r'📱 Юзернейм: (.+)', line)
                if username_match:
                    username = username_match.group(1)
                    user_data['User'] = username if username != 'Не указан' else 'Не указан'
                else:
                    user_data['User'] = 'Не указан'
            
            # Группа
            elif line.startswith('🎓 Группа:'):
                group_match = re.search(r'🎓 Группа: (.+)', line)
                if group_match and group_match.group(1).strip():
                    user_data['Group'] = group_match.group(1)
                else:
                    user_data['Group'] = ''
            
            # Дата регистрации
            elif line.startswith('📅 Регистрация:'):
                date_match = re.search(r'📅 Регистрация: (\d{2}\.\d{2}\.\d{4} \d{2}:\d{2})', line)
                if date_match:
                    date_str = date_match.group(1)
                    # Преобразуем дату в ISO формат
                    reg_date = datetime.strptime(date_str, '%d.%m.%Y %H:%M')
                    user_data['RegistrationDate'] = reg_date.strftime('%Y-%m-%dT%H:%M:%S.000000')
        
        # Если нашли ID и данные пользователя, добавляем в словарь
        if user_id and user_data:
            # Добавляем обязательные поля
            user_data['UserType'] = 'student'
            user_data['TeacherName'] = ''
            # Используем RegistrationDate для LastActivity (как в примере)
            user_data['LastActivity'] = user_data['RegistrationDate']
            
            users_dict[user_id] = user_data
    
    return users_dict

# Ваши данные (вставьте весь текст между кавычками)
text_data = """
СЮДА ТЕКСТ
"""

# Преобразуем в JSON
users_json = parse_users_to_json(text_data)

# Сохраняем в файл
with open('users_database.json', 'w', encoding='utf-8') as f:
    json.dump(users_json, f, ensure_ascii=False, indent=2)

# Выводим результат
print(json.dumps(users_json, ensure_ascii=False, indent=2))
print(f"\nОбработано пользователей: {len(users_json)}")