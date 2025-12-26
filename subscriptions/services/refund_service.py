from decimal import Decimal
from django.db import transaction as db_transaction
from django.db.models import F
from django.utils import timezone
from ..models import Transaction, User, Notification
from ..payment.base import PaymentProviderFactory
import logging

logger = logging.getLogger(__name__)


class RefundService:
    """Сервис для обработки возвратов"""
    
    def __init__(self):
        self.payment_provider = PaymentProviderFactory.get_provider()
    
    def process_refund(self, transaction: Transaction, amount: Decimal = None, reason: str = '') -> dict:
        """
        Обработка возврата средств
        
        Args:
            transaction: Транзакция для возврата
            amount: Сумма возврата (если None, то полный возврат)
            reason: Причина возврата
        
        Returns:
            dict с результатом операции
        """
        try:
            if transaction.status != 'completed':
                return {
                    'success': False,
                    'error': 'Возврат возможен только для завершенных транзакций'
                }
            
            if transaction.transaction_type not in ['payment', 'charge']:
                return {
                    'success': False,
                    'error': 'Возврат возможен только для платежей и списаний'
                }
            
            # Проверка на уже возвращенные транзакции
            existing_refund = Transaction.objects.filter(
                transaction_type='refund',
                metadata__original_transaction_id=str(transaction.id),
                status='completed'
            ).first()
            
            if existing_refund:
                return {
                    'success': False,
                    'error': 'Возврат по данной транзакции уже был выполнен'
                }
            
            refund_amount = amount if amount else transaction.amount
            
            if refund_amount > transaction.amount:
                return {
                    'success': False,
                    'error': 'Сумма возврата не может превышать сумму транзакции'
                }
            
            # Проверка доступности платежной системы
            if not self.payment_provider.is_available():
                return {
                    'success': False,
                    'error': 'Платежная система временно недоступна'
                }
            
            with db_transaction.atomic():
                # Блокировка строки пользователя
                user = User.objects.select_for_update().get(pk=transaction.user.pk)
                
                # Создание транзакции возврата
                refund_transaction = Transaction.objects.create(
                    user=user,
                    subscription=transaction.subscription,
                    transaction_type='refund',
                    amount=refund_amount,
                    status='pending',
                    description=f'Возврат средств: {reason}' if reason else 'Возврат средств',
                    payment_method=transaction.payment_method,
                    metadata={
                        'original_transaction_id': str(transaction.id),
                        'reason': reason
                    }
                )
                
                # Обработка возврата через платежную систему
                if transaction.payment_id:
                    refund_result = self.payment_provider.refund_payment(
                        transaction.payment_id,
                        refund_amount
                    )
                    
                    if not refund_result['success']:
                        refund_transaction.status = 'failed'
                        refund_transaction.error_message = refund_result.get('error', 'Ошибка возврата')
                        refund_transaction.save()
                        
                        return {
                            'success': False,
                            'error': refund_result.get('error', 'Ошибка обработки возврата')
                        }
                    
                    refund_transaction.payment_id = refund_result.get('refund_id')
                
                # Зачисление средств на баланс пользователя
                user.balance = F('balance') + refund_amount
                user.save(update_fields=['balance'])
                
                # Обновление статуса транзакции возврата
                refund_transaction.status = 'completed'
                refund_transaction.save()
                
                # Обновление статуса исходной транзакции
                transaction.status = 'refunded'
                transaction.save(update_fields=['status'])
                
                # Создание уведомления
                Notification.objects.create(
                    user=user,
                    notification_type='payment_success',
                    title='Возврат средств',
                    message=f'Вам возвращено {refund_amount} руб. Причина: {reason if reason else "Возврат средств"}.',
                    metadata={
                        'transaction_id': str(refund_transaction.id),
                        'original_transaction_id': str(transaction.id)
                    }
                )
                
                logger.info(f"Refund processed: transaction={transaction.id}, amount={refund_amount}")
                
                return {
                    'success': True,
                    'refund_transaction': refund_transaction
                }
        
        except Exception as e:
            logger.error(f"Error processing refund: {str(e)}", exc_info=True)
            return {
                'success': False,
                'error': f'Ошибка обработки возврата: {str(e)}'
            }

