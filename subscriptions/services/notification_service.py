from django.utils import timezone
from datetime import timedelta
from ..models import Subscription, Notification, User
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    """Сервис для управления уведомлениями"""
    
    @staticmethod
    def send_subscription_expiring_notifications(days_before: int = 3):
        """
        Отправка уведомлений о скором истечении подписки
        
        Args:
            days_before: За сколько дней до истечения отправлять уведомление
        """
        now = timezone.now()
        expiration_date = now + timedelta(days=days_before)
        
        subscriptions = Subscription.objects.filter(
            status='active',
            current_period_end__lte=expiration_date,
            current_period_end__gt=now
        ).select_related('user', 'plan')
        
        for subscription in subscriptions:
            # Проверка, не было ли уже отправлено уведомление
            existing_notification = Notification.objects.filter(
                user=subscription.user,
                notification_type='subscription_expiring',
                metadata__subscription_id=str(subscription.id),
                created_at__gte=now - timedelta(days=1)
            ).exists()
            
            if not existing_notification:
                Notification.objects.create(
                    user=subscription.user,
                    notification_type='subscription_expiring',
                    title='Подписка скоро истечет',
                    message=f'Ваша подписка "{subscription.plan.name}" истечет {subscription.current_period_end.strftime("%d.%m.%Y")}. '
                            f'Убедитесь, что на балансе достаточно средств для автоматического продления.',
                    metadata={
                        'subscription_id': str(subscription.id),
                        'expiration_date': subscription.current_period_end.isoformat()
                    }
                )
        
        logger.info(f"Sent {subscriptions.count()} subscription expiring notifications")
    
    @staticmethod
    def send_low_balance_notifications(threshold: float = 100.0):
        """
        Отправка уведомлений о низком балансе
        
        Args:
            threshold: Порог баланса для отправки уведомления
        """
        users = User.objects.filter(
            balance__lt=threshold,
            subscriptions__status='active'
        ).distinct()
        
        for user in users:
            # Проверка, не было ли уже отправлено уведомление за последние 24 часа
            existing_notification = Notification.objects.filter(
                user=user,
                notification_type='low_balance',
                created_at__gte=timezone.now() - timedelta(days=1)
            ).exists()
            
            if not existing_notification:
                active_subscriptions = user.subscriptions.filter(status='active')
                if active_subscriptions.exists():
                    Notification.objects.create(
                        user=user,
                        notification_type='low_balance',
                        title='Низкий баланс',
                        message=f'Ваш баланс составляет {user.balance} руб. Пополните баланс для продолжения работы подписки.',
                        metadata={
                            'balance': str(user.balance),
                            'threshold': str(threshold)
                        }
                    )
        
        logger.info(f"Sent {users.count()} low balance notifications")

