import asyncio
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from config import BOT_TOKEN

# Импортируем обработчики
from handlers.admin_handlers import setup_admin_handlers
from handlers.user_handlers import setup_user_handlers
from handlers.broadcast_handlers import setup_broadcast_handlers
from handlers.schedule_handlers import setup_schedule_handlers
from handlers.teacher_handlers import setup_teacher_handlers
from handlers.teacher_schedule_user import setup_teacher_schedule_handlers
from handlers.week_schedule_handlers import setup_week_schedule_handlers
from handlers.teacher_week_schedule_handlers import setup_teacher_week_schedule_handlers

async def main():
    # Создаем экземпляр бота
    bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()

    # Настраиваем обработчики расписания
    handle_schedule_func = setup_schedule_handlers(dp)
    handle_teacher_schedule_func = setup_teacher_schedule_handlers(dp)

    # Настраиваем все обработчики в правильном порядке
    # setup_broadcast_handlers(dp)
    # setup_admin_handlers(dp)
    # setup_teacher_handlers(dp)
    # setup_week_schedule_handlers(dp)
    # setup_teacher_week_schedule_handlers(dp)

    # Передаем обе функции расписания в user_handlers
    setup_user_handlers(dp, bot, handle_schedule_func, handle_teacher_schedule_func)

    print("Бот запущен...")
    await dp.start_polling(bot, skip_updates=True)

if __name__ == "__main__":
    asyncio.run(main())