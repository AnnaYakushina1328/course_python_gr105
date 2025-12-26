"""
Middleware для обработки ошибок и логирования
"""
import logging
from django.http import JsonResponse
from django.db import transaction

logger = logging.getLogger(__name__)


class DisableCSRFForAPI:
    """Middleware для отключения CSRF проверки для API endpoints"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        # Отключаем CSRF для всех API endpoints
        if request.path.startswith('/api/'):
            setattr(request, '_dont_enforce_csrf_checks', True)
        return self.get_response(request)


class TransactionErrorMiddleware:
    """Middleware для обработки ошибок транзакций БД"""
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        try:
            response = self.get_response(request)
            return response
        except transaction.TransactionManagementError as e:
            logger.error(f"Transaction error: {str(e)}", exc_info=True)
            return JsonResponse(
                {'error': 'Ошибка обработки транзакции. Попробуйте позже.'},
                status=500
            )

