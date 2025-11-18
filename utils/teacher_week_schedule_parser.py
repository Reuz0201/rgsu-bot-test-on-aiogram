import re
from datetime import datetime, timedelta
from config import schedule_cache, CACHE_DURATION
from .selenium_helper import setup_selenium_driver, extract_groups_from_teacher_element
from selenium.webdriver.common.by import By

def get_week_dates(week_offset=0):
    """
    Возвращает даты понедельника и субботы для недели, смещенной на week_offset недель.
    week_offset: 0 - текущая неделя, 1 - следующая неделя и т.д.
    """
    today = datetime.now()
    # Находим понедельник текущей недели (0 - понедельник, 6 - воскресенье)
    start_of_week = today - timedelta(days=today.weekday())
    # Смещаем на нужное количество недель
    start_of_week += timedelta(weeks=week_offset)
    end_of_week = start_of_week + timedelta(days=5)  # до субботы (включительно)
    
    return start_of_week.strftime("%Y-%m-%d"), end_of_week.strftime("%Y-%m-%d")

def get_week_dates_detailed(week_offset=0):
    """
    Возвращает словарь с датами для каждого дня недели в формате 'день месяц'
    """
    today = datetime.now()
    start_of_week = today - timedelta(days=today.weekday())
    start_of_week += timedelta(weeks=week_offset)
    
    # Словарь для преобразования номеров месяцев в русские названия
    months_ru = {
        1: "января", 2: "февраля", 3: "марта", 4: "апреля",
        5: "мая", 6: "июня", 7: "июля", 8: "августа",
        9: "сентября", 10: "октября", 11: "ноября", 12: "декабря"
    }
    
    week_dates = {}
    day_names = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']
    
    for i, day_name in enumerate(day_names):
        current_date = start_of_week + timedelta(days=i)
        # Форматируем дату в виде "3 ноября"
        day_number = current_date.day
        month_name = months_ru[current_date.month]
        date_str = f"{day_number} {month_name}"
        week_dates[day_name] = date_str
    
    return week_dates


def parse_teacher_week_schedule(driver):
    """Парсит данные расписания преподавателя на неделю со страницы"""
    from selenium.webdriver.support.ui import WebDriverWait
    from selenium.webdriver.support import expected_conditions as EC
    from selenium.common.exceptions import NoSuchElementException, TimeoutException

    schedule_data = {
        'Понедельник': [],
        'Вторник': [],
        'Среда': [],
        'Четверг': [],
        'Пятница': [],
        'Суббота': []
    }

    day_names = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота']

    try:
        # Ждем загрузки основного контейнера
        WebDriverWait(driver, 2).until(
            EC.presence_of_element_located((By.CLASS_NAME, "schedule-table__main"))
        )

        # Находим основной контейнер
        main_container = driver.find_element(By.CLASS_NAME, "schedule-table__main")

        # Находим все строки с парами (по времени)
        lesson_rows = main_container.find_elements(By.CLASS_NAME, "schedule-table__row")

        print(f"Найдено строк с парами: {len(lesson_rows)}")

        for row_index, row in enumerate(lesson_rows):
            try:
                # Время пары
                time_element = row.find_element(By.CLASS_NAME, "schedule-table__time")
                time_text = time_element.get_attribute('innerHTML')
                time_data = parse_time_data(time_text)

                # Находим контейнер с уроками для всех дней
                lessons_container = row.find_element(By.CLASS_NAME, "schedule-table__lessons")

                # Находим все обертки уроков (дни недели)
                lesson_wrappers = lessons_container.find_elements(By.CLASS_NAME, "schedule-table__lessons-wrapper")

                print(f"Для пары {row_index + 1} найдено дней: {len(lesson_wrappers)}")

                # Обрабатываем каждый день
                for day_index, wrapper in enumerate(lesson_wrappers):
                    if day_index >= len(day_names):
                        break

                    day_name = day_names[day_index]

                    try:
                        # Проверяем, есть ли занятия в этот день
                        no_lessons_text = wrapper.text.strip().lower()
                        if "занятий нет" in no_lessons_text:
                            # Создаем запись о том, что занятий нет
                            lesson_data = {
                                'name': 'Занятий нет',
                                'number': row_index + 1
                            }
                            lesson_data.update(time_data)
                            schedule_data[day_name].append(lesson_data)
                            print(f"Для {day_name} в {time_data.get('time', '')}: Занятий нет")
                            continue

                        # Парсим данные пары
                        lesson_data = parse_teacher_lesson_data(wrapper)
                        lesson_data.update(time_data)
                        lesson_data['number'] = row_index + 1  # Номер пары

                        schedule_data[day_name].append(lesson_data)
                        print(f"Добавлена пара для {day_name}: {lesson_data.get('name', 'Не указан')}")

                    except Exception as e:
                        print(f"Ошибка при парсинге дня {day_name} для пары {row_index + 1}: {e}")
                        continue

            except Exception as e:
                print(f"Ошибка при парсинге строки {row_index + 1}: {e}")
                continue

    except TimeoutException:
        print("Таймаут при загрузке расписания")
        return schedule_data
    except NoSuchElementException:
        print("Основной контейнер расписания не найден")
        return schedule_data
    except Exception as e:
        print(f"Общая ошибка при парсинге: {e}")
        return schedule_data

    return schedule_data

