from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
import time
import os
import json
from tqdm import tqdm
import concurrent.futures
from threading import Lock

# Глобальные переменные для многопоточности
file_lock = Lock()
progress_lock = Lock()

# Конфигурация
START_GROUP = 1
END_GROUP = 20000
DEFAULT_THREADS = 4
DATA_FILE = "groups_data.json"

def load_existing_groups(filename=DATA_FILE):
    """Загружает уже найденные группы из файла"""
    try:
        if os.path.exists(filename):
            with open(filename, 'r', encoding='utf-8') as file:
                return json.load(file)
        return {}
    except Exception as e:
        print(f"Ошибка при загрузке файла: {e}")
        return {}

def save_single_group(group_id, group_name, filename=DATA_FILE):
    """Сохраняет одну группу в JSON файл (потокобезопасно)"""
    try:
        with file_lock:
            # Читаем существующие данные
            existing_data = load_existing_groups(filename)
            
            # Добавляем новую группу
            existing_data[str(group_id)] = group_name
            
            # Сохраняем обратно
            with open(filename, 'w', encoding='utf-8') as file:
                json.dump(existing_data, file, ensure_ascii=False, indent=2)
            
            return True
    except Exception as e:
        print(f"Ошибка при сохранении группы {group_id}: {e}")
        return False

def get_group_name(group_id):
    """Получает название группы по ID"""
    url = f"https://rgsu.net/students/schedule/?period=day&dateStart=2025-11-01&group={group_id}"
    
    # Настройки для Chrome
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--disable-gpu')
    
    driver = None
    try:
        driver = webdriver.Chrome(options=chrome_options)
        driver.get(url)
        time.sleep(1)
        
        input_element = driver.find_element(By.CSS_SELECTOR, 'input.input.input--cropped.search-input__input')
        group_name = input_element.get_attribute('value')
        
        return group_name
        
    except Exception as e:
        return None
    finally:
        if driver:
            driver.quit()

def split_range(start, end, num_parts):
    """Разделяет диапазон на части для многопоточности"""
    total = end - start + 1
    part_size = total // num_parts
    ranges = []
    
    for i in range(num_parts):
        part_start = start + i * part_size
        if i == num_parts - 1:
            part_end = end
        else:
            part_end = part_start + part_size - 1
        ranges.append((part_start, part_end))
    
    return ranges

def process_single_group(group_id):
    """Обрабатывает одну группу и возвращает результат"""
    group_name = get_group_name(group_id)
    
    if group_name:
        save_single_group(group_id, group_name)
        with progress_lock:
            print(f"✓ Группа {group_id} найдена: {group_name}")
        return (group_id, group_name, "found")
    
    return (group_id, None, "not_found")

def process_range(start, end, thread_name):
    """Обрабатывает диапазон групп в одном потоке"""
    found_in_thread = 0
    for group_id in range(start, end + 1):
        result = process_single_group(group_id)
        if result[2] == "found":
            found_in_thread += 1
        time.sleep(0.3)
    
    print(f"Поток {thread_name} завершил. Найдено групп: {found_in_thread}")
    return found_in_thread

def parse_all_groups():
    """Опция 1: Парсинг всех групп"""
    print("\n" + "="*50)
    print("РЕЖИМ: ПАРСИНГ ВСЕХ ГРУПП")
    print("="*50)
    
    num_threads = int(input(f"Количество потоков (по умолчанию {DEFAULT_THREADS}): ") or DEFAULT_THREADS)
    
    print(f"\nНачинаем парсинг групп с {START_GROUP} по {END_GROUP}")
    print(f"Количество потоков: {num_threads}")
    print("Данные сохраняются в реальном времени...\n")
    
    # Загружаем существующие данные чтобы не перезаписывать
    existing_groups = load_existing_groups()
    print(f"Уже найдено групп: {len(existing_groups)}")
    
    ranges = split_range(START_GROUP, END_GROUP, num_threads)
    total_found = 0
    start_time = time.time()
    
    with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
        future_to_range = {
            executor.submit(process_range, start, end, f"Thread-{i+1}"): (start, end, f"Thread-{i+1}")
            for i, (start, end) in enumerate(ranges)
        }
        
        for future in concurrent.futures.as_completed(future_to_range):
            start, end, thread_name = future_to_range[future]
            try:
                found = future.result()
                total_found += found
            except Exception as e:
                print(f"Поток {thread_name} завершился с ошибкой: {e}")
    
    end_time = time.time()
    total_time = end_time - start_time
    
    # Итоговая статистика
    final_data = load_existing_groups()
    print(f"\n{'='*50}")
    print("ПАРСИНГ ЗАВЕРШЕН!")
    print(f"{'='*50}")
    print(f"Всего групп в базе: {len(final_data)}")
    print(f"Время выполнения: {total_time:.2f} секунд")
    print(f"Файл: {os.path.abspath(DATA_FILE)}")

