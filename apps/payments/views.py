"""
Payment views.
"""

from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import api_view, permission_classes as perm_classes
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters
from django.db.models import Sum, Count, Q
from django.utils import timezone

from apps.payments.models import FeeStructure, Invoice, Payment, Expense
from apps.payments.serializers import (
    FeeStructureSerializer, InvoiceSerializer, PaymentSerializer, ExpenseSerializer
)
from apps.authentication.permissions import IsAdmin, IsTeacherOrAdmin, IsAccountantOrAdmin


class FeeStructureViewSet(viewsets.ModelViewSet):
    """Fee structure management endpoints."""
    
    queryset = FeeStructure.objects.select_related('class_obj')
    serializer_class = FeeStructureSerializer
    permission_classes = [IsAuthenticated]
    filterset_fields = ['class_obj', 'academic_year']
    
    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            return [IsAccountantOrAdmin()]
        return super().get_permissions()


class InvoiceViewSet(viewsets.ModelViewSet):
    """Invoice management endpoints."""
    
    queryset = Invoice.objects.select_related('student', 'student__user')
    serializer_class = InvoiceSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'academic_year', 'status']
    ordering_fields = ['issue_date', 'due_date']

    def get_queryset(self):
        queryset = self.queryset
        user = self.request.user
        if user.is_authenticated and user.role not in ['ADMIN', 'ACCOUNTANT']:
            if user.school:
                queryset = queryset.filter(student__school=user.school)
            else:
                return queryset.none()
        return queryset
    
    def get_permissions(self):
        if self.action in ['create']:
            return [IsAccountantOrAdmin()]
        if self.action in ['update', 'destroy', 'partial_update']:
            return [IsAccountantOrAdmin()]
        return super().get_permissions()


class PaymentViewSet(viewsets.ModelViewSet):
    """Payment processing endpoints."""
    
    queryset = Payment.objects.select_related('invoice', 'invoice__student', 'invoice__student__user')
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['invoice', 'payment_method']
    ordering_fields = ['payment_date']

    def get_queryset(self):
        queryset = self.queryset
        user = self.request.user
        if user.is_authenticated and user.role not in ['ADMIN', 'ACCOUNTANT']:
            if user.school:
                queryset = queryset.filter(invoice__student__school=user.school)
            else:
                return queryset.none()
        return queryset
    
    def get_permissions(self):
        if self.action in ['create']:
            return [IsAccountantOrAdmin()]
        if self.action in ['update', 'destroy', 'partial_update']:
            return [IsAccountantOrAdmin()]
        return super().get_permissions()


class ExpenseViewSet(viewsets.ModelViewSet):
    """Expense management endpoints."""
    
    queryset = Expense.objects.select_related('approved_by')
    serializer_class = ExpenseSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['category', 'date']
    ordering_fields = ['date']


@api_view(['GET'])
@perm_classes([IsAccountantOrAdmin])
def accountant_dashboard(request):
    """Dashboard stats for the accountant."""
    user = request.user
    school = user.school
    academic_year = request.query_params.get('academic_year', '2025-2026')
    today = timezone.localdate()

    # Total collected this year
    total_collected = Payment.objects.filter(
        invoice__student__school=school,
        invoice__academic_year=academic_year,
    ).aggregate(total=Sum('amount_paid'))['total'] or 0

    # Total collected today
    today_collected = Payment.objects.filter(
        invoice__student__school=school,
        invoice__academic_year=academic_year,
        payment_date=today,
    ).aggregate(total=Sum('amount_paid'))['total'] or 0

    # Invoice stats
    invoice_stats = Invoice.objects.filter(
        student__school=school,
        academic_year=academic_year,
    ).aggregate(
        total_invoiced=Sum('amount'),
        total_count=Count('id'),
        paid_count=Count('id', filter=Q(status='PAID')),
        partial_count=Count('id', filter=Q(status='PARTIAL')),
        pending_count=Count('id', filter=Q(status='PENDING')),
        overdue_count=Count('id', filter=Q(status='OVERDUE')),
    )

    total_invoiced = invoice_stats['total_invoiced'] or 0
    unpaid = float(total_invoiced) - float(total_collected)

    # Recent payments (last 10)
    recent_payments = Payment.objects.filter(
        invoice__student__school=school,
        invoice__academic_year=academic_year,
    ).select_related(
        'invoice__student__user'
    ).order_by('-payment_date', '-created_at')[:10]

    recent_list = []
    for p in recent_payments:
        student = p.invoice.student
        recent_list.append({
            'id': p.id,
            'student_name': student.user.get_full_name() or student.user.username,
            'matricule': student.matricule,
            'amount': float(p.amount_paid),
            'method': p.get_payment_method_display() if hasattr(p, 'get_payment_method_display') else p.payment_method,
            'date': str(p.payment_date),
            'invoice_number': p.invoice.invoice_number,
        })

    # Fee structures count
    fee_count = FeeStructure.objects.filter(
        class_obj__school=school,
        academic_year=academic_year,
    ).count()

    return Response({
        'academic_year': academic_year,
        'total_collected': float(total_collected),
        'today_collected': float(today_collected),
        'total_invoiced': float(total_invoiced),
        'unpaid': max(0, unpaid),
        'invoice_stats': {
            'total': invoice_stats['total_count'] or 0,
            'paid': invoice_stats['paid_count'] or 0,
            'partial': invoice_stats['partial_count'] or 0,
            'pending': invoice_stats['pending_count'] or 0,
            'overdue': invoice_stats['overdue_count'] or 0,
        },
        'recent_payments': recent_list,
        'fee_structures_count': fee_count,
        'collection_rate': round((float(total_collected) / float(total_invoiced) * 100), 1) if total_invoiced else 0,
    })


