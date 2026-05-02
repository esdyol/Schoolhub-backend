"""
Payment admin configuration.
"""

from django.contrib import admin
from apps.payments.models import FeeStructure, Invoice, Payment, Expense


@admin.register(FeeStructure)
class FeeStructureAdmin(admin.ModelAdmin):
    list_display = ['class_obj', 'academic_year', 'total_fee']
    list_filter = ['academic_year']


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ['invoice_number', 'student', 'amount', 'status', 'due_date']
    list_filter = ['status', 'academic_year', 'due_date']
    search_fields = ['invoice_number', 'student__student_id']


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ['invoice', 'amount_paid', 'payment_method', 'payment_date']
    list_filter = ['payment_method', 'payment_date']
    search_fields = ['transaction_id']


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ['category', 'amount', 'date', 'approved_by']
    list_filter = ['category', 'date']
    search_fields = ['reference_number']
