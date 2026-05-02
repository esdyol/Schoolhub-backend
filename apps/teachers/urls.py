"""
Teacher URL configuration.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.teachers import views

router = DefaultRouter()
router.register(r'assignments', views.SubjectAssignmentViewSet, basename='subject-assignment')
router.register(r'', views.TeacherViewSet, basename='teacher')

urlpatterns = [
    path('', include(router.urls)),
]
