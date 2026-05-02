"""
Class views.
"""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters

from apps.classe.models import Class, Timetable
from apps.classe.serializers import ClassSerializer, TimetableSerializer
from apps.authentication.permissions import IsAdmin, IsTeacherOrAdmin


class ClassViewSet(viewsets.ModelViewSet):
    """Class management endpoints."""
    
    queryset = Class.objects.select_related('class_teacher')
    serializer_class = ClassSerializer
    pagination_class = None
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['grade_level', 'section', 'school_cycle', 'level_code', 'academic_track', 'academic_year']
    ordering_fields = ['grade_level', 'level_code', 'academic_track', 'section']

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return self.queryset.none()

        # Admin should see all classes; other roles limited to their school
        if user.role == 'ADMIN':
            return self.queryset

        if user.school:
            return self.queryset.filter(school=user.school)

        return self.queryset.none()
    
    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [IsAdmin()]
        return super().get_permissions()


class TimetableViewSet(viewsets.ModelViewSet):
    """Timetable management endpoints."""
    
    queryset = Timetable.objects.select_related('class_obj')
    serializer_class = TimetableSerializer
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    filterset_fields = ['class_obj']

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.school:
            return self.queryset.filter(class_obj__school=user.school)
        return self.queryset.none()
