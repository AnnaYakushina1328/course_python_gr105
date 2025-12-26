from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db import transaction as db_transaction
from django.db.models import F
from django.utils import timezone
from django.contrib.auth import authenticate, login
from .models import User, SubscriptionPlan, Subscription, Transaction, Promotion, Notification
from .serializers import (
    UserSerializer, UserRegistrationSerializer, SubscriptionPlanSerializer,
    SubscriptionSerializer, CreateSubscriptionSerializer, TransactionSerializer,
    RefundSerializer, NotificationSerializer, DepositSerializer, PromotionSerializer
)
from .services.subscription_service import SubscriptionService
from .services.refund_service import RefundService
from .permissions import IsAdminOrReadOnly, IsAdmin
import logging

logger = logging.getLogger(__name__)


class UserViewSet(viewsets.ModelViewSet):
    """ViewSet для управления пользователями"""
    queryset = User.objects.all()
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Пользователи видят только себя, администраторы - всех
        if self.request.user.is_admin():
            return User.objects.all()
        return User.objects.filter(pk=self.request.user.pk)
    
    def get_serializer_context(self):
        """Добавляем request в контекст сериализатора"""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context
    
    def update(self, request, *args, **kwargs):
        """Обновление пользователя - только для админов или самого пользователя"""
        instance = self.get_object()
        
        # Проверка прав: админ может редактировать всех, пользователь - только себя
        if not request.user.is_admin() and instance.pk != request.user.pk:
            return Response(
                {'error': 'У вас нет прав на редактирование этого пользователя'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Если админ редактирует баланс, разрешаем это
        partial = kwargs.pop('partial', False)
        serializer = self.get_serializer(instance, data=request.data, partial=partial)
        serializer.is_valid(raise_exception=True)
        self.perform_update(serializer)
        
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'], permission_classes=[])
    def register(self, request):
        """Регистрация нового пользователя"""
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['post'], permission_classes=[])
    def login(self, request):
        """Вход в систему (создание сессии)"""
        username = request.data.get('username')
        password = request.data.get('password')
        
        if not username or not password:
            return Response(
                {'error': 'Необходимо указать username и password'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        user = authenticate(request, username=username, password=password)
        
        if user is not None:
            if user.is_active:
                login(request, user)
                return Response({
                    'success': True,
                    'user': UserSerializer(user).data
                })
            else:
                return Response(
                    {'error': 'Аккаунт деактивирован'},
                    status=status.HTTP_403_FORBIDDEN
                )
        else:
            return Response(
                {'error': 'Неверный логин или пароль'},
                status=status.HTTP_401_UNAUTHORIZED
            )
    
    @action(detail=False, methods=['get'])
    def me(self, request):
        """Получение информации о текущем пользователе"""
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    
    @action(detail=False, methods=['post'], permission_classes=[])
    def logout(self, request):
        """Выход из системы"""
        from django.contrib.auth import logout
        logout(request)
        return Response({'success': True})
    
    @action(detail=False, methods=['post'])
    def deposit(self, request):
        """Пополнение баланса"""
        serializer = DepositSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        amount = serializer.validated_data['amount']
        
        try:
            with db_transaction.atomic():
                user = User.objects.select_for_update().get(pk=request.user.pk)

                old_balance = float(user.balance)
                user.balance = F('balance') + amount
                user.save(update_fields=['balance'])
                
                user.refresh_from_db()
                
                # Создание транзакции
                transaction_obj = Transaction.objects.create(
                    user=user,
                    transaction_type='deposit',
                    amount=amount,
                    status='completed',
                    description=f'Пополнение баланса на {amount} руб.',
                    payment_method='manual'
                )
                
                logger.info(f"Balance deposited: user={user.username}, amount={amount}, old_balance={old_balance}, new_balance={user.balance}")
                
                return Response({
                    'success': True,
                    'balance': float(user.balance),
                    'transaction': TransactionSerializer(transaction_obj).data
                })
        except Exception as e:
            logger.error(f"Error depositing balance: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Ошибка пополнения баланса: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class SubscriptionPlanViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для просмотра тарифных планов"""
    queryset = SubscriptionPlan.objects.filter(is_active=True)
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [IsAuthenticated]


class SubscriptionViewSet(viewsets.ModelViewSet):
    """ViewSet для управления подписками"""
    serializer_class = SubscriptionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Пользователи видят только свои подписки, администраторы - все
        if self.request.user.is_admin():
            return Subscription.objects.all().select_related('user', 'plan', 'promotion')
        return Subscription.objects.filter(user=self.request.user).select_related('plan', 'promotion')
    
    @action(detail=False, methods=['post'])
    def create_subscription(self, request):
        """Создание новой подписки"""
        serializer = CreateSubscriptionSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            plan = SubscriptionPlan.objects.get(pk=serializer.validated_data['plan_id'], is_active=True)
        except SubscriptionPlan.DoesNotExist:
            return Response(
                {'error': 'Тарифный план не найден'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        promotion_code = serializer.validated_data.get('promotion_code')
        
        service = SubscriptionService()
        result = service.create_subscription(
            user=request.user,
            plan=plan,
            promotion_code=promotion_code
        )
        
        if result['success']:
            result['subscription'].user.refresh_from_db()
            return Response(
                {
                    'success': True,
                    'subscription': SubscriptionSerializer(result['subscription']).data,
                    'transaction': TransactionSerializer(result['transaction']).data
                },
                status=status.HTTP_201_CREATED
            )
        else:
            return Response(
                {'error': result.get('error', 'Ошибка создания подписки')},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Отмена подписки"""
        subscription = self.get_object()
        
        # Проверка прав доступа
        if not request.user.is_admin() and subscription.user != request.user:
            return Response(
                {'error': 'У вас нет прав на отмену этой подписки'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        service = SubscriptionService()
        result = service.cancel_subscription(subscription)
        
        if result['success']:
            return Response({
                'success': True,
                'subscription': SubscriptionSerializer(result['subscription']).data
            })
        else:
            return Response(
                {'error': result.get('error', 'Ошибка отмены подписки')},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    @action(detail=True, methods=['post'])
    def toggle_auto_renew(self, request, pk=None):
        """Переключение автопродления"""
        subscription = self.get_object()
        
        if not request.user.is_admin() and subscription.user != request.user:
            return Response(
                {'error': 'У вас нет прав на изменение этой подписки'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        subscription.auto_renew = not subscription.auto_renew
        subscription.save()
        
        return Response({
            'success': True,
            'auto_renew': subscription.auto_renew,
            'subscription': SubscriptionSerializer(subscription).data
        })


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для просмотра транзакций"""
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        # Пользователи видят только свои транзакции, администраторы - все
        if self.request.user.is_admin():
            return Transaction.objects.all().select_related('user', 'subscription')
        return Transaction.objects.filter(user=self.request.user).select_related('subscription')
    
    @action(detail=False, methods=['post'])
    def refund(self, request):
        """Возврат средств"""
        serializer = RefundSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            transaction = Transaction.objects.get(pk=serializer.validated_data['transaction_id'])
        except Transaction.DoesNotExist:
            return Response(
                {'error': 'Транзакция не найдена'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Проверка прав доступа
        if not request.user.is_admin() and transaction.user != request.user:
            return Response(
                {'error': 'У вас нет прав на возврат по этой транзакции'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        service = RefundService()
        result = service.process_refund(
            transaction=transaction,
            amount=serializer.validated_data.get('amount'),
            reason=serializer.validated_data.get('reason', '')
        )
        
        if result['success']:
            return Response({
                'success': True,
                'refund_transaction': TransactionSerializer(result['refund_transaction']).data
            })
        else:
            return Response(
                {'error': result.get('error', 'Ошибка обработки возврата')},
                status=status.HTTP_400_BAD_REQUEST
            )


class PromotionViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для просмотра промо-кодов"""
    queryset = Promotion.objects.filter(is_active=True)
    serializer_class = PromotionSerializer
    permission_classes = [IsAuthenticated]
    
    @action(detail=False, methods=['get'], url_path='validate/(?P<code>[^/.]+)')
    def validate_code(self, request, code=None):
        """Проверка валидности промо-кода"""
        try:
            promotion = Promotion.objects.get(code=code)
            is_valid = promotion.is_valid()
            
            return Response({
                'code': code,
                'is_valid': is_valid,
                'promotion': PromotionSerializer(promotion).data if is_valid else None,
                'error': None if is_valid else 'Промо-код недействителен или истек'
            })
        except Promotion.DoesNotExist:
            return Response({
                'code': code,
                'is_valid': False,
                'promotion': None,
                'error': 'Промо-код не найден'
            })


class NotificationViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet для управления уведомлениями"""
    serializer_class = NotificationSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return Notification.objects.filter(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def mark_read(self, request, pk=None):
        """Отметка уведомления как прочитанного"""
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response(NotificationSerializer(notification).data)
    
    @action(detail=False, methods=['post'])
    def mark_all_read(self, request):
        """Отметка всех уведомлений как прочитанных"""
        Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
        return Response({'success': True})
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Количество непрочитанных уведомлений"""
        count = Notification.objects.filter(user=request.user, is_read=False).count()
        return Response({'count': count})


# Административные endpoints
class AdminSubscriptionPlanViewSet(viewsets.ModelViewSet):
    """ViewSet для управления тарифными планами (только для администраторов)"""
    queryset = SubscriptionPlan.objects.all()
    serializer_class = SubscriptionPlanSerializer
    permission_classes = [IsAdmin]


class AdminPromotionViewSet(viewsets.ModelViewSet):
    """ViewSet для управления промо-кодами (только для администраторов)"""
    queryset = Promotion.objects.all()
    serializer_class = PromotionSerializer
    permission_classes = [IsAdmin]

