"""
Payment serializers.
"""

from rest_framework import serializers
from apps.payments.models import FeeStructure, Invoice, Payment, Expense


class FeeStructureSerializer(serializers.ModelSerializer):
    """Serializer for FeeStructure model."""
    class_name = serializers.CharField(source='class_obj.name', read_only=True)
    
    class Meta:
        model = FeeStructure
        fields = [
            'id', 'class_obj', 'class_name', 'academic_year', 'tuition_fee',
            'registration_fee', 'examination_fee', 'miscellaneous_fee',
            'tranche1_amount', 'tranche2_amount', 'tranche3_amount',
            'total_fee'
        ]
        read_only_fields = ['id']


class InvoiceSerializer(serializers.ModelSerializer):
    """Serializer for Invoice model."""

    student_name = serializers.SerializerMethodField()
    student_matricule = serializers.SerializerMethodField()
    
    class Meta:
        model = Invoice
        fields = [
            'id', 'student', 'invoice_number', 'academic_year',
            'amount', 'issue_date', 'due_date', 'status', 'student_name', 'student_matricule'
        ]
        read_only_fields = ['id', 'invoice_number', 'issue_date']

    def get_student_name(self, obj):
        return obj.student.user.get_full_name() or obj.student.user.username

    def get_student_matricule(self, obj):
        return obj.student.matricule


class PaymentSerializer(serializers.ModelSerializer):
    """Serializer for Payment model."""

    invoice_number = serializers.SerializerMethodField()
    invoice_status = serializers.SerializerMethodField()
    student_name = serializers.SerializerMethodField()
    
    class Meta:
        model = Payment
        fields = [
            'id', 'invoice', 'amount_paid', 'payment_method',
            'transaction_id', 'payment_date', 'notes',
            'invoice_number', 'invoice_status', 'student_name'
        ]
        read_only_fields = ['id', 'payment_date']

    def get_invoice_number(self, obj):
        return obj.invoice.invoice_number

    def get_invoice_status(self, obj):
        return obj.invoice.status

    def get_student_name(self, obj):
        student = getattr(obj.invoice, 'student', None)
        if not student:
            return None
        return student.user.get_full_name() or student.user.username


class ExpenseSerializer(serializers.ModelSerializer):
    """Serializer for Expense model."""
    
    class Meta:
        model = Expense
        fields = [
            'id', 'category', 'description', 'amount', 'date',
            'reference_number', 'approved_by'
        ]
        read_only_fields = ['id']
