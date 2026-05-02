"""
Subject URL configuration.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.subjects import views

router = DefaultRouter()
router.register(r'', views.SubjectViewSet, basename='subject')
router.register(r'assignments', views.SubjectClassAssignmentViewSet, basename='subject-class-assignment')

urlpatterns = [
    path('', include(router.urls)),
]
