"""
Grade URL configuration.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.grades import views

router = DefaultRouter()
router.register(r'exams', views.ExamViewSet, basename='exam')
router.register(r'grades', views.GradeViewSet, basename='grade')
router.register(r'reports', views.ReportCardViewSet, basename='report-card')
router.register(r'bulletins/availability', views.BulletinAvailabilityViewSet, basename='bulletin-availability')
router.register(r'completion', views.SubjectTermCompletionViewSet, basename='completion')

urlpatterns = [
    path('', include(router.urls)),
    path('bulletins/download/<int:student_id>/', views.BulletinDownloadView.as_view(), name='bulletin-download'),
    path('bulletins/status/', views.BulletinStatusView.as_view(), name='bulletin-status'),
]

