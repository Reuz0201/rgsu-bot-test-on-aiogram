from datetime import datetime, timedelta
import time
from aiogram import types
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardRemove
from database.user_manager import update_user_data, update_user_group, update_teacher_name, get_user_type, get_user_info, switch_user_type
from keyboards.menus import main_menu, user_type_keyboard, settings_menu, schedule_date_menu, week_schedule_menu
from config import ADMIN_ID
from utils.teacher_finder import get_teacher_current_location
from utils.week_schedule_parser import get_week_schedule
from utils.teacher_week_schedule_parser import get_teacher_week_schedule
from database.user_manager import find_group_id

class UserStates(StatesGroup):
    waiting_for_group = State()
    waiting_for_teacher_name = State()
    waiting_for_date = State()
    waiting_for_teacher_location = State()
    waiting_for_contact = State()
    waiting_for_custom_date = State()

def setup_user_handlers(dp, bot, handle_schedule_func, handle_teacher_schedule_func):
    """Регистрирует обработчики команд пользователей"""

    @dp.message(Command("start"))
    async def start(message: types.Message):
        user_id = message.from_user.id
        first_name = message.from_user.first_name
        last_name = message.from_user.last_name
        username = message.from_user.username

        # Сначала создаем пользователя без типа
        update_user_data(user_id, first_name, last_name, username)

        # Спрашиваем тип пользователя
        await message.answer("Добро пожаловать! Выберите ваш статус:", reply_markup=user_type_keyboard())

    @dp.message(lambda message: message.text in ["🎓 Я студент", "👨‍🏫 Я преподаватель"])
    async def handle_user_type(message: types.Message):
        user_id = message.from_user.id
        first_name = message.from_user.first_name
        last_name = message.from_user.last_name
        username = message.from_user.username

        if message.text == "🎓 Я студент":
            user_type = "student"
            update_user_data(user_id, first_name, last_name, username, user_type)
            await message.answer("🎓 Отлично! Теперь вы студент. Используйте меню для навигации.", reply_markup=main_menu(user_type))

        elif message.text == "👨‍🏫 Я преподаватель":
            user_type = "teacher"
            update_user_data(user_id, first_name, last_name, username, user_type)
            await message.answer("👨‍🏫 Отлично! Теперь вы преподаватель. Используйте меню для навигации.", reply_markup=main_menu(user_type))

    @dp.message(lambda message: message.text == "📌 Указать группу" and get_user_type(message.from_user.id) == "student")
    async def set_group_handler(message: types.Message):
        await message.answer("📝 Введите название вашей группы (например: ИС-К-0-Д-2024-1):")
        await UserStates.waiting_for_group.set()

    @dp.message(StateFilter(UserStates.waiting_for_group))
    async def save_group(message: types.Message, state: FSMContext):
        group_name = message.text.strip()

        if not group_name:
            await message.answer("❌ Название группы не может быть пустым.")
            return

        user_id = message.from_user.id
        user_info = get_user_info(user_id)
        if user_info:
            update_user_data(user_id, user_info.get('FirstName'), user_info.get('LastName'), user_info.get('Username'), group=group_name)
        await message.answer(f"✅ Ваша группа '{group_name}' сохранена.", reply_markup=main_menu("student"))
        await state.finish()

    @dp.message(lambda message: message.text == "📌 Указать ФИО" and get_user_type(message.from_user.id) == "teacher")
    async def set_teacher_name_handler(message: types.Message):
        await message.answer("📝 Введите ваше ФИО (например: Иванов Иван Иванович):")
        await UserStates.waiting_for_teacher_name.set()

    @dp.message(StateFilter(UserStates.waiting_for_teacher_name))
    async def save_teacher_name(message: types.Message, state: FSMContext):
        teacher_name = message.text.strip()

        if not teacher_name:
            await message.answer("❌ ФИО не может быть пустым.")
            return

        user_id = message.from_user.id
        user_info = get_user_info(user_id)
        if user_info:
            update_user_data(user_id, user_info.get('FirstName'), user_info.get('LastName'), user_info.get('Username'), teacher_name=teacher_name)
        await message.answer(f"✅ Ваше ФИО '{teacher_name}' сохранено.", reply_markup=main_menu("teacher"))
        await state.finish()

    @dp.message(lambda message: message.text == "❓ Связь с разработчиком")
    async def contact_developer_handler(message: types.Message):
        await message.answer("📝 Напишите ваше сообщение разработчику:")
        await UserStates.waiting_for_contact.set()

    @dp.message(StateFilter(UserStates.waiting_for_contact))
    async def forward_message_to_admin(message: types.Message, state: FSMContext):
        user_id = message.from_user.id
        user_first_name = message.from_user.first_name
        user_username = f"@{message.from_user.username}" if message.from_user.username else "отсутствует"
        user_message = message.text

        admin_message = (
            f"📩 Новое сообщение от пользователя:\n\n"
            f"🆔 ID: {user_id}\n"
            f"👤 Имя: {user_first_name}\n"
            f"📛 Юзернейм: {user_username}\n\n"
            f"💬 Сообщение:\n{user_message}"
        )

        # Отправляем админу
        await message.bot.send_message(ADMIN_ID, admin_message)
        user_type = get_user_type(user_id)
        await message.answer("✅ Ваше сообщение отправлено разработчику. Ожидайте ответа.", reply_markup=main_menu(user_type))
        await state.finish()

    @dp.message(lambda message: message.text == "👨‍🏫 Где сейчас преподаватель" and get_user_type(message.from_user.id) == "student")
    async def find_teacher_handler(message: types.Message):
        await message.answer("👨‍🏫 Введите ФИО преподавателя (например: Иванов Иван Иванович):")
        await UserStates.waiting_for_teacher_location.set()

    @dp.message(StateFilter(UserStates.waiting_for_teacher_location))
    async def process_teacher_location(message: types.Message, state: FSMContext):
        teacher_name = message.text.strip()

        if not teacher_name:
            await message.answer("❌ ФИО преподавателя не может быть пустым.")
            return

        loading_msg = await message.answer(f"🔍 Ищу преподавателя {teacher_name}...")

        try:
            result = get_teacher_current_location(teacher_name)

            await message.bot.delete_message(message.chat.id, loading_msg.message_id)
            await message.answer(result, reply_markup=main_menu("student"))

        except Exception as e:
            try:
                await message.bot.delete_message(message.chat.id, loading_msg.message_id)
            except:
                pass
            await message.answer(f"❌ Произошла ошибка при поиске преподавателя: {e}", reply_markup=main_menu("student"))

        await state.finish()


    @dp.message(lambda message: message.text == "📅 Указать дату")
    async def set_custom_date_handler(message: types.Message):
        user_type = get_user_type(message.from_user.id)
        await message.answer("📅 Введите дату в формате Д.М (например: 9.11 или 09.11) или Д.М.ГГГГ (например: 9.11.2025):")
        await UserStates.waiting_for_custom_date.set()
        # Сохраним user_type в state
        await dp.current_state(user=message.from_user.id).update_data(user_type=user_type)

    @dp.message(StateFilter(UserStates.waiting_for_custom_date))
    async def process_custom_date(message: types.Message, state: FSMContext):
        date_text = message.text.strip()
        data = await state.get_data()
        user_type = data.get('user_type')

        try:
            # Парсим дату в формате Д.М или Д.М.ГГГГ
            if '.' in date_text:
                parts = date_text.split('.')
                if len(parts) == 2:
                    # Формат Д.М - используем текущий год
                    day = int(parts[0])
                    month = int(parts[1])
                    year = datetime.now().year
                    date = datetime(year, month, day).strftime("%Y-%m-%d")
                elif len(parts) == 3:
                    # Формат Д.М.ГГГГ
                    day = int(parts[0])
                    month = int(parts[1])
                    year = int(parts[2])
                    date = datetime(year, month, day).strftime("%Y-%m-%d")
                else:
                    raise ValueError("Неверный формат даты")
            else:
                raise ValueError("Неверный формат даты")

            # Вызываем соответствующую функцию расписания с выбранной датой
            if user_type == "teacher":
                await handle_teacher_schedule_func(message, date)
            else:
                await handle_schedule_func(message, date)

        except ValueError as e:
            await message.answer("❌ Неверный формат даты. Используйте Д.М (например: 9.11 или 09.11) или Д.М.ГГГГ (например: 9.11.2025)")
            # Не завершаем state, чтобы пользователь мог попробовать снова
            return
        except Exception as e:
            await message.answer(f"❌ Ошибка при обработке даты: {e}")

        await state.finish()

    @dp.message()
    async def handle_text(message: types.Message):
        # Пропускаем команды (сообщения, начинающиеся с /)
        if message.text.startswith('/'):
            return

        user_type = get_user_type(message.from_user.id)
        current_menu = main_menu(user_type)

        # Главное меню
        if message.text == "📅 Расписание":
            # Показываем меню выбора даты
            await message.answer("📅 Выберите дату для расписания:", reply_markup=schedule_date_menu())

        elif message.text == "📅 Недельное расписание":
            # Показываем меню выбора недели
            await message.answer("Выберите неделю:", reply_markup=week_schedule_menu())

        elif message.text in ["📅 Текущая неделя", "📅 Следующая неделя"]:
            chat_id = message.chat.id
            user_id = message.from_user.id

            # Получаем информацию о пользователе
            user_info = get_user_info(user_id)

            if not user_info:
                await message.answer("❌ Ваши данные не найдены. Нажмите /start", reply_markup=main_menu(user_type))
                return

            week_offset = 0 if message.text == "📅 Текущая неделя" else 1

            await message.answer("⏳ Загружаю расписание...", reply_markup=ReplyKeyboardRemove())

            start_time = time.time()

            try:
                if user_type == "student":
                    # Логика для студента
                    group_name = user_info.get("Group", "")
                    if not group_name:
                        await message.answer("❌ Сначала укажите свою группу в настройках.", reply_markup=main_menu(user_type))
                        return

                    # Находим ID группы
                    group_id = find_group_id(group_name)
                    if not group_id:
                        await message.answer(f"❌ Группа '{group_name}' не найдена в базе данных.", reply_markup=main_menu(user_type))
                        return

                    # Получаем расписание на неделю для студента
                    messages = get_week_schedule(group_id, week_offset)

                elif user_type == "teacher":
                    # Логика для преподавателя
                    teacher_name = user_info.get("TeacherName", "")
                    if not teacher_name:
                        await message.answer("❌ Сначала укажите свое ФИО в настройках.", reply_markup=main_menu(user_type))
                        return

                    # Получаем расписание на неделю для преподавателя
                    messages = get_teacher_week_schedule(teacher_name, week_offset)

                else:
                    await message.answer("❌ Неизвестный тип пользователя.", reply_markup=main_menu(user_type))
                    return

                # Отправляем все сообщения в одном (быстрее)
                full_message = "\n\n".join(messages)
                await message.answer(full_message)

                end_time = time.time()
                print(f"Общее время получения и отправки расписания: {end_time - start_time:.2f} секунд")

            except Exception as e:
                await message.answer(f"❌ Ошибка при получении расписания: {str(e)}")

            # Возвращаем главное меню
            await message.answer("Главное меню:", reply_markup=main_menu(user_type))

        elif message.text == "👨‍🏫 Где сейчас преподаватель" and user_type == "student":
            await message.answer("👨‍🏫 Введите ФИО преподавателя (например: Иванов Иван Иванович):")
            await UserStates.waiting_for_teacher_location.set()

        elif message.text == "⚙️ Настройки":
            # Показываем меню настроек
            await message.answer("⚙️ Настройки:", reply_markup=settings_menu(user_type))

        elif message.text == "⌛ Бот ещё в бета-тесте":
            await message.answer("Привет! Спасибо большое за то, что ты пользуешься данным ботом, он всё ещё находится в стадии разработки, от чего он может какое-то время не работать. Все обновления будут отписаны каждому пользователю бота, возможность им пользоваться всегда будет бесплатной.При помощи кнопки |❓ Связь с разработчиком| ты сможешь обратиться лично к разработчику бота, написав свои идеи или наоборот сообщить о какой либо ошибке, буду очень рад видеть обратную связь!", reply_markup=current_menu)

        # Меню выбора даты для расписания
        elif message.text == "📅 Сегодня":
            # Используем сегодняшнюю дату
            date = datetime.now().strftime("%Y-%m-%d")
            if user_type == "teacher":
                await handle_teacher_schedule_func(message, date)
            else:
                await handle_schedule_func(message, date)

        elif message.text == "📅 Завтра":
            # Используем завтрашнюю дату
            date = (datetime.now() + timedelta(days=1)).strftime("%Y-%m-%d")
            if user_type == "teacher":
                await handle_teacher_schedule_func(message, date)
            else:
                await handle_schedule_func(message, date)

        elif message.text == "📅 Указать дату":
            await message.answer("📅 Введите дату в формате Д.М (например: 9.11 или 09.11) или Д.М.ГГГГ (например: 9.11.2025):")
            await UserStates.waiting_for_custom_date.set()
            # Сохраним user_type в state
            await dp.current_state(user=message.from_user.id).update_data(user_type=user_type)

        elif message.text == "↩️ Назад":
            # Возвращаемся в главное меню
            await message.answer("Главное меню:", reply_markup=main_menu(user_type))

        # Меню настроек
        elif message.text == "❓ Связь с разработчиком":
            await message.answer("📝 Напишите ваше сообщение разработчику:")
            await UserStates.waiting_for_contact.set()

        elif message.text == "📌 Указать группу" and user_type == "student":
            await message.answer("📝 Введите название вашей группы (например: ИС-К-0-Д-2024-1):")
            await UserStates.waiting_for_group.set()

        elif message.text == "📌 Указать ФИО" and user_type == "teacher":
            await message.answer("📝 Введите ваше ФИО (например: Иванов Иван Иванович):")
            await UserStates.waiting_for_teacher_name.set()

        elif message.text == "🔃 Поменять студент/преподаватель":
            # Мгновенная смена типа пользователя
            new_type = switch_user_type(message.from_user.id)
            if new_type:
                if new_type == "student":
                    await message.answer("🔄 Вы теперь студент! Теперь вы можете указать свою группу.", reply_markup=main_menu(new_type))
                else:
                    await message.answer("🔄 Вы теперь преподаватель! Теперь вы можете указать своё ФИО.", reply_markup=main_menu(new_type))
            else:
                await message.answer("❌ Ошибка при смене типа пользователя.", reply_markup=current_menu)

        else:
            await message.answer("Используйте кнопки меню для навигации", reply_markup=current_menu)