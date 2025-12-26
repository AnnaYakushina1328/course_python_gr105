from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Transaction, Notification


@receiver(post_save, sender=Transaction)
def create_transaction_notification(sender, instance, created, **kwargs):
    """Создание уведомления при изменении статуса транзакции"""
    if not created and instance.status in ['completed', 'failed']:
        if instance.status == 'completed':
            if instance.transaction_type == 'payment':
                Notification.objects.create(
                    user=instance.user,
                    notification_type='payment_success',
                    title='Платеж успешно обработан',
                    message=f'Ваш платеж на сумму {instance.amount} {instance.currency} успешно обработан.',
                    metadata={'transaction_id': str(instance.id)}
                )
        elif instance.status == 'failed':
            Notification.objects.create(
                user=instance.user,
                notification_type='payment_failed',
                title='Ошибка платежа',
                message=f'Не удалось обработать платеж на сумму {instance.amount} {instance.currency}. {instance.error_message}',
                metadata={'transaction_id': str(instance.id)}
            )