def parse_teacher_lesson_data(wrapper):
    """Парсит данные одного урока преподавателя из обертки"""
    from selenium.common.exceptions import NoSuchElementException

    lesson_data = {}

    try:
        # Название пары
        try:
            title_element = wrapper.find_element(By.CLASS_NAME, "schedule-lesson__title")
            lesson_data['name'] = title_element.text.strip()
        except NoSuchElementException:
            lesson_data['name'] = "Не указан"

        # Тип пары
        try:
            type_element = wrapper.find_element(By.CLASS_NAME, "schedule-lesson__type")
            lesson_data['type'] = type_element.text.strip()
        except NoSuchElementException:
            lesson_data['type'] = "Не указан"

        # Аудитория
        try:
            room_element = wrapper.find_element(By.CLASS_NAME, "schedule-lesson__room")
            room_text = room_element.text.strip()
            lesson_data['room'] = clean_room_number(room_text)
        except NoSuchElementException:
            lesson_data['room'] = "Не указан"

        # Группы (для преподавателя это важная информация)
        try:
            teacher_element = wrapper.find_element(By.CLASS_NAME, "schedule-lesson__teacher")
            teacher_html = teacher_element.get_attribute('innerHTML')
            # Используем улучшенную функцию для извлечения всех групп
            groups = extract_groups_from_teacher_element(teacher_element, teacher_html)
            lesson_data['groups'] = groups
        except NoSuchElementException:
            lesson_data['groups'] = []

    except Exception as e:
        print(f"Ошибка при парсинге данных урока преподавателя: {e}")

    return lesson_data


def parse_time_data(time_text):
    """Парсит данные времени из HTML текста"""
    time_data = {}
    
    # Очищаем текст от HTML тегов
    clean_text = re.sub('<[^<]+?>', '', time_text).strip()
    
    # Парсим время из HTML (может содержать <br>)
    if '<br>' in time_text:
        begin_time, end_time = time_text.split('<br>')
        time_data['begin_time'] = begin_time.strip()
        time_data['end_time'] = end_time.strip()
        time_data['time'] = f"{begin_time.strip()} - {end_time.strip()}"
    else:
        # Если нет <br>, пытаемся разделить по переносу строки
        time_parts = clean_text.split('\n')
        if len(time_parts) >= 2:
            time_data['begin_time'] = time_parts[0].strip()
            time_data['end_time'] = time_parts[1].strip()
            time_data['time'] = f"{time_parts[0].strip()} - {time_parts[1].strip()}"
        else:
            # Если не удалось разделить, используем как есть
            time_data['time'] = clean_text
            # Пытаемся извлечь время с помощью регулярных выражений
            time_pattern = r'(\d{1,2}:\d{2})'
            times = re.findall(time_pattern, clean_text)
            if len(times) >= 2:
                time_data['begin_time'] = times[0]
                time_data['end_time'] = times[1]
            else:
                time_data['begin_time'] = clean_text
                time_data['end_time'] = clean_text
    
    # Убедимся, что время в правильном формате
    for key in ['begin_time', 'end_time']:
        if key in time_data:
            # Проверяем формат времени (HH:MM)
            if not re.match(r'^\d{1,2}:\d{2}$', time_data[key]):
                # Если время в неправильном формате, пытаемся исправить
                time_match = re.search(r'(\d{1,2}:\d{2})', time_data[key])
                if time_match:
                    time_data[key] = time_match.group(1)
    
    return time_data

