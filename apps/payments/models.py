"""
Payments app models.
"""

from django.db import models
from core.mixins import TenantMixin
from django.conf import settings


class FeeStructure(models.Model):
    """Fee structure for a class."""
    
    class_obj = models.ForeignKey(
        'classe.Class',
        on_delete=models.CASCADE,
        related_name='fee_structures'
    )
    academic_year = models.CharField(max_length=9)
    tuition_fee = models.DecimalField(max_digits=10, decimal_places=2)
    registration_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    examination_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    miscellaneous_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Nouvelles tranches
    tranche1_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tranche2_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    tranche3_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    total_fee = models.DecimalField(max_digits=10, decimal_places=2)
    
    class Meta:
        db_table = 'fee_structures'
        unique_together = ['class_obj', 'academic_year']
    
    def __str__(self):
        return f"Fee Structure - {self.class_obj.name} ({self.academic_year})"


class Invoice(models.Model):
    """Student invoice for payment."""
    
    student = models.ForeignKey(
        'student.Student',
        on_delete=models.CASCADE,
        related_name='invoices'
    )
    invoice_number = models.CharField(max_length=20, unique=True)
    academic_year = models.CharField(max_length=9)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    issue_date = models.DateField(auto_now_add=True)
    due_date = models.DateField()
    status = models.CharField(
        max_length=20,
        choices=[
            ('PENDING', 'Pending'),
            ('PARTIAL', 'Partially Paid'),
            ('PAID', 'Paid'),
            ('OVERDUE', 'Overdue'),
        ],
        default='PENDING'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'invoices'
        ordering = ['-issue_date']
    
    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.student.matricule}"


class Payment(TenantMixin):
    """Payment record for an invoice."""
    
    PAYMENT_METHODS = [
        ('CASH', 'Cash'),
        ('BANK_TRANSFER', 'Bank Transfer'),
        ('CARD', 'Credit/Debit Card'),
        ('ONLINE', 'Online Payment'),
        ('CHEQUE', 'Cheque'),
    ]
    
    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.CASCADE,
        related_name='payments'
    )
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    transaction_id = models.CharField(max_length=100, unique=True)
    payment_date = models.DateField(auto_now_add=True)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'payments'
        ordering = ['-payment_date']
    
    def __str__(self):
        return f"Payment of {self.amount_paid} for {self.invoice.invoice_number}"


class Expense(models.Model):
    """School expense record."""
    
    category = models.CharField(max_length=50)
    description = models.TextField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    date = models.DateField()
    reference_number = models.CharField(max_length=50)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        limit_choices_to={'role': 'ADMIN'}
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'expenses'
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.category} - {self.amount}"
