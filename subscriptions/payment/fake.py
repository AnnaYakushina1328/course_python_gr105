import random
import time
from decimal import Decimal
from typing import Dict, Optional
from django.conf import settings
from .base import PaymentProvider


class FakePaymentProvider(PaymentProvider):
    
    # Имитация хранилища платежей (в реальности это будет БД или внешний API)
    _payments = {}
    _available = True
    _failure_rate = 0.1  # 10% вероятность отказа
    
    @classmethod
    def set_availability(cls, available: bool):
        # Установка доступности системы (для тестирования)
        cls._available = available
    
    @classmethod
    def set_failure_rate(cls, rate: float):
        # Установка вероятности отказа (для тестирования)
        cls._failure_rate = max(0.0, min(1.0, rate))
    
    def is_available(self) -> bool:
        # Проверка доступности платежной системы"""
        return self._available
    
    def create_payment(self, amount: Decimal, currency: str, description: str, user_id: int, metadata: Dict = None) -> Dict:
        # Создание платежа
        if not self.is_available():
            return {
                'success': False,
                'error': 'Платежная система временно недоступна'
            }
        
        # Имитация случайных сбоев
        if random.random() < self._failure_rate:
            return {
                'success': False,
                'error': 'Ошибка платежной системы'
            }
        
        # Генерация ID платежа
        payment_id = f"fake_payment_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        
        # Сохранение платежа
        self._payments[payment_id] = {
            'amount': float(amount),
            'currency': currency,
            'description': description,
            'user_id': user_id,
            'metadata': metadata or {},
            'status': 'pending',
            'created_at': time.time()
        }
        
        return {
            'success': True,
            'payment_id': payment_id
        }
    
    def check_payment_status(self, payment_id: str) -> Dict:
        """Проверка статуса платежа"""
        if not self.is_available():
            return {
                'success': False,
                'error': 'Платежная система временно недоступна'
            }
        
        if payment_id not in self._payments:
            return {
                'success': False,
                'error': 'Платеж не найден'
            }
        
        payment = self._payments[payment_id]
        
        # Имитация обработки платежа (если pending, то через некоторое время становится completed)
        if payment['status'] == 'pending':
            # В реальности здесь будет запрос к API
            # Для фейка: если прошло больше 2 секунд, считаем успешным
            if time.time() - payment['created_at'] > 2:
                payment['status'] = 'completed'
        
        return {
            'success': True,
            'status': payment['status']
        }
    
    def refund_payment(self, payment_id: str, amount: Optional[Decimal] = None) -> Dict:
        """Возврат средств"""
        if not self.is_available():
            return {
                'success': False,
                'error': 'Платежная система временно недоступна'
            }
        
        if payment_id not in self._payments:
            return {
                'success': False,
                'error': 'Платеж не найден'
            }
        
        payment = self._payments[payment_id]
        
        if payment['status'] != 'completed':
            return {
                'success': False,
                'error': 'Возврат возможен только для завершенных платежей'
            }
        
        refund_amount = float(amount) if amount else payment['amount']
        
        if refund_amount > payment['amount']:
            return {
                'success': False,
                'error': 'Сумма возврата не может превышать сумму платежа'
            }
        
        # Генерация ID возврата
        refund_id = f"fake_refund_{int(time.time() * 1000)}_{random.randint(1000, 9999)}"
        
        return {
            'success': True,
            'refund_id': refund_id
        }
    
    @classmethod
    def get_payment(cls, payment_id: str):
        """Получение информации о платеже (для тестирования)"""
        return cls._payments.get(payment_id)
    
    @classmethod
    def clear_payments(cls):
        """Очистка всех платежей (для тестирования)"""
        cls._payments.clear()

