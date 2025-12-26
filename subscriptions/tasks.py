from celery import shared_task
from django.utils import timezone
from .services.subscription_service import SubscriptionService
from .services.notification_service import NotificationService
import logging

logger = logging.getLogger(__name__)


@shared_task(name='process_auto_renewals')
def process_auto_renewals():
    """
    Периодическая задача для обработки автоматического продления подписок
    Запускается по расписанию (например, каждый час)
    """
    try:
        service = SubscriptionService()
        result = service.process_auto_renewals()
        logger.info(f"Auto-renewal task completed: {result}")
        return result
    except Exception as e:
        logger.error(f"Error in auto-renewal task: {str(e)}", exc_info=True)
        raise


@shared_task(name='send_subscription_expiring_notifications')
def send_subscription_expiring_notifications():
    """
    Периодическая задача для отправки уведомлений о скором истечении подписок
    Запускается ежедневно
    """
    try:
        NotificationService.send_subscription_expiring_notifications(days_before=3)
        logger.info("Subscription expiring notifications sent")
    except Exception as e:
        logger.error(f"Error sending subscription expiring notifications: {str(e)}", exc_info=True)
        raise


@shared_task(name='send_low_balance_notifications')
def send_low_balance_notifications():
    """
    Периодическая задача для отправки уведомлений о низком балансе
    Запускается ежедневно
    """
    try:
        NotificationService.send_low_balance_notifications(threshold=100.0)
        logger.info("Low balance notifications sent")
    except Exception as e:
        logger.error(f"Error sending low balance notifications: {str(e)}", exc_info=True)
        raise


@shared_task(name='check_expired_subscriptions')
def check_expired_subscriptions():
    """
    Периодическая задача для проверки истекших подписок
    Запускается ежедневно
    """
    try:
        from .models import Subscription
        from django.utils import timezone
        
        now = timezone.now()
        expired_subscriptions = Subscription.objects.filter(
            status='active',
            current_period_end__lt=now
        )
        
        count = 0
        for subscription in expired_subscriptions:
            subscription.status = 'expired'
            subscription.save()
            count += 1
        
        logger.info(f"Marked {count} subscriptions as expired")
        return {'expired_count': count}
    except Exception as e:
        logger.error(f"Error checking expired subscriptions: {str(e)}", exc_info=True)
        raise

