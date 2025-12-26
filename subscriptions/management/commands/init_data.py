# Команда для создания начальных данных (тарифные планы, промо-коды)

from django.core.management.base import BaseCommand
from subscriptions.models import SubscriptionPlan, Promotion
from decimal import Decimal
from django.utils import timezone
from datetime import timedelta


class Command(BaseCommand):
    help = 'Создание начальных данных: тарифные планы и промо-коды'

    def handle(self, *args, **options):
        self.stdout.write('Создание тарифных планов...')
        
        # Создание тарифных планов
        plans_data = [
            {
                'name': 'Базовый',
                'description': 'Базовый тариф для начинающих',
                'price': Decimal('299.00'),
                'billing_cycle_value': 30, 
                'billing_cycle_unit': 'days',
                'features': {
                    'storage_gb': 10,
                    'max_projects': 3,
                    'support': 'email'
                }
            },
            {
                'name': 'Профессиональный',
                'description': 'Профессиональный тариф для активных пользователей',
                'price': Decimal('599.00'),
                'billing_cycle_value': 30, 
                'billing_cycle_unit': 'days',
                'features': {
                    'storage_gb': 50,
                    'max_projects': 10,
                    'support': 'priority'
                }
            },
            {
                'name': 'Бизнес',
                'description': 'Бизнес-тариф для команд',
                'price': Decimal('1299.00'),
                'billing_cycle_value': 30, 
                'billing_cycle_unit': 'days',
                'features': {
                    'storage_gb': 200,
                    'max_projects': -1,  # Без ограничений
                    'support': '24/7'
                }
            },
        ]
        
        for plan_data in plans_data:
            plan, created = SubscriptionPlan.objects.get_or_create(
                name=plan_data['name'],
                defaults=plan_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Создан план: {plan.name}'))
            else:
                self.stdout.write(self.style.WARNING(f'→ План уже существует: {plan.name}'))
        
        self.stdout.write('\nСоздание промо-кодов...')
        
        # Создание промо-кодов
        promotions_data = [
            {
                'code': 'WELCOME2024',
                'name': 'Приветственный бонус',
                'description': 'Скидка 20% для новых пользователей',
                'discount_percent': Decimal('20.00'),
                'valid_from': timezone.now(),
                'valid_until': timezone.now() + timedelta(days=365),
                'max_uses': 1000,
            },
            {
                'code': 'SUMMER50',
                'name': 'Летняя акция',
                'description': 'Скидка 50% на первый месяц',
                'discount_percent': Decimal('50.00'),
                'valid_from': timezone.now(),
                'valid_until': timezone.now() + timedelta(days=90),
                'max_uses': 500,
            },
            {
                'code': 'FIXED500',
                'name': 'Фиксированная скидка',
                'description': 'Скидка 500 рублей',
                'discount_amount': Decimal('500.00'),
                'valid_from': timezone.now(),
                'valid_until': timezone.now() + timedelta(days=180),
                'max_uses': 200,
            },
        ]
        
        for promo_data in promotions_data:
            promotion, created = Promotion.objects.get_or_create(
                code=promo_data['code'],
                defaults=promo_data
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'✓ Создан промо-код: {promotion.code}'))
            else:
                self.stdout.write(self.style.WARNING(f'→ Промо-код уже существует: {promotion.code}'))
        
        self.stdout.write(self.style.SUCCESS('\n✓ Начальные данные успешно созданы!'))

