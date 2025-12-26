from rest_framework import permissions


class IsAdminOrReadOnly(permissions.BasePermission):
    """Разрешение: администратор может все, остальные только чтение"""
    
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return request.user and request.user.is_authenticated
        return request.user and request.user.is_authenticated and request.user.is_admin()


class IsAdmin(permissions.BasePermission):
    """Разрешение: только администратор"""
    
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_admin()

