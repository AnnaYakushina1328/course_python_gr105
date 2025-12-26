from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    UserViewSet, SubscriptionPlanViewSet, SubscriptionViewSet,
    TransactionViewSet, PromotionViewSet, NotificationViewSet,
    AdminSubscriptionPlanViewSet, AdminPromotionViewSet
)

router = DefaultRouter()
router.register(r'users', UserViewSet, basename='user')
router.register(r'plans', SubscriptionPlanViewSet, basename='plan')
router.register(r'subscriptions', SubscriptionViewSet, basename='subscription')
router.register(r'transactions', TransactionViewSet, basename='transaction')
router.register(r'promotions', PromotionViewSet, basename='promotion')
router.register(r'notifications', NotificationViewSet, basename='notification')

# Административные endpoints
router.register(r'admin/plans', AdminSubscriptionPlanViewSet, basename='admin-plan')
router.register(r'admin/promotions', AdminPromotionViewSet, basename='admin-promotion')

urlpatterns = [
    path('', include(router.urls)),
]

