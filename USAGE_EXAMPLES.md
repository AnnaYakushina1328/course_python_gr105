# Примеры использования API

## Регистрация пользователя

curl -X POST http://localhost:8000/api/users/register/ \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "securepassword123",
    "password_confirm": "securepassword123",
    "role": "user"
  }'


## Вход в систему (получение sessionid)

curl -X POST http://localhost:8000/admin/login/ \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=testuser&password=securepassword123&csrfmiddlewaretoken=YOUR_CSRF_TOKEN"


Или используйте Django REST Framework browsable API для удобного входа через браузер.

## Пополнение баланса

curl -X POST http://localhost:8000/api/users/deposit/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=YOUR_SESSION_ID" \
  -d '{
    "amount": "1000.00"
  }'


## Просмотр доступных тарифных планов

curl -X GET http://localhost:8000/api/plans/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"


## Создание подписки без промо-кода

curl -X POST http://localhost:8000/api/subscriptions/create_subscription/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=YOUR_SESSION_ID" \
  -d '{
    "plan_id": 1
  }'

## Создание подписки с промо-кодом

curl -X POST http://localhost:8000/api/subscriptions/create_subscription/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=YOUR_SESSION_ID" \
  -d '{
    "plan_id": 1,
    "promotion_code": "WELCOME2024"
  }'

## Проверка валидности промо-кода

curl -X GET http://localhost:8000/api/promotions/validate/WELCOME2024/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"


## Просмотр своих подписок

curl -X GET http://localhost:8000/api/subscriptions/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"


## Отмена подписки

curl -X POST http://localhost:8000/api/subscriptions/SUBSCRIPTION_ID/cancel/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"

## Переключение автопродления

curl -X POST http://localhost:8000/api/subscriptions/SUBSCRIPTION_ID/toggle_auto_renew/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"

## Просмотр истории транзакций

curl -X GET http://localhost:8000/api/transactions/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"


## Возврат средств

curl -X POST http://localhost:8000/api/transactions/refund/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=YOUR_SESSION_ID" \
  -d '{
    "transaction_id": "TRANSACTION_UUID",
    "amount": "500.00",
    "reason": "Возврат по запросу клиента"
  }'


## Просмотр уведомлений

curl -X GET http://localhost:8000/api/notifications/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"

## Отметить уведомление как прочитанное

curl -X POST http://localhost:8000/api/notifications/NOTIFICATION_ID/mark_read/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"


## Количество непрочитанных уведомлений

curl -X GET http://localhost:8000/api/notifications/unread_count/ \
  -H "Cookie: sessionid=YOUR_SESSION_ID"


## Административные операции

### Создание тарифного плана (только для администраторов)

curl -X POST http://localhost:8000/api/admin/plans/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=ADMIN_SESSION_ID" \
  -d '{
    "name": "Премиум",
    "description": "Премиум тариф",
    "price": "1999.00",
    'billing_cycle_value': 30, 
    'billing_cycle_unit': '30',
    "is_active": true,
    "features": {
      "storage_gb": 500,
      "max_projects": -1,
      "support": "24/7"
    }
  }'


### Создание промо-кода (только для администраторов)

curl -X POST http://localhost:8000/api/admin/promotions/ \
  -H "Content-Type: application/json" \
  -H "Cookie: sessionid=ADMIN_SESSION_ID" \
  -d '{
    "code": "NEWYEAR2024",
    "name": "Новогодняя акция",
    "description": "Скидка 30% на первый месяц",
    "discount_percent": "30.00",
    "valid_from": "2024-01-01T00:00:00Z",
    "valid_until": "2024-01-31T23:59:59Z",
    "max_uses": 1000,
    "is_active": true
  }'


## Python примеры (используя requests)

import requests

BASE_URL = "http://localhost:8000/api"
session = requests.Session()

# Регистрация
response = session.post(f"{BASE_URL}/users/register/", json={
    "username": "testuser",
    "email": "test@example.com",
    "password": "securepassword123",
    "password_confirm": "securepassword123",
    "role": "user"
})
print(response.json())

# Вход (через Django admin или используя session)
# После входа session автоматически сохранит cookies

# Пополнение баланса
response = session.post(f"{BASE_URL}/users/deposit/", json={
    "amount": "1000.00"
})
print(response.json())

# Создание подписки
response = session.post(f"{BASE_URL}/subscriptions/create_subscription/", json={
    "plan_id": 1,
    "promotion_code": "WELCOME2024"
})
print(response.json())

# Просмотр подписок
response = session.get(f"{BASE_URL}/subscriptions/")
print(response.json())
