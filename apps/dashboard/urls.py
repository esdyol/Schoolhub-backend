from django.urls import path
from .views import DashboardStatsView, FullBackendStatsView

urlpatterns = [
    path('', DashboardStatsView.as_view(), name='dashboard-stats'),
    path('full/', FullBackendStatsView.as_view(), name='dashboard-full-stats'),
]
