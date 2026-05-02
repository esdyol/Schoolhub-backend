from rest_framework import permissions

class IsAdmin(permissions.BasePermission):
    """
    Allow access only to administrators.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'ADMIN')

class IsStaff(permissions.BasePermission):
    """
    Allow access only to staff members.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and (request.user.role == 'STAFF' or request.user.role == 'ADMIN'))

class IsStudent(permissions.BasePermission):
    """
    Allow access only to students.
    """
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.role == 'STUDENT')

class HasSchoolAccess(permissions.BasePermission):
    """
    Ensure the user belongs to the school they are trying to access.
    """
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Check if the object has a 'school' attribute
        if hasattr(obj, 'school'):
            return obj.school == request.user.school
        
        # If it's the school model itself
        if hasattr(obj, 'id') and hasattr(request.user, 'school'):
            return obj == request.user.school
            
        return False
