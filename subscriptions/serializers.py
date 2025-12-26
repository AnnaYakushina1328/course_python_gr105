from rest_framework import serializers
from django.contrib.auth.password_validation import validate_password
from .models import User, SubscriptionPlan, Subscription, Transaction, Promotion, Notification


class UserSerializer(serializers.ModelSerializer):
    """Сериализатор пользователя"""
    is_admin = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'role', 'balance', 'date_joined', 'is_superuser', 'is_admin')
        read_only_fields = ('id', 'username', 'date_joined', 'is_superuser', 'is_admin')
    
    def get_is_admin(self, obj):
        return obj.is_admin()
    
    def validate_balance(self, value):
        """Валидация баланса - только для админов"""
        request = self.context.get('request')
        if request and request.user.is_admin():
            return value
        # Для обычных пользователей баланс остаётся read-only
        if self.instance:
            return self.instance.balance
        return value


class UserRegistrationSerializer(serializers.ModelSerializer):
    """Сериализатор для регистрации пользователя"""
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)
    
    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password_confirm', 'role')
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError("Пароли не совпадают")
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        password = validated_data.pop('password')
        user = User.objects.create_user(password=password, **validated_data)
        return user


class SubscriptionPlanSerializer(serializers.ModelSerializer):
    """Сериализатор тарифного плана"""
    class Meta:
        model = SubscriptionPlan
        fields = '__all__'


class PromotionSerializer(serializers.ModelSerializer):
    """Сериализатор промо-кода"""
    is_valid = serializers.SerializerMethodField()
    
    class Meta:
        model = Promotion
        fields = '__all__'
    
    def get_is_valid(self, obj):
        return obj.is_valid()


class SubscriptionSerializer(serializers.ModelSerializer):
    """Сериализатор подписки"""
    plan = SubscriptionPlanSerializer(read_only=True)
    plan_id = serializers.IntegerField(write_only=True, required=False)
    user = UserSerializer(read_only=True)
    is_active = serializers.SerializerMethodField()
    
    class Meta:
        model = Subscription
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at', 'started_at')
    
    def get_is_active(self, obj):
        return obj.is_active()


class CreateSubscriptionSerializer(serializers.Serializer):
    """Сериализатор для создания подписки"""
    plan_id = serializers.IntegerField()
    promotion_code = serializers.CharField(required=False, allow_blank=True)


class TransactionSerializer(serializers.ModelSerializer):
    """Сериализатор транзакции"""
    user = UserSerializer(read_only=True)
    subscription = SubscriptionSerializer(read_only=True)
    
    class Meta:
        model = Transaction
        fields = '__all__'
        read_only_fields = ('id', 'created_at', 'updated_at')


class RefundSerializer(serializers.Serializer):
    """Сериализатор для возврата средств"""
    transaction_id = serializers.UUIDField()
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, required=False, allow_null=True)
    reason = serializers.CharField(required=False, allow_blank=True)


class NotificationSerializer(serializers.ModelSerializer):
    """Сериализатор уведомления"""
    class Meta:
        model = Notification
        fields = '__all__'
        read_only_fields = ('id', 'created_at')


class DepositSerializer(serializers.Serializer):
    """Сериализатор для пополнения баланса"""
    amount = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0.01)

