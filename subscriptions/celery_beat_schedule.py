# Настройки расписания для Celery Beat

from celery.schedules import crontab

CELERY_BEAT_SCHEDULE = {
    # Автоматическое продление подписок - каждый час
    'process-auto-renewals': {
        'task': 'process_auto_renewals',
        'schedule': crontab(minute=0),  # Каждый час в 0 минут
    },
    # Уведомления об истечении подписок - ежедневно в 9:00
    'send-subscription-expiring-notifications': {
        'task': 'send_subscription_expiring_notifications',
        'schedule': crontab(hour=9, minute=0),
    },
    # Уведомления о низком балансе - ежедневно в 10:00
    'send-low-balance-notifications': {
        'task': 'send_low_balance_notifications',
        'schedule': crontab(hour=10, minute=0),
    },
    # Проверка истекших подписок - ежедневно в 0:00
    'check-expired-subscriptions': {
        'task': 'check_expired_subscriptions',
        'schedule': crontab(hour=0, minute=0),
    },
}

