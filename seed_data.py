"""Seed the development database with realistic example data.

This script is idempotent and safe to run multiple times.
"""

from datetime import date
import uuid

from apps.authentication.models import CustomUser, School
from apps.student.models import Student
from apps.teachers.models import Teacher
from apps.classe.models import Class
from apps.subjects.models import Subject
from apps.payments.models import Invoice, Payment


def run():
    school = School.objects.filter(name='École Test').first()
    if not school:
        print('School "École Test" not found. Aborting.')
        return

    print('Using school:', school)

    # Ensure all classes are linked to the school
    for cls in Class.objects.all():
        if cls.school != school:
            cls.school = school
            cls.save(update_fields=['school'])
            print('Assigned school to class', cls.name)

    # Create missing student profiles for all student users
    for user in CustomUser.objects.filter(role=CustomUser.Role.STUDENT):
        student, created = Student.objects.get_or_create(
            user=user,
            defaults={
                'matricule': f"S{user.id:03d}",
                'date_of_birth': date(2010, 1, 1),
                'address': 'Adresse à définir',
                'phone_number': '0000000000',
                'admission_date': date.today(),
                'school': school,
                'classe_actuelle': Class.objects.filter(school=school).first(),
            },
        )
        if not student.school:
            student.school = school
            student.save(update_fields=['school'])
        print('Student profile:', user.username, 'created?', created)

    # Create missing teacher profiles for all teacher users
    for user in CustomUser.objects.filter(role=CustomUser.Role.TEACHER):
        teacher, created = Teacher.objects.get_or_create(
            user=user,
            defaults={
                'teacher_id': f"T{user.id:03d}",
                'hire_date': date.today(),
                'qualification': 'N/A',
                'specialization': 'General',
                'is_active': True,
                'school': school,
            },
        )
        if not teacher.school:
            teacher.school = school
            teacher.save(update_fields=['school'])
        print('Teacher profile:', user.username, 'created?', created)

    # Create some subjects if not present
    subjects = [
        ('MATH101', 'Mathématiques'),
        ('FREN101', 'Français'),
        ('SCI101', 'Sciences'),
    ]
    for code, name in subjects:
        subject, created = Subject.objects.get_or_create(
            code=code,
            defaults={
                'name': name,
                'description': f"Cours de {name}",
                'credit_hours': 3,
                'grade_levels': [1, 2, 3, 4, 5, 6],
                'is_mandatory': True,
            },
        )
        print('Subject:', subject.code, 'created?', created)

    # Create an invoice + payment for the first student (if present)
    student = Student.objects.filter(school=school).first()
    if student:
        invoice, inv_created = Invoice.objects.get_or_create(
            invoice_number='INV-001',
            defaults={
                'student': student,
                'academic_year': '2024-2025',
                'amount': 500.00,
                'due_date': date(2024, 12, 31),
                'status': 'PAID',
            },
        )
        payment, pay_created = Payment.objects.get_or_create(
            invoice=invoice,
            defaults={
                'amount_paid': invoice.amount,
                'payment_method': 'CASH',
                'transaction_id': f"TXN-{uuid.uuid4().hex[:8]}",
                'school': school,
            },
        )
        print('Invoice created?', inv_created, 'Payment created?', pay_created)
    else:
        print('No students found to create invoice/payment.')


if __name__ == '__main__':
    run()
