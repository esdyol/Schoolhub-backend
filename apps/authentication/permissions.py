"""
Authentication permissions.
"""

from rest_framework.permissions import BasePermission


class IsAdmin(BasePermission):
    """Permission for admin users."""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'ADMIN'


class IsTeacher(BasePermission):
    """Permission for teacher users."""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'TEACHER'


class IsStudent(BasePermission):
    """Permission for student users."""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'STUDENT'


class IsParent(BasePermission):
    """Permission for parent users."""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'PARENT'


class IsAdminOrReadOnly(BasePermission):
    """Permission for admin or read-only access."""
    
    def has_permission(self, request, view):
        if request.method in ['GET', 'HEAD', 'OPTIONS']:
            return True
        return request.user.is_authenticated and request.user.role == 'ADMIN'


class IsTeacherOrAdmin(BasePermission):
    """Permission for teachers and admins."""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['TEACHER', 'ADMIN']


class IsAccountantOrAdmin(BasePermission):
    """Permission for accountants and admins."""
    
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ['ACCOUNTANT', 'ADMIN']

perms_map = {
        'GET': ['%(app_label)s.view_%(model_name)s'],
        'OPTIONS': [],
        'HEAD': [],
        'POST': ['%(app_label)s.add_%(model_name)s'],
        'PUT': ['%(app_label)s.change_%(model_name)s'],
        'PATCH': ['%(app_label)s.change_%(model_name)s'],
        'DELETE': ['%(app_label)s.delete_%(model_name)s'],
    }