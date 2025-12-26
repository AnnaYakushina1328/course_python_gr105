from decimal import Decimal
from datetime import timedelta
from django.utils import timezone
from django.db import transaction as db_transaction
from django.db.models import F, Q
from django.core.exceptions import ValidationError
from ..utils.period_calculator import PeriodCalculator
from ..models import User, Subscription, SubscriptionPlan, Transaction, Promotion, Notification
from ..payment.base import PaymentProviderFactory
import logging

logger = logging.getLogger(__name__)


class SubscriptionService:
    """Сервис для управления подписками"""
    
    def __init__(self):
        self.payment_provider = PaymentProviderFactory.get_provider()
    
    def create_subscription(self, user: User, plan: SubscriptionPlan, promotion_code: str = None) -> dict:
        """
        Создание новой подписки
        
        Args:
            user: Пользователь
            plan: Тарифный план
            promotion_code: Промо-код (опционально)
        
        Returns:
            dict с результатом операции
        """
        try:
            # Проверка активной подписки
            active_subscription = Subscription.objects.filter(
                user=user,
                status='active'
            ).first()
            
            if active_subscription:
                return {
                    'success': False,
                    'error': 'У пользователя уже есть активная подписка'
                }
            
            # Расчет стоимости с учетом промо-кода
            amount = plan.price
            promotion = None
            
            if promotion_code:
                try:
                    promotion = Promotion.objects.get(code=promotion_code)
                    if not promotion.is_valid():
                        return {
                            'success': False,
                            'error': 'Промо-код недействителен или истек'
                        }
                    # Проверка применимости к плану
                    if promotion.applicable_plans.exists() and plan not in promotion.applicable_plans.all():
                        return {
                            'success': False,
                            'error': 'Промо-код не применим к данному тарифу'
                        }
                    amount = promotion.apply_discount(amount)
                except Promotion.DoesNotExist:
                    return {
                        'success': False,
                        'error': 'Промо-код не найден'
                    }
            
            # Создание транзакции и списание средств
            with db_transaction.atomic():
                # Блокировка строки пользователя для предотвращения конкурентных операций
                user = User.objects.select_for_update().get(pk=user.pk)
                
                # Проверка баланса
                if user.balance < amount:
                    return {
                        'success': False,
                        'error': 'Недостаточно средств на балансе'
                    }
                
                # Создание транзакции
                transaction = Transaction.objects.create(
                    user=user,
                    transaction_type='payment',
                    amount=amount,
                    status='pending',
                    description=f'Оплата подписки {plan.name}',
                    metadata={
                        'plan_id': plan.id,
                        'promotion_code': promotion_code
                    }
                )
                
                # Попытка оплаты
                payment_result = self._process_payment(transaction, amount)
                
                if not payment_result['success']:
                    transaction.status = 'failed'
                    transaction.error_message = payment_result.get('error', 'Ошибка платежа')
                    transaction.save()
                    return {
                        'success': False,
                        'error': payment_result.get('error', 'Ошибка обработки платежа')
                    }
                
                # Списание с баланса
                user.balance = F('balance') - amount
                user.save(update_fields=['balance'])
                
                # Обновление транзакции
                transaction.status = 'completed'
                transaction.payment_id = payment_result.get('payment_id')
                transaction.save()
                
                # Создание подписки
                now = timezone.now()
                period_end = PeriodCalculator.calculate_period_end(now, plan)

                user.refresh_from_db()
                
                subscription = Subscription.objects.create(
                    user=user,
                    plan=plan,
                    status='active',
                    current_period_start=now,
                    current_period_end=period_end,
                    next_billing_date=period_end,
                    auto_renew=True,
                    promotion=promotion
                )
                
                # Увеличение счетчика использования промо-кода
                if promotion:
                    Promotion.objects.filter(pk=promotion.pk).update(
                        current_uses=F('current_uses') + 1
                    )
                
                # Создание уведомления
                Notification.objects.create(
                    user=user,
                    notification_type='subscription_created',
                    title='Подписка активирована',
                    message=f'Ваша подписка на тариф "{plan.name}" успешно активирована.',
                    metadata={'subscription_id': str(subscription.id)}
                )
                
                logger.info(f"Subscription created: user={user.username}, plan={plan.name}, amount={amount}")
                
                return {
                    'success': True,
                    'subscription': subscription,
                    'transaction': transaction
                }
        
        except Exception as e:
            logger.error(f"Error creating subscription: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': f'Ошибка создания подписки: {str(e)}'
            }
    
    def renew_subscription(self, subscription: Subscription) -> dict:
        """
        Автоматическое продление подписки
        
        Args:
            subscription: Подписка для продления
        
        Returns:
            dict с результатом операции
        """
        try:
            if subscription.status != 'active':
                return {
                    'success': False,
                    'error': 'Подписка не активна'
                }
            
            if not subscription.auto_renew:
                return {
                    'success': False,
                    'error': 'Автопродление отключено'
                }
            
            # Расчет стоимости
            amount = subscription.plan.price
            
            # Промо-код применяется только при первом создании
            # При продлении используется обычная цена
            
            with db_transaction.atomic():
                # Блокировка строки пользователя
                user = User.objects.select_for_update().get(pk=subscription.user.pk)
                
                # Проверка баланса
                if user.balance < amount:
                    # Приостановка подписки при недостатке средств
                    subscription.suspend()
                    
                    Notification.objects.create(
                        user=user,
                        notification_type='low_balance',
                        title='Недостаточно средств',
                        message=f'Недостаточно средств для продления подписки. Требуется {amount} руб.',
                        metadata={'subscription_id': str(subscription.id), 'required_amount': str(amount)}
                    )
                    
                    return {
                        'success': False,
                        'error': 'Недостаточно средств на балансе',
                        'subscription_suspended': True
                    }
                
                # Создание транзакции
                transaction = Transaction.objects.create(
                    user=user,
                    subscription=subscription,
                    transaction_type='charge',
                    amount=amount,
                    status='pending',
                    description=f'Автоматическое продление подписки {subscription.plan.name}',
                    metadata={'subscription_id': str(subscription.id)}
                )
                
                # Попытка оплаты
                payment_result = self._process_payment(transaction, amount)
                
                if not payment_result['success']:
                    transaction.status = 'failed'
                    transaction.error_message = payment_result.get('error', 'Ошибка платежа')
                    transaction.save()
                    
                    # Приостановка подписки при ошибке платежа
                    subscription.suspend()
                    
                    Notification.objects.create(
                        user=user,
                        notification_type='payment_failed',
                        title='Ошибка продления подписки',
                        message=f'Не удалось продлить подписку: {payment_result.get("error")}',
                        metadata={'subscription_id': str(subscription.id)}
                    )
                    
                    return {
                        'success': False,
                        'error': payment_result.get('error', 'Ошибка обработки платежа'),
                        'subscription_suspended': True
                    }
                
                # Списание с баланса
                user.balance = F('balance') - amount
                user.save(update_fields=['balance'])

                user.refresh_from_db()
                
                # Обновление транзакции
                transaction.status = 'completed'
                transaction.payment_id = payment_result.get('payment_id')
                transaction.save()
                
                # Продление периода подписки
                subscription.renew_period()
                
                Notification.objects.create(
                    user=user,
                    notification_type='subscription_renewed',
                    title='Подписка продлена',
                    message=f'Ваша подписка "{subscription.plan.name}" успешно продлена до {subscription.current_period_end.strftime("%d.%m.%Y")}.',
                    metadata={'subscription_id': str(subscription.id)}
                )
                
                logger.info(f"Subscription renewed: subscription={subscription.id}, amount={amount}")
                
                return {
                    'success': True,
                    'subscription': subscription,
                    'transaction': transaction
                }
        
        except Exception as e:
            logger.error(f"Error renewing subscription: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': f'Ошибка продления подписки: {str(e)}'
            }
    
    def cancel_subscription(self, subscription: Subscription) -> dict:
        """
        Отмена подписки
        
        Args:
            subscription: Подписка для отмены
        
        Returns:
            dict с результатом операции
        """
        try:
            if subscription.status == 'cancelled':
                return {
                    'success': False,
                    'error': 'Подписка уже отменена'
                }
            
            subscription.cancel()
            
            Notification.objects.create(
                user=subscription.user,
                notification_type='subscription_cancelled',
                title='Подписка отменена',
                message=f'Ваша подписка "{subscription.plan.name}" отменена. Доступ будет действовать до {subscription.current_period_end.strftime("%d.%m.%Y")}.',
                metadata={'subscription_id': str(subscription.id)}
            )
            
            logger.info(f"Subscription cancelled: subscription={subscription.id}")
            
            return {
                'success': True,
                'subscription': subscription
            }
        
        except Exception as e:
            logger.error(f"Error cancelling subscription: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': f'Ошибка отмены подписки: {str(e)}'
            }
    
    def _process_payment(self, transaction: Transaction, amount: Decimal) -> dict:
        """
        Обработка платежа через платежную систему
        
        Args:
            transaction: Транзакция
            amount: Сумма
        
        Returns:
            dict с результатом операции
        """
        # Проверка доступности платежной системы
        if not self.payment_provider.is_available():
            return {
                'success': False,
                'error': 'Платежная система временно недоступна. Попробуйте позже.'
            }
        
        # Создание платежа
        payment_result = self.payment_provider.create_payment(
            amount=amount,
            currency='RUB',
            description=transaction.description,
            user_id=transaction.user.id,
            metadata={
                'transaction_id': str(transaction.id),
                **transaction.metadata
            }
        )
        
        return payment_result
    
    def process_auto_renewals(self) -> dict:
        """
        Обработка всех подписок, требующих автоматического продления
        
        Returns:
            dict со статистикой обработки
        """
        now = timezone.now()
        
        # Поиск подписок, требующих продления
        subscriptions_to_renew = Subscription.objects.filter(
            status='active',
            auto_renew=True,
            next_billing_date__lte=now
        ).select_related('user', 'plan')
        
        results = {
            'total': subscriptions_to_renew.count(),
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        for subscription in subscriptions_to_renew:
            result = self.renew_subscription(subscription)
            if result['success']:
                results['success'] += 1
            else:
                results['failed'] += 1
                results['errors'].append({
                    'subscription_id': str(subscription.id),
                    'error': result.get('error', 'Unknown error')
                })
        
        logger.info(f"Auto-renewal processed: {results}")
        
        return results

