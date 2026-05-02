"""
Class URL configuration.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.classe import views

router = DefaultRouter()
router.register(r'', views.ClassViewSet, basename='class')
router.register(r'timetables', views.TimetableViewSet, basename='timetable')

urlpatterns = [
    path('', include(router.urls)),
]
