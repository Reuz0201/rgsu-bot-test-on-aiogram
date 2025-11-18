from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import NoSuchElementException, TimeoutException
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import re

def setup_selenium_driver():
    """Настраивает и возвращает Selenium драйвер с оптимизациями для скорости"""
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--disable-extensions")
    chrome_options.add_argument("--disable-plugins")
    chrome_options.add_argument("--disable-images")  # Отключаем загрузку изображений
    chrome_options.add_argument("--disable-web-security")
    chrome_options.add_argument("--disable-features=VizDisplayCompositor")
    chrome_options.add_argument("--disable-background-timer-throttling")
    chrome_options.add_argument("--disable-backgrounding-occluded-windows")
    chrome_options.add_argument("--disable-renderer-backgrounding")
    chrome_options.add_argument("--no-first-run")
    chrome_options.add_argument("--disable-default-apps")
    chrome_options.add_argument("--disable-sync")
    chrome_options.add_argument("--disable-translate")
    chrome_options.add_argument("--hide-scrollbars")
    chrome_options.add_argument("--metrics-recording-only")
    chrome_options.add_argument("--mute-audio")
    chrome_options.add_argument("--no-default-browser-check")
    chrome_options.add_argument("--safebrowsing-disable-auto-update")
    chrome_options.add_argument("--disable-webgl")
    chrome_options.add_argument("--disable-accelerated-video-decode")
    chrome_options.add_argument("--disable-hang-monitor")
    chrome_options.add_argument("--disable-prompt-on-repost")
    chrome_options.add_argument("--force-color-profile=srgb")
    chrome_options.add_argument("--disable-component-extensions-with-background-pages")
    chrome_options.add_argument("--window-size=800,600")  # Уменьшаем размер окна для скорости
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")

    try:
        driver = webdriver.Chrome(options=chrome_options)
        return driver
    except Exception as e:
        print(f"Ошибка при настройке Selenium: {e}")
        return None

def parse_schedule_page(driver):
    """Парсит данные расписания со страницы по указанным классам"""
    import time
    start_time = time.time()
    schedule_data = []

    try:
        # Находим основной контейнер (без ожидания, так как страница уже загружена)
        main_container = driver.find_element(By.CLASS_NAME, "schedule-table__main")
        
        # Находим все строки с парами
        lesson_rows = main_container.find_elements(By.CLASS_NAME, "schedule-table__row")
        
        print(f"Найдено строк с парами: {len(lesson_rows)}")
        
        for row in lesson_rows:
            lesson_data = {}
            
            try:
                # Время пары - КРИТИЧЕСКИ ВАЖНОЕ ПОЛЕ
                time_element = row.find_element(By.CLASS_NAME, "schedule-table__time")
                time_text = time_element.get_attribute('innerHTML')
                
                # УЛУЧШЕННЫЙ ПАРСИНГ ВРЕМЕНИ
                lesson_data.update(parse_time_data(time_text))
                
                # Номер пары
                lesson_data['number'] = len(schedule_data) + 1

                # Название пары
                try:
                    title_element = row.find_element(By.CLASS_NAME, "schedule-lesson__title")
                    lesson_data['name'] = title_element.text.strip()
                except NoSuchElementException:
                    lesson_data['name'] = "Не указан"
                
                # Тип пары
                try:
                    type_element = row.find_element(By.CLASS_NAME, "schedule-lesson__type")
                    lesson_data['type'] = type_element.text.strip()
                except NoSuchElementException:
                    lesson_data['type'] = "Не указан"
                
                # Аудитория - ОДИН раз, без дублирования
                try:
                    room_element = row.find_element(By.CLASS_NAME, "schedule-lesson__room")
                    room_text = room_element.text.strip()
                    # Очищаем номер кабинета от приставки "ауд."
                    lesson_data['room'] = clean_room_number(room_text)
                except NoSuchElementException:
                    lesson_data['room'] = "Не указан"
                
                # Преподаватель и группы - УЛУЧШЕННЫЙ ПАРСИНГ
                try:
                    teacher_element = row.find_element(By.CLASS_NAME, "schedule-lesson__teacher")
                    
                    # Получаем весь HTML содержимое для анализа
                    teacher_html = teacher_element.get_attribute('innerHTML')
                    
                    # Разные стратегии извлечения данных
                    groups = extract_groups_from_teacher_element(teacher_element, teacher_html)
                    
                    # Извлекаем преподавателя (первая строка или основной текст)
                    teacher_text = teacher_element.text.strip()
                    lines = [line.strip() for line in teacher_text.split('\n') if line.strip()]
                    
                    if lines:
                        lesson_data['teacher'] = lines[0]
                    else:
                        lesson_data['teacher'] = "Не указан"
                        
                    lesson_data['groups'] = groups
                        
                except NoSuchElementException:
                    lesson_data['teacher'] = "Не указан"
                    lesson_data['groups'] = []
                
                schedule_data.append(lesson_data)

            except Exception as e:
                print(f"Ошибка при парсинге строки: {e}")
                continue
                
    except TimeoutException:
        print("Таймаут при загрузке расписания")
        return []
    except NoSuchElementException:
        print("Основной контейнер расписания не найден")
        return []
    except Exception as e:
        print(f"Общая ошибка при парсинге: {e}")
        return []

    end_time = time.time()
    print(f"Парсинг завершен за {end_time - start_time:.2f} секунд")

    return schedule_data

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
        return "не указан"
    
    return cleaned

