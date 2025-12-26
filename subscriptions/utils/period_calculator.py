from datetime import timedelta
from django.utils import timezone
from dateutil.relativedelta import relativedelta

class PeriodCalculator:
    """Универсальный калькулятор периодов подписки"""
    
    @staticmethod
    def calculate_period_end(start_date, plan):
        """
        Рассчитать конец периода от указанной даты
        
        Args:
            start_date: Дата начала периода
            plan: Объект SubscriptionPlan с полями:
                  - billing_cycle_unit: 'minute', 'hour', 'day', 'week', 'month', 'year'
                  - billing_cycle_value: число
        
        Returns:
            datetime: Дата окончания периода
        """
        if not hasattr(plan, 'billing_cycle_unit'):
            # По умолчанию считаем дни для обратной совместимости
            return start_date + timedelta(days=plan.billing_cycle_value)
        
        unit = plan.billing_cycle_unit.lower()
        value = plan.billing_cycle_value
        
        if unit == 'minute' or unit == 'minutes':
            return start_date + timedelta(minutes=value)
        elif unit == 'hour' or unit == 'hours':
            return start_date + timedelta(hours=value)
        elif unit == 'day' or unit == 'days':
            return start_date + timedelta(days=value)
        elif unit == 'week' or unit == 'weeks':
            return start_date + timedelta(weeks=value)
        elif unit == 'month' or unit == 'months':
            return start_date + relativedelta(months=value)
        elif unit == 'year' or unit == 'years':
            return start_date + relativedelta(years=value)
        else:
            # По умолчанию дни
            return start_date + timedelta(days=value)
    
    @staticmethod
    def format_period_display(plan):
        """Форматировать отображение периода для UI"""
        if not hasattr(plan, 'billing_cycle_unit'):
            return f"{plan.billing_cycle_value} дн."
        
        unit = plan.billing_cycle_unit.lower()
        value = plan.billing_cycle_value
        
        # Правильные окончания для русского языка
        unit_display = {
            'minute': {1: 'минута', 2: 'минуты', 5: 'минут'},
            'minutes': {1: 'минута', 2: 'минуты', 5: 'минут'},
            'hour': {1: 'час', 2: 'часа', 5: 'часов'},
            'hours': {1: 'час', 2: 'часа', 5: 'часов'},
            'day': {1: 'день', 2: 'дня', 5: 'дней'},
            'days': {1: 'день', 2: 'дня', 5: 'дней'},
            'week': {1: 'неделя', 2: 'недели', 5: 'недель'},
            'weeks': {1: 'неделя', 2: 'недели', 5: 'недель'},
            'month': {1: 'месяц', 2: 'месяца', 5: 'месяцев'},
            'months': {1: 'месяц', 2: 'месяца', 5: 'месяцев'},
            'year': {1: 'год', 2: 'года', 5: 'лет'},
            'years': {1: 'год', 2: 'года', 5: 'лет'},
        }
        
        if unit in unit_display:
            # Определяем правильное окончание
            if value % 10 == 1 and value % 100 != 11:
                form = 1  # 1, 21, 31...
            elif 2 <= value % 10 <= 4 and not (12 <= value % 100 <= 14):
                form = 2  # 2-4, 22-24, 32-34...
            else:
                form = 5  # 0, 5-20, 25-30...
            
            return f"{value} {unit_display[unit][form]}"
        
        return f"{value} {unit}"