def find_missing_groups():
    """Опция 2: Поиск пропущенных групп"""
    print("\n" + "="*50)
    print("РЕЖИМ: ПРОВЕРКА ПРОПУЩЕННЫХ ГРУПП")
    print("="*50)
    
    existing_groups = load_existing_groups()
    
    if not existing_groups:
        print("Файл с данными не найден! Сначала запустите парсинг.")
        return
    
    print(f"Загружено групп из файла: {len(existing_groups)}")
    
    # Находим пропущенные группы
    missing_groups = []
    for group_id in range(START_GROUP, END_GROUP + 1):
        if str(group_id) not in existing_groups:
            missing_groups.append(group_id)
    
    print(f"Пропущенных групп найдено: {len(missing_groups)}")
    
    if not missing_groups:
        print("Поздравляем! Все группы уже проверены!")
        return
    
    # Показываем статистику
    print(f"Диапазон: {START_GROUP}-{END_GROUP}")
    print(f"Всего групп в диапазоне: {END_GROUP - START_GROUP + 1}")
    print(f"Найдено групп: {len(existing_groups)}")
    print(f"Пропущено групп: {len(missing_groups)}")
    print(f"Процент покрытия: {(len(existing_groups)/(END_GROUP - START_GROUP + 1))*100:.1f}%")
    
    # Показываем первые 10 пропущенных ID
    print(f"\nПервые 10 пропущенных ID: {missing_groups[:10]}")
    
    response = input("\nНачать проверку пропущенных групп? (y/n): ")
    if response.lower() != 'y':
        print("Отменено пользователем")
        return
    
    num_threads = int(input(f"Количество потоков (по умолчанию {DEFAULT_THREADS}): ") or DEFAULT_THREADS)
    
    print(f"\nНачинаем проверку {len(missing_groups)} пропущенных групп...")
    start_time = time.time()
    found_count = 0
    
    # Разделяем пропущенные группы на батчи
    batch_size = len(missing_groups) // num_threads
    batches = []
    for i in range(num_threads):
        start_idx = i * batch_size
        end_idx = start_idx + batch_size if i < num_threads - 1 else len(missing_groups)
        batches.append(missing_groups[start_idx:end_idx])
    
    def process_batch(batch, thread_name):
        local_found = 0
        for group_id in batch:
            result = process_single_group(group_id)
            if result[2] == "found":
                local_found += 1
            time.sleep(0.3)
        print(f"Поток {thread_name} завершил. Найдено: {local_found}")
        return local_found
    
    # Многопоточная обработка
    with concurrent.futures.ThreadPoolExecutor(max_workers=num_threads) as executor:
        futures = []
        for i, batch in enumerate(batches):
            if batch:
                future = executor.submit(process_batch, batch, f"Thread-{i+1}")
                futures.append(future)
        
        for future in concurrent.futures.as_completed(futures):
            try:
                found = future.result()
                found_count += found
            except Exception as e:
                print(f"Ошибка в потоке: {e}")
    
    end_time = time.time()
    total_time = end_time - start_time
    
    # Итоги
    updated_data = load_existing_groups()
    print(f"\n{'='*50}")
    print("ПРОВЕРКА ЗАВЕРШЕНА!")
    print(f"{'='*50}")
    print(f"Проверено групп: {len(missing_groups)}")
    print(f"Найдено новых групп: {found_count}")
    print(f"Всего групп в базе: {len(updated_data)}")
    print(f"Время выполнения: {total_time:.2f} секунд")
    print(f"Процент покрытия: {(len(updated_data)/(END_GROUP - START_GROUP + 1))*100:.1f}%")

def show_statistics():
    """Опция 3: Показать статистику"""
    print("\n" + "="*50)
    print("СТАТИСТИКА")
    print("="*50)
    
    existing_groups = load_existing_groups()
    
    if not existing_groups:
        print("Данные не найдены!")
        return
    
    total_in_range = END_GROUP - START_GROUP + 1
    found_count = len(existing_groups)
    missing_count = total_in_range - found_count
    coverage_percent = (found_count / total_in_range) * 100
    
    print(f"Диапазон групп: {START_GROUP} - {END_GROUP}")
    print(f"Всего групп в диапазоне: {total_in_range}")
    print(f"Найдено групп: {found_count}")
    print(f"Пропущено групп: {missing_count}")
    print(f"Процент покрытия: {coverage_percent:.1f}%")
    
    # Примеры найденных групп
    print(f"\nПримеры найденных групп:")
    for i, (group_id, group_name) in enumerate(list(existing_groups.items())[:5]):
        print(f"  {group_id}: {group_name}")
    
    print(f"\nФайл данных: {os.path.abspath(DATA_FILE)}")

def main_menu():
    """Главное меню"""
    while True:
        print("\n" + "="*50)
        print("ПАРСЕР ГРУПП РГСУ")
        print("="*50)
        print("1. Парсинг всех групп")
        print("2. Проверка пропущенных групп")
        print("3. Статистика")
        print("4. Выход")
        print("="*50)
        
        choice = input("Выберите опцию (1-4): ").strip()
        
        if choice == '1':
            parse_all_groups()
        elif choice == '2':
            find_missing_groups()
        elif choice == '3':
            show_statistics()
        elif choice == '4':
            print("Выход из программы...")
            break
        else:
            print("Неверный выбор! Попробуйте снова.")
        
        input("\nНажмите Enter для продолжения...")

if __name__ == "__main__":
    main_menu()