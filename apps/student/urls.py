from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.student import views
from apps.student.views_dashboard import StudentDashboardView, DashboardStatsView, ParentChildrenView
from apps.student.views_transition import year_transition_data, year_transition_process

router = DefaultRouter()
router.register(r'', views.StudentViewSet, basename='student')
router.register(r'enrollments', views.EnrollmentViewSet, basename='enrollment')

urlpatterns = [
    path('dashboard-stats/', DashboardStatsView.as_view(), name='dashboard-stats'),
    path('dashboard/', StudentDashboardView.as_view(), name='student-dashboard'),
    path('parents/children/', ParentChildrenView.as_view(), name='parent-children'),
    path('transition/data/', year_transition_data, name='year-transition-data'),
    path('transition/process/', year_transition_process, name='year-transition-process'),
    path('', include(router.urls)),
]