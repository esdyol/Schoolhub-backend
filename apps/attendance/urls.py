from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.attendance import views

router = DefaultRouter()
router.register(r'', views.AttendanceRecordViewSet, basename='attendance-record')

urlpatterns = [
    path('', include(router.urls)),
]
