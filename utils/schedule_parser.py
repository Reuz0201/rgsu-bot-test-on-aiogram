from datetime import datetime, timedelta
from .selenium_helper import setup_selenium_driver, parse_schedule_page
from .formatters import format_schedule_for_user
from config import schedule_cache, CACHE_DURATION

def get_schedule_from_url(url, title, specific_date=None):
    """Получает расписание с помощью Selenium и парсит данные с кэшированием"""
    cache_key = f"{url}_{specific_date}" if specific_date else url
    now = datetime.now()

    # Проверяем кэш
    if cache_key in schedule_cache:
        cached = schedule_cache[cache_key]
        if now - cached['timestamp'] < CACHE_DURATION:
            print(f"Используем кэш для {cache_key}")
            return cached['result']

    # Если нет в кэше или устарел, парсим заново
    driver = setup_selenium_driver()
    if not driver:
        return "❌ Ошибка при запуске браузера"

    try:
        print(f"Открываем URL: {url}")
        driver.get(url)

        # Ждем полной загрузки страницы
        from selenium.webdriver.support.ui import WebDriverWait
        WebDriverWait(driver, 2).until(
            lambda d: d.execute_script("return document.readyState") == "complete"
        )

        schedule_data = parse_schedule_page(driver)

        if not schedule_data:
            result = f"🎉 Пар нет! Идём пить пиvo! 🍺"
        else:
            result = format_schedule_for_user(schedule_data, title, specific_date)

        # Сохраняем в кэш
        schedule_cache[cache_key] = {'result': result, 'timestamp': now}
        print(f"Сохранили в кэш: {cache_key}")

        return result

    except Exception as e:
        print(f"Ошибка в get_schedule_from_url: {e}")
        return f"❌ Ошибка при получении расписания: {e}"
    finally:
        driver.quit()
