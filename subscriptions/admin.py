from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import User, SubscriptionPlan, Subscription, Transaction, Promotion, Notification


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'balance', 'is_active', 'date_joined')
    list_filter = ('role', 'is_active', 'is_staff', 'is_superuser')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('Дополнительная информация', {'fields': ('role', 'balance')}),
    )


@admin.register(SubscriptionPlan)
class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'billing_cycle_value', 'billing_cycle_unit', 'is_active', 'created_at')
    list_filter = ('is_active'),
    search_fields = ('name', 'description')


@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'discount_percent', 'discount_amount', 'valid_from', 'valid_until', 'is_active', 'current_uses', 'max_uses')
    list_filter = ('is_active', 'valid_from', 'valid_until')
    search_fields = ('code', 'name')
    filter_horizontal = ('applicable_plans',)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'plan', 'status', 'current_period_start', 'current_period_end', 'next_billing_date', 'auto_renew', 'created_at')
    list_filter = ('status', 'auto_renew', 'plan')
    search_fields = ('user__username', 'user__email', 'plan__name')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('user', 'transaction_type', 'status', 'amount', 'currency', 'payment_method', 'created_at')
    list_filter = ('transaction_type', 'status', 'payment_method')
    search_fields = ('user__username', 'payment_id', 'description')
    readonly_fields = ('id', 'created_at', 'updated_at')


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ('user', 'notification_type', 'title', 'is_read', 'created_at')
    list_filter = ('notification_type', 'is_read')
    search_fields = ('user__username', 'title', 'message')
    readonly_fields = ('created_at',)