@api_view(['GET'])
@perm_classes([IsAccountantOrAdmin])
def students_payment_status(request):
    """List all students with their payment status for a given class and year."""
    from apps.student.models import Student
    from apps.classe.models import Class as Classe
    from decimal import Decimal

    user = request.user
    school = user.school
    academic_year = request.query_params.get('academic_year', '2025-2026')
    class_id = request.query_params.get('class_id')

    # Return list of classes if no class_id specified
    if not class_id:
        classes = Classe.objects.filter(
            school=school, academic_year=academic_year
        ).order_by('name').values('id', 'name', 'grade_level')
        return Response({'classes': list(classes)})

    # Get fee structure for this class
    fee = FeeStructure.objects.filter(
        class_obj_id=class_id, academic_year=academic_year
    ).first()

    fee_data = None
    if fee:
        fee_data = {
            'registration_fee': float(fee.registration_fee),
            'tranche1': float(fee.tranche1_amount),
            'tranche2': float(fee.tranche2_amount),
            'tranche3': float(fee.tranche3_amount),
            'total': float(fee.registration_fee + fee.tranche1_amount + fee.tranche2_amount + fee.tranche3_amount),
        }

    # Get students in this class
    students = Student.objects.filter(
        classe_actuelle_id=class_id, is_active=True
    ).select_related('user').order_by('user__last_name', 'user__first_name')

    result = []
    for s in students:
        # Sum of all payments for this student this year
        total_paid = Payment.objects.filter(
            invoice__student=s,
            invoice__academic_year=academic_year,
        ).aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')
        total_paid = float(total_paid)

        # Determine status per tranche
        if fee:
            reg = float(fee.registration_fee)
            t1 = float(fee.tranche1_amount)
            t2 = float(fee.tranche2_amount)
            t3 = float(fee.tranche3_amount)

            tranche1_ok = total_paid >= (reg + t1)
            tranche2_ok = total_paid >= (reg + t1 + t2)
            tranche3_ok = total_paid >= (reg + t1 + t2 + t3)
            total_due = reg + t1 + t2 + t3
        else:
            tranche1_ok = tranche2_ok = tranche3_ok = False
            total_due = 0

        remaining = max(0, total_due - total_paid)

        result.append({
            'id': s.id,
            'matricule': s.matricule,
            'full_name': s.user.get_full_name() or s.user.username,
            'total_paid': total_paid,
            'total_due': total_due,
            'remaining': remaining,
            'tranche1_ok': tranche1_ok,
            'tranche2_ok': tranche2_ok,
            'tranche3_ok': tranche3_ok,
            'is_solde': remaining == 0 and total_due > 0,
        })

    return Response({
        'fee_structure': fee_data,
        'students': result,
    })


@api_view(['POST'])
@perm_classes([IsAccountantOrAdmin])
def record_payment(request):
    """Record a payment for a student. Auto-creates invoice if needed."""
    from apps.student.models import Student
    import uuid

    user = request.user
    student_id = request.data.get('student_id')
    amount = request.data.get('amount')
    payment_method = request.data.get('payment_method', 'CASH')
    academic_year = request.data.get('academic_year', '2025-2026')
    notes = request.data.get('notes', '')

    if not student_id or not amount:
        return Response({'error': 'student_id et amount sont requis.'}, status=400)

    try:
        amount = float(amount)
        if amount <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return Response({'error': 'Montant invalide.'}, status=400)

    try:
        student = Student.objects.select_related('user', 'classe_actuelle').get(id=student_id)
    except Student.DoesNotExist:
        return Response({'error': 'Élève introuvable.'}, status=404)

    # Find or create an active invoice for this student/year
    invoice = Invoice.objects.filter(
        student=student,
        academic_year=academic_year,
        status__in=['PENDING', 'PARTIAL'],
    ).first()

    if not invoice:
        # Get total fee to set invoice amount
        fee = FeeStructure.objects.filter(
            class_obj=student.classe_actuelle,
            academic_year=academic_year,
        ).first()
        invoice_amount = float(fee.registration_fee + fee.tranche1_amount + fee.tranche2_amount + fee.tranche3_amount) if fee else amount

        invoice = Invoice.objects.create(
            student=student,
            invoice_number=f"INV-{academic_year.replace('-','')}-{student.matricule or student.id}",
            academic_year=academic_year,
            amount=invoice_amount,
            due_date=timezone.localdate(),
            status='PENDING',
        )

    # Create the payment
    transaction_id = f"TXN-{uuid.uuid4().hex[:12].upper()}"
    payment = Payment.objects.create(
        school=user.school,
        invoice=invoice,
        amount_paid=amount,
        payment_method=payment_method,
        transaction_id=transaction_id,
        notes=notes,
    )

    # Update invoice status
    from decimal import Decimal
    total_paid = Payment.objects.filter(
        invoice=invoice
    ).aggregate(total=Sum('amount_paid'))['total'] or Decimal('0')

    if float(total_paid) >= float(invoice.amount):
        invoice.status = 'PAID'
    else:
        invoice.status = 'PARTIAL'
    invoice.save()

    return Response({
        'success': True,
        'message': f'Paiement de {amount} FCFA enregistré pour {student.user.get_full_name()}.',
        'payment_id': payment.id,
        'transaction_id': transaction_id,
        'invoice_status': invoice.status,
        'total_paid': float(total_paid),
    })

