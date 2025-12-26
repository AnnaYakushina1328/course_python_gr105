# Быстрый старт

## Шаг 1: Установка зависимостей

pip install -r requirements.txt


## Шаг 2: Настройка окружения

Создайте файл `.env` в корне проекта (можно скопировать из `.env.example`):


SECRET_KEY=django-insecure-change-this-in-production
DEBUG=True
USE_FAKE_PAYMENT=True
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0


## Шаг 3: Применение миграций

python manage.py makemigrations
python manage.py migrate


## Шаг 4: Создание суперпользователя

python manage.py createsuperuser


Введите имя пользователя, email и пароль для администратора.

## Шаг 5: Создание начальных данных

python manage.py init_data


Это создаст:
- 3 тарифных плана (Базовый, Профессиональный, Бизнес)
- 3 промо-кода (WELCOME2024, SUMMER50, FIXED500)

## Шаг 6: Запуск Redis

### Windows (с Chocolatey):
choco install redis-64
redis-server


### Linux/Mac:
redis-server


### Docker:
docker run -d -p 6379:6379 redis


## Шаг 7: Запуск Celery Worker

Откройте новый терминал:

celery -A subscription_service worker --loglevel=info


## Шаг 8: Запуск Celery Beat

Откройте еще один терминал:

celery -A subscription_service beat --loglevel=info


## Шаг 9: Запуск Django сервера

python manage.py runserver


## Готово!

Теперь вы можете:

1. Открыть админ-панель: http://localhost:8000/admin/
2. Использовать API: http://localhost:8000/api/
3. Просмотреть документацию API: http://localhost:8000/api/ (browsable API)

## Тестирование системы

### 1. Создайте тестового пользователя через API:

curl -X POST http://localhost:8000/api/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "testpass123",
    "password_confirm": "testpass123",
    "role": "user"
  }'

### 2. Войдите в систему через браузер:

Откройте http://localhost:8000/admin/ и войдите с учетными данными суперпользователя.

### 3. Пополните баланс тестового пользователя:

В админ-панели найдите пользователя и измените его баланс на 1000 руб.

### 4. Создайте подписку:

Используйте API или админ-панель для создания подписки.

## Проверка работы Celery

Celery задачи будут выполняться автоматически по расписанию:
- Автопродление подписок - каждый час
- Уведомления об истечении - ежедневно в 9:00
- Уведомления о низком балансе - ежедневно в 10:00
- Проверка истекших подписок - ежедневно в 0:00

Для ручного запуска задачи:

python manage.py shell

```python
from subscriptions.tasks import process_auto_renewals
result = process_auto_renewals.delay()
print(result.get())
```

## Устранение проблем

### Redis не запущен
Убедитесь, что Redis запущен на порту 6379:

redis-cli ping

Должен вернуть `PONG`

### Ошибки миграций
Если возникают ошибки при миграциях:

python manage.py migrate --run-syncdb


### Проблемы с Celery
Убедитесь, что Redis доступен и Celery worker запущен:

celery -A subscription_service inspect active


## Дополнительная информация

- Полная документация: см. README.md
- Примеры использования API: см. USAGE_EXAMPLES.md