def clean_room_number(room_text):
    """Очищает номер кабинета от приставки 'ауд.' и лишних пробелов"""
    if not room_text or room_text == "Не указан":
        return "не указан"
    
    # Убираем приставку "ауд." (в разных вариантах написания)
    cleaned = re.sub(r'^ауд\.?\s*', '', room_text, flags=re.IGNORECASE)
    
    # Убираем лишние пробелы
    cleaned = cleaned.strip()
    
    # Если после очистки строка пустая, возвращаем "не указан"
    if not cleaned:
        return "не указаn"
    
    return cleaned

def looks_like_group_name(text):
    """Проверяет, похож ли текст на название группы"""
    if not text or len(text) < 3:
        return False
    
    # Игнорируем общие слова и ФИО
    ignore_words = ['преподаватель', 'teacher', 'лектор', 'ассистент', 'доцент', 'профессор']
    if any(word in text.lower() for word in ignore_words):
        return False
    
    # Проверяем паттерны названий групп РГСУ
    patterns = [
        # Паттерны типа "ИС-К-0-Д-2024-1"
        r'^[А-Я]{2,3}-[А-Я]-[0-9]-[А-Я]-[0-9]{4}-[0-9]$',
        # Паттерны типа "ИС-К-0-Д-2024-4-11"
        r'^[А-Я]{2,3}-[А-Я]-[0-9]-[А-Я]-[0-9]{4}-[0-9]-[0-9]{1,2}$',
        # Паттерны типа "ИС-К-0-Д-2024-7-11-АО"
        r'^[А-Я]{2,3}-[А-Я]-[0-9]-[А-Я]-[0-9]{4}-[0-9]-[0-9]{1,2}-[А-Я]{2}$',
        # Более общий паттерн для групп
        r'^[А-Я]{2,3}-[А-Я]-[0-9]-[А-Я]-[0-9]{4}'
    ]
    
    for pattern in patterns:
        if re.search(pattern, text):
            return True
    
    # Дополнительная проверка: содержит тире и цифры
    if '-' in text and any(char.isdigit() for char in text):
        # Проверяем, что это не просто случайный текст с тире
        parts = text.split('-')
        if len(parts) >= 5 and len(parts[0]) in [2, 3] and parts[0].isupper():
            return True
    
    return False

def format_teacher_week_schedule_for_bot(schedule_data, week_dates, teacher_name):
    """Форматирует расписание преподавателя на неделю для вывода в боте"""
    formatted_messages = []
    
    for day_name, lessons in schedule_data.items():
        # Получаем дату для этого дня
        date_str = week_dates.get(day_name, "")
        
        if not lessons:
            message = f"👨‍🏫 **Расписание {teacher_name}**\n📅 **{day_name}, {date_str}**\n\n🎉 Выходной! 🍺"
            formatted_messages.append(message)
            continue
        
        # Сортируем пары по номеру (времени)
        lessons.sort(key=lambda x: x['number'])
        
        # Проверяем, все ли пары в день - "Занятий нет"
        all_no_lessons = all(lesson.get('name') == "Занятий нет" for lesson in lessons)
        if all_no_lessons:
            message = f"👨‍🏫 **Расписание {teacher_name}**\n📅 **{day_name}, {date_str}**\n\n🎉 Выходной! 🍺"
            formatted_messages.append(message)
            continue
        
        # Находим индексы первой и последней реальной пары
        real_lessons_indices = [
            i for i, lesson in enumerate(lessons) 
            if lesson.get('name') != "Занятий нет"
        ]
        
        if not real_lessons_indices:
            message = f"👨‍🏫 **Расписание {teacher_name}**\n📅 **{day_name}, {date_str}**\n\n🎉 Выходной! 🍺"
            formatted_messages.append(message)
            continue
            
        first_real_index = min(real_lessons_indices)
        last_real_index = max(real_lessons_indices)
        
        # Форматируем заголовок
        message_lines = [f"👨‍🏫 **Расписание {teacher_name}**\n📅 **{day_name}, {date_str}**\n"]
        
        # Обрабатываем только пары от первой до последней реальной
        for i in range(first_real_index, last_real_index + 1):
            lesson = lessons[i]
            
            # Проверяем, является ли это сообщением "Занятий нет"
            if lesson.get('name') == "Занятий нет" or "занятий нет" in lesson.get('name', '').lower():
                message_lines.append(f"\n{lesson['number']} пара\n⏰ Время: {lesson['time']}\n🎉 Занятий нет! 🍺")
                message_lines.append("────────────────────")
                continue
            
            # Форматируем информацию о паре
            lesson_lines = [
                f"\n{lesson['number']} пара",
                f"⏰ Время: {lesson.get('time', 'Не указано')}",
                f"📚 Предмет: {lesson.get('name', 'Не указан')}",
                f"🎯 Тип: {lesson.get('type', 'Не указан')}"
            ]
            
            # Добавляем аудиторию только если она указана
            room = lesson.get('room', '')
            if room and room != "Не указан" and room != "не указан":
                lesson_lines.append(f"🚪 Аудитория: {room}")
            
            # Добавляем группы только если они есть (для преподавателя это важно)
            if lesson.get('groups'):
                groups_text = ', '.join(lesson['groups'])
                lesson_lines.append(f"👥 Группы: {groups_text}")
            
            # Добавляем разделитель
            lesson_lines.append("────────────────────")
            
            message_lines.extend(lesson_lines)
        
        formatted_messages.append("\n".join(message_lines))
    
    return formatted_messages

def get_teacher_week_schedule(teacher_name, week_offset=0):
    """
    Основная функция для получения расписания преподавателя на неделю
    teacher_name: ФИО преподавателя
    week_offset: 0 - текущая неделя, 1 - следующая неделя
    """
    cache_key = f"teacher_week_{teacher_name}_{week_offset}"
    now = datetime.now()

    # Проверяем кэш
    if cache_key in schedule_cache:
        cached = schedule_cache[cache_key]
        if now - cached['timestamp'] < CACHE_DURATION:
            print(f"Используем кэш для {cache_key}")
            return cached['result']

    start_date, end_date = get_week_dates(week_offset)
    week_dates = get_week_dates_detailed(week_offset)

    # Форматируем имя преподавателя для URL
    teacher_name_url = teacher_name.replace(' ', '+')
    url = f"https://rgsu.net/students/schedule/?period=week&dateStart={start_date}&dateEnd={end_date}&teacher={teacher_name_url}"

    driver = setup_selenium_driver()
    if not driver:
        return ["❌ Ошибка при запуске браузера"]

    try:
        print(f"Открываем URL: {url}")
        driver.get(url)

        schedule_data = parse_teacher_week_schedule(driver)
        formatted_messages = format_teacher_week_schedule_for_bot(schedule_data, week_dates, teacher_name)

        # Сохраняем в кэш
        schedule_cache[cache_key] = {'result': formatted_messages, 'timestamp': now}
        print(f"Сохранили в кэш: {cache_key}")

        return formatted_messages
    except Exception as e:
        print(f"Ошибка при получении расписания преподавателя на неделю: {e}")
        return [f"❌ Ошибка при получении расписания на неделю: {str(e)}"]
    finally:
        driver.quit()