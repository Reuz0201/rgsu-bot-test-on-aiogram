import os
from datetime import datetime, timedelta

BOT_TOKEN = "8363561310:AAEec4MU9xs69I1Vu1NeHEKaidyYuMO2UO0"
ADMIN_ID = 954177227

# Глобальные переменные
broadcast_text = None
users_messages_ids = []
teachers_messages_ids = []

# Кэш для расписаний (url_date: {'result': str, 'timestamp': datetime})
schedule_cache = {}
CACHE_DURATION = timedelta(hours=2)  # Кэш на 2 часа