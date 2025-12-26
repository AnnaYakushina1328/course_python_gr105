from django.db import models
from django.contrib.auth.models import AbstractUser
from .utils.period_calculator import PeriodCalculator
from django.utils import timezone
from decimal import Decimal
import uuid


class User(AbstractUser):
    """Расширенная модель пользователя с ролями и балансом"""
    ROLE_CHOICES = [
        ('admin', 'Администратор'),
        ('user', 'Пользователь'),
    ]
    
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='user')
    balance = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users'
    
    def is_admin(self):
        return self.role == 'admin' or self.is_superuser
    
    def __str__(self):
        return f"{self.username} ({self.role})"


class SubscriptionPlan(models.Model):
    # Модель тарифного плана подписки
    BILLING_CYCLE_UNITS = [
        ('minutes', 'Минуты'),
        ('hours', 'Часы'),
        ('days', 'Дни'),
        ('months', 'Месяцы'),
        ('years', 'Годы'),
    ]
        
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    billing_cycle_value = models.IntegerField(default=30)
    billing_cycle_unit = models.CharField(
        max_length=10, 
        choices=BILLING_CYCLE_UNITS,
        default='days'
    )
    is_active = models.BooleanField(default=True)
    features = models.JSONField(default=dict, blank=True)  # Дополнительные возможности
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

        
    def get_period_display(self):
        """Отобразить период в читаемом формате"""
        return PeriodCalculator.format_period_display(self)
    
    def calculate_period_end(self, start_date):
        """Рассчитать конец периода для этого плана"""
        return PeriodCalculator.calculate_period_end(start_date, self)

    
    class Meta:
        db_table = 'subscription_plans'
        ordering = ['price']
    
    def __str__(self):
        return f"{self.name} - {self.price} руб/мес"


class Promotion(models.Model):
    """Модель промо-акции"""
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    discount_percent = models.DecimalField(max_digits=5, decimal_places=2, default=Decimal('0.00'))
    discount_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0.00'))
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    max_uses = models.IntegerField(null=True, blank=True)  # Максимальное количество использований
    current_uses = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    applicable_plans = models.ManyToManyField(SubscriptionPlan, blank=True)  # К каким планам применима
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'promotions'
        ordering = ['-valid_from']
    
    def is_valid(self):
        """Проверка валидности промо-кода"""
        now = timezone.now()
        if not self.is_active:
            return False
        if now < self.valid_from or now > self.valid_until:
            return False
        if self.max_uses and self.current_uses >= self.max_uses:
            return False
        return True
    
    def apply_discount(self, amount):
        """Применение скидки к сумме"""
        if not self.is_valid():
            return amount
        
        if self.discount_percent > 0:
            discount = amount * (self.discount_percent / 100)
            return max(Decimal('0.00'), amount - discount)
        elif self.discount_amount > 0:
            return max(Decimal('0.00'), amount - self.discount_amount)
        return amount
    
    def __str__(self):
        return f"{self.code} - {self.name}"


class Subscription(models.Model):
    """Модель подписки пользователя"""
    STATUS_CHOICES = [
        ('active', 'Активна'),
        ('suspended', 'Приостановлена'),
        ('cancelled', 'Отменена'),
        ('expired', 'Истекла'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.PROTECT, related_name='subscriptions')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    started_at = models.DateTimeField(auto_now_add=True)
    current_period_start = models.DateTimeField()
    current_period_end = models.DateTimeField()
    next_billing_date = models.DateTimeField()
    auto_renew = models.BooleanField(default=True)
    promotion = models.ForeignKey(Promotion, on_delete=models.SET_NULL, null=True, blank=True)
    cancelled_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'subscriptions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['next_billing_date']),
        ]
    
    def is_active(self):
        """Проверка активности подписки"""
        return self.status == 'active' and timezone.now() < self.current_period_end
    
    def renew_period(self):
        """Продлить период подписки (универсальный метод для billing_cycle_unit)"""
        # Старый конец становится началом нового периода
        new_period_start = self.current_period_end
        new_period_end = PeriodCalculator.calculate_period_end(new_period_start, self.plan)
        
        self.current_period_start = new_period_start
        self.current_period_end = new_period_end
        self.next_billing_date = new_period_end
        self.save()
        
        return new_period_end
    
    def cancel(self):
        """Отмена подписки"""
        self.status = 'cancelled'
        self.auto_renew = False
        self.cancelled_at = timezone.now()
        self.save()
    
    def suspend(self):
        """Приостановка подписки"""
        self.status = 'suspended'
        self.save()
    
    def activate(self):
        """Активация подписки"""
        self.status = 'active'
        self.save()
    
    def __str__(self):
        return f"{self.user.username} - {self.plan.name} ({self.status})"


class Transaction(models.Model):
    """Модель транзакции"""
    TYPE_CHOICES = [
        ('payment', 'Платеж'),
        ('refund', 'Возврат'),
        ('charge', 'Списание'),
        ('deposit', 'Пополнение'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'В обработке'),
        ('completed', 'Завершена'),
        ('failed', 'Неудачна'),
        ('refunded', 'Возвращена'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='transactions')
    subscription = models.ForeignKey(Subscription, on_delete=models.SET_NULL, null=True, blank=True, related_name='transactions')
    transaction_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='RUB')
    payment_id = models.CharField(max_length=255, unique=True, null=True, blank=True)  # ID платежа в платежной системе
    payment_method = models.CharField(max_length=50, default='balance')  # balance, yoomoney, etc.
    description = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)  # Дополнительные данные
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'transactions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'status']),
            models.Index(fields=['subscription', 'status']),
            models.Index(fields=['payment_id']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.transaction_type} - {self.amount} {self.currency} ({self.status})"


class Notification(models.Model):
    """Модель уведомления"""
    TYPE_CHOICES = [
        ('subscription_created', 'Подписка создана'),
        ('subscription_renewed', 'Подписка продлена'),
        ('subscription_cancelled', 'Подписка отменена'),
        ('payment_success', 'Платеж успешен'),
        ('payment_failed', 'Платеж неудачен'),
        ('subscription_expiring', 'Подписка истекает'),
        ('low_balance', 'Низкий баланс'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    notification_type = models.CharField(max_length=50, choices=TYPE_CHOICES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'is_read']),
        ]
    
    def __str__(self):
        return f"{self.user.username} - {self.notification_type}"

