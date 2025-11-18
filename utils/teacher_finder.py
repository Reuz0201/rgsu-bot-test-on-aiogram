from datetime import datetime, timedelta
from .selenium_helper import setup_selenium_driver, parse_schedule_page

def get_teacher_current_location(teacher_name):
    """Определяет текущее местоположение преподавателя с учётом перемен"""
    driver = setup_selenium_driver()
    if not driver:
        return "❌ Ошибка при запуске браузера"
    
    try:
        # Получаем сегодняшнюю дату
        today = datetime.now().strftime("%Y-%m-%d")
        
        # Форматируем ФИО для URL
        teacher_name_url = teacher_name.replace(' ', '+')
        
        # Формируем URL для расписания преподавателя
        url = f"https://rgsu.net/students/schedule/?period=day&dateStart={today}&teacher={teacher_name_url}"
        
        print(f"Открываем URL: {url}")
        driver.get(url)
        
        # Парсим расписание
        schedule_data = parse_schedule_page(driver)
        
        if not schedule_data:
            return f"📭 Преподаватель {teacher_name} по расписанию не в колледже"
        
        # Получаем текущее время
        now = datetime.now()
        current_time = now.time()
        
        # Ищем текущую, предыдущую и следующую пары
        current_lesson = None
        previous_lesson = None
        next_lesson = None
        
        for i, lesson in enumerate(schedule_data):
            lesson_time = lesson.get('time', '')
            if ' - ' in lesson_time:
                start_str, end_str = lesson_time.split(' - ')
                start_time = datetime.strptime(start_str, "%H:%M").time()
                end_time = datetime.strptime(end_str, "%H:%M").time()
                
                # Проверяем, идет ли сейчас эта пара
                if start_time <= current_time <= end_time:
                    current_lesson = lesson
                    break
                
                # Запоминаем предыдущую пару (которая уже закончилась)
                if end_time < current_time:
                    previous_lesson = lesson
                
                # Запоминаем следующую пару (которая еще не началась)
                if start_time > current_time:
                    next_lesson = lesson
                    # Прерываем цикл, так как нашли следующую пару
                    break
        
        # Обрабатываем разные сценарии
        if current_lesson:
            # Сейчас идет пара
            room = current_lesson.get('room', 'неизвестном')
            return f"📌 Сейчас {teacher_name} находится в {room} кабинете (идет пара)"
        
        elif previous_lesson and next_lesson:
            # Перемена между парами
            prev_room = previous_lesson.get('room', 'неизвестном')
            next_room = next_lesson.get('room', 'неизвестном')
            
            if prev_room == next_room:
                # Кабинеты одинаковые
                return f"🔄 Сейчас перемена. {teacher_name} находится в {prev_room} кабинете (следующая пара тоже здесь)"
            else:
                # Кабинеты разные
                return f"🔄 Сейчас перемена. {teacher_name} был в {prev_room} кабинете, следующая пара в {next_room} кабинете"
        
        elif previous_lesson and not next_lesson:
            # Последняя пара уже прошла
            prev_room = previous_lesson.get('room', 'неизвестном')
            return f"🏁 Пары закончились. {teacher_name} был в {prev_room} кабинете (последняя пара)"
        
        elif not previous_lesson and next_lesson:
            # Пары еще не начались
            next_room = next_lesson.get('room', 'неизвестном')
            next_time = next_lesson.get('time', '').split(' - ')[0]
            return f"⏰ Пары еще не начались. {teacher_name} будет проводить первую пару в {next_room} кабинете в {next_time}"
        
        else:
            # Нет пар вообще
            return f"📭 Преподаватель {teacher_name} по расписанию не в колледже"
        
    except Exception as e:
        print(f"Ошибка в get_teacher_current_location: {e}")
        return f"❌ Ошибка при поиске преподавателя: {e}"
    finally:
        driver.quit()

def format_time_display(time_str):
    """Форматирует время для красивого отображения"""
    try:
        if ':' in time_str:
            hours, minutes = time_str.split(':')
            return f"{hours}:{minutes}"
        return time_str
    except:
        return time_str