def extract_groups_from_teacher_element(teacher_element, teacher_html):
    """Извлекает список групп из элемента преподавателя разными способами"""
    groups = []
    
    # Способ 1: Ищем элементы с группами внутри teacher_element
    try:
        # Ищем span, div или другие элементы, которые могут содержать группы
        group_elements = teacher_element.find_elements(By.TAG_NAME, "span")
        group_elements.extend(teacher_element.find_elements(By.TAG_NAME, "div"))
        group_elements.extend(teacher_element.find_elements(By.TAG_NAME, "a"))
        
        for element in group_elements:
            text = element.text.strip()
            # Проверяем, похоже ли на номер группы (содержит тире, цифры, буквы)
            if looks_like_group_name(text):
                groups.append(text)
    except:
        pass
    
    # Если не нашли через элементы, пробуем другие способы
    if not groups:
        # Способ 2: Разбиваем текст по переносам строк и фильтруем
        teacher_text = teacher_element.text.strip()
        lines = [line.strip() for line in teacher_text.split('\n') if line.strip()]
        
        for line in lines:
            if looks_like_group_name(line) and line not in groups:
                groups.append(line)
    
    # Способ 3: Анализируем HTML на наличие специфичных паттернов
    if not groups and "schedule-lesson__group" in teacher_html:
        try:
            # Если есть специальный класс для групп
            group_elements = teacher_element.find_elements(By.CLASS_NAME, "schedule-lesson__group")
            for element in group_elements:
                text = element.text.strip()
                if text and text not in groups:
                    groups.append(text)
        except:
            pass
    
    return groups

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
        r'[А-Я]{2,3}-[А-Я]-[0-9]-[А-Я]-[0-9]{4}-[0-9]',
        # Паттерны типа "ИС-К-0-Д-2024-4-11"
        r'[А-Я]{2,3}-[А-Я]-[0-9]-[А-Я]-[0-9]{4}-[0-9]-[0-9]{1,2}',
        # Паттерны типа "ИС-К-0-Д-2024-7-11-АО"
        r'[А-Я]{2,3}-[А-Я]-[0-9]-[А-Я]-[0-9]{4}-[0-9]-[0-9]{1,2}-[А-Я]{2}',
        # Более общий паттерн для групп
        r'[А-Я]{2,3}-[А-Я]-[0-9]-[А-Я]-[0-9]{4}'
    ]
    
    for pattern in patterns:
        if re.search(pattern, text):
            return True
    
    # Дополнительная проверка: содержит тире и цифры
    if '-' in text and any(char.isdigit() for char in text):
        return True
    
    return False