"""
Payment URL configuration.
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter

from apps.payments import views

router = DefaultRouter()
router.register(r'fees', views.FeeStructureViewSet, basename='fee-structure')
router.register(r'invoices', views.InvoiceViewSet, basename='invoice')
router.register(r'payments', views.PaymentViewSet, basename='payment')
router.register(r'expenses', views.ExpenseViewSet, basename='expense')

urlpatterns = [
    path('dashboard/', views.accountant_dashboard, name='accountant-dashboard'),
    path('students-status/', views.students_payment_status, name='students-payment-status'),
    path('record/', views.record_payment, name='record-payment'),
    path('', include(router.urls)),
]
