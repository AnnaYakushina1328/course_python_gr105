from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Optional, Dict
from django.conf import settings


class PaymentProvider(ABC):
    # Базовый класс для платежных провайдеров
    
    @abstractmethod
    def create_payment(self, amount: Decimal, currency: str, description: str, user_id: int, metadata: Dict = None) -> Dict:
        """
        Создание платежа
        
        Returns:
            Dict с ключами:
                - success: bool
                - payment_id: str (если success=True)
                - error: str (если success=False)
        """
        pass
    
    @abstractmethod
    def check_payment_status(self, payment_id: str) -> Dict:
        """
        Проверка статуса платежа
        
        Returns:
            Dict с ключами:
                - success: bool
                - status: str (pending, completed, failed)
                - error: str (если success=False)
        """
        pass
    
    @abstractmethod
    def refund_payment(self, payment_id: str, amount: Optional[Decimal] = None) -> Dict:
        """
        Возврат средств
        
        Args:
            payment_id: ID платежа
            amount: Сумма возврата (если None, то полный возврат)
        
        Returns:
            Dict с ключами:
                - success: bool
                - refund_id: str (если success=True)
                - error: str (если success=False)
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        # Проверка доступности платежной системы
        pass


class PaymentProviderFactory:
    # Фабрика для создания платежных провайдеров
    
    @staticmethod
    def get_provider() -> PaymentProvider:
        # Получение экземпляра платежного провайдера
        if settings.USE_FAKE_PAYMENT:
            from .fake import FakePaymentProvider
            return FakePaymentProvider()
        else:
            from .yoomoney import YoomoneyPaymentProvider
            return YoomoneyPaymentProvider()

