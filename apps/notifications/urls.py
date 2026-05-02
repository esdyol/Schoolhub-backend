"""
Notification URL configuration.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.notifications import views

router = DefaultRouter()
router.register(r'', views.NotificationViewSet, basename='notification')
router.register(r'logs', views.EmailLogViewSet, basename='email-log')

urlpatterns = [
    path('send-announcement/', views.SendAnnouncementView.as_view(), name='send-announcement'),
    path('', include(router.urls)),
]

