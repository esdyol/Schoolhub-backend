from django.db.models import Count, Sum

from apps.classe.models import Class
from apps.dashboard.models import NationalExamResult
from apps.grades.models import ReportCard
from apps.payments.models import Invoice, Payment
from apps.student.models import Enrollment, Student
from apps.teachers.models import SubjectAssignment, Teacher


def rate(numerator, denominator):
    if not denominator:
        return 0
    return round((numerator / denominator) * 100, 1)


def build_exam_summary(rows):
    present = sum(item['present'] for item in rows)
    admitted = sum(item['admitted'] for item in rows)
    return {
        'present': present,
        'admitted': admitted,
        'failed': present - admitted,
        'rate': rate(admitted, present),
    }


def empty_exam_payload():
    return {'CEP': [], 'BEPC': [], 'BAC': []}


def get_available_academic_years():
    years = set(Class.objects.values_list('academic_year', flat=True))
    years.update(Invoice.objects.values_list('academic_year', flat=True))
    years.update(Enrollment.objects.values_list('annee_scolaire', flat=True))
    years.update(ReportCard.objects.values_list('academic_year', flat=True))
    years.update(SubjectAssignment.objects.values_list('academic_year', flat=True))
    years.update(NationalExamResult.objects.values_list('academic_year', flat=True))
    return sorted([year for year in years if year], reverse=True)


def get_students_queryset(user):
    if user.role == 'ADMIN':
        return Student.objects.all()
    if not user.school:
        return Student.objects.none()
    return Student.objects.filter(school=user.school)


def get_teachers_queryset(user):
    if user.role == 'ADMIN':
        return Teacher.objects.all()
    if not user.school:
        return Teacher.objects.none()
    return Teacher.objects.filter(school=user.school)


def get_classes_queryset(user):
    if user.role == 'ADMIN':
        return Class.objects.all()
    if not user.school:
        return Class.objects.none()
    return Class.objects.filter(school=user.school)


def get_subject_assignments_queryset(user):
    assignments = SubjectAssignment.objects.select_related('teacher', 'class_assigned')
    if user.role == 'ADMIN':
        return assignments
    if not user.school:
        return assignments.none()
    return assignments.filter(class_assigned__school=user.school)


def get_invoices_queryset(user):
    invoices = Invoice.objects.select_related('student__user')
    if user.role == 'ADMIN':
        return invoices
    if not user.school:
        return invoices.none()
    return invoices.filter(student__school=user.school)


def get_payments_queryset(user):
    payments = Payment.objects.select_related('invoice__student__user')
    if user.role == 'ADMIN':
        return payments
    if not user.school:
        return payments.none()
    return payments.filter(school=user.school)


def get_exam_results_queryset(user):
    results = NationalExamResult.objects.all()
    if user.role == 'ADMIN':
        return results
    if not user.school:
        return results.none()
    return results.filter(school=user.school)


def build_exam_results(results_qs):
    payload = empty_exam_payload()

    aggregated_rows = (
        results_qs.values('exam_type', 'series_label', 'display_order')
        .annotate(
            present=Sum('present_count'),
            admitted=Sum('admitted_count'),
        )
        .order_by('exam_type', 'display_order', 'series_label')
    )

    for row in aggregated_rows:
        exam_type = row['exam_type']
        payload.setdefault(exam_type, []).append(
            {
                'label': row['series_label'],
                'present': row['present'] or 0,
                'admitted': row['admitted'] or 0,
            }
        )

    return payload


def build_dashboard_payload(user, selected_year=None):
    academic_years = get_available_academic_years()
    if selected_year not in academic_years:
        selected_year = academic_years[0] if academic_years else None

    students_qs = get_students_queryset(user)
    teachers_qs = get_teachers_queryset(user)
    classes_qs = get_classes_queryset(user)
    assignments_qs = get_subject_assignments_queryset(user)
    invoices_qs = get_invoices_queryset(user)
    payments_qs = get_payments_queryset(user)
    national_exam_qs = get_exam_results_queryset(user)

    yearly_classes_qs = classes_qs.filter(academic_year=selected_year) if selected_year else classes_qs.none()

    if selected_year:
        yearly_enrollments = Enrollment.objects.filter(annee_scolaire=selected_year)
        if user.role != 'ADMIN':
            yearly_enrollments = yearly_enrollments.filter(student__school=user.school)
        student_ids = yearly_enrollments.values_list('student_id', flat=True).distinct()
        yearly_students_qs = students_qs.filter(id__in=student_ids)

        yearly_assignments = assignments_qs.filter(academic_year=selected_year)
        teacher_ids = yearly_assignments.values_list('teacher_id', flat=True).distinct()
        yearly_teachers_qs = teachers_qs.filter(id__in=teacher_ids) if teacher_ids else teachers_qs.none()
        yearly_invoices_qs = invoices_qs.filter(academic_year=selected_year)
        yearly_exam_results_qs = national_exam_qs.filter(academic_year=selected_year)
    else:
        yearly_students_qs = students_qs.none()
        yearly_teachers_qs = teachers_qs.none()
        yearly_invoices_qs = invoices_qs.none()
        yearly_exam_results_qs = national_exam_qs.none()

    total_students = students_qs.filter(is_active=True).count()
    total_teachers = teachers_qs.filter(is_active=True).count()
    total_classes = classes_qs.count()
    active_students = total_students
    active_teachers = total_teachers

    classes_with_counts = list(
        yearly_classes_qs.annotate(students_count=Count('students')).order_by('grade_level', 'section')
    )

    occupancy_data = []
    total_capacity = 0
    total_enrolled = 0
    for class_obj in classes_with_counts:
        capacity = class_obj.max_capacity or 0
        enrolled = class_obj.students_count or 0
        total_capacity += capacity
        total_enrolled += enrolled
        occupancy_rate = rate(enrolled, capacity)
        occupancy_data.append(
            {
                'id': class_obj.id,
                'name': class_obj.name,
                'gradeLevel': class_obj.grade_level,
                'section': class_obj.section,
                'roomNumber': class_obj.room_number,
                'academicYear': class_obj.academic_year,
                'studentsCount': enrolled,
                'capacity': capacity,
                'occupancyRate': occupancy_rate,
            }
        )

    occupancy_data.sort(key=lambda item: item['occupancyRate'], reverse=True)
    occupancy_rate = rate(total_enrolled, total_capacity)

    paid_invoice_ids = yearly_invoices_qs.filter(status='PAID').values_list('id', flat=True)
    total_revenue = (
        payments_qs.filter(invoice_id__in=paid_invoice_ids).aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
    )
    recent_payments_qs = payments_qs.filter(invoice__academic_year=selected_year).order_by('-payment_date', '-created_at')[:5]

    pending_amount = yearly_invoices_qs.exclude(status='PAID').aggregate(Sum('amount'))['amount__sum'] or 0
    overdue_count = yearly_invoices_qs.filter(status='OVERDUE').count()
    pending_count = yearly_invoices_qs.filter(status='PENDING').count()
    partial_count = yearly_invoices_qs.filter(status='PARTIAL').count()

    recent_students = []
    if selected_year:
        latest_enrollments = Enrollment.objects.select_related('student__user', 'classe').filter(
            annee_scolaire=selected_year
        )
        if user.role != 'ADMIN':
            latest_enrollments = latest_enrollments.filter(student__school=user.school)
        latest_enrollments = latest_enrollments.order_by('-enrollment_date')[:5]

        for enrollment in latest_enrollments:
            student = enrollment.student
            recent_students.append(
                {
                    'id': student.id,
                    'matricule': student.matricule,
                    'fullName': student.user.get_full_name() or student.user.username,
                    'username': student.user.username,
                    'className': enrollment.classe.name if enrollment.classe else None,
                    'admissionDate': student.admission_date,
                    'isActive': student.is_active,
                }
            )

    recent_payments = []
    for payment in recent_payments_qs:
        student = getattr(payment.invoice, 'student', None)
        payment_user = getattr(student, 'user', None)
        recent_payments.append(
            {
                'id': payment.id,
                'studentName': payment_user.get_full_name() or payment_user.username if payment_user else 'Eleve inconnu',
                'invoiceNumber': payment.invoice.invoice_number,
                'amountPaid': payment.amount_paid,
                'paymentMethod': payment.payment_method,
                'paymentDate': payment.payment_date,
                'invoiceStatus': payment.invoice.status,
            }
        )

    grade_distribution = {}
    for item in occupancy_data:
        label = f"Niveau {item['gradeLevel']}"
        grade_distribution[label] = grade_distribution.get(label, 0) + item['studentsCount']

    chart_data = [
        {'name': grade, 'students': count}
        for grade, count in sorted(grade_distribution.items(), key=lambda entry: entry[0])
    ]

    exam_results = build_exam_results(yearly_exam_results_qs)
    exam_summaries = {
        exam_name: build_exam_summary(rows)
        for exam_name, rows in exam_results.items()
    }

    global_present = sum(summary['present'] for summary in exam_summaries.values())
    global_admitted = sum(summary['admitted'] for summary in exam_summaries.values())
    global_failed = sum(summary['failed'] for summary in exam_summaries.values())

    exam_trends = []
    for year in academic_years:
        year_results = build_exam_results(national_exam_qs.filter(academic_year=year))
        cep_summary = build_exam_summary(year_results['CEP'])
        bepc_summary = build_exam_summary(year_results['BEPC'])
        bac_summary = build_exam_summary(year_results['BAC'])

        yearly_trend_enrollments = Enrollment.objects.filter(annee_scolaire=year)
        yearly_trend_classes = Class.objects.filter(academic_year=year)
        if user.role != 'ADMIN':
            yearly_trend_enrollments = yearly_trend_enrollments.filter(student__school=user.school)
            yearly_trend_classes = yearly_trend_classes.filter(school=user.school)

        total_present = cep_summary['present'] + bepc_summary['present'] + bac_summary['present']
        total_admitted = cep_summary['admitted'] + bepc_summary['admitted'] + bac_summary['admitted']

        exam_trends.append(
            {
                'academicYear': year,
                'students': yearly_trend_enrollments.values('student_id').distinct().count(),
                'classes': yearly_trend_classes.count(),
                'cepRate': cep_summary['rate'],
                'bepcRate': bepc_summary['rate'],
                'bacRate': bac_summary['rate'],
                'globalRate': rate(total_admitted, total_present),
            }
        )

    alerts = []
    if overdue_count:
        alerts.append(
            {
                'type': 'warning',
                'title': 'Factures en retard',
                'message': f"{overdue_count} facture(s) sont actuellement marquees comme en retard pour {selected_year}.",
            }
        )
    if occupancy_data and occupancy_data[0]['occupancyRate'] >= 90:
        alerts.append(
            {
                'type': 'info',
                'title': 'Classes a forte occupation',
                'message': f"La classe {occupancy_data[0]['name']} depasse {occupancy_data[0]['occupancyRate']}% d'occupation.",
            }
        )
    if not total_classes:
        alerts.append(
            {
                'type': 'error',
                'title': 'Aucune classe configuree',
                'message': f"Le systeme ne remonte encore aucune classe pour l'annee {selected_year}.",
            }
        )
    if selected_year and global_present == 0:
        alerts.append(
            {
                'type': 'info',
                'title': 'Resultats d examens absents',
                'message': f"Aucun resultat CEP, BEPC ou BAC n'est encore saisi pour l'annee {selected_year}.",
            }
        )

    return {
        'academicYears': academic_years,
        'selectedAcademicYear': selected_year,
        'totalStudents': total_students,
        'totalTeachers': total_teachers,
        'totalCourses': total_classes,
        'recentPayments': total_revenue,
        'chartData': chart_data,
        'overview': {
            'activeStudents': active_students,
            'activeTeachers': active_teachers,
            'occupancyRate': occupancy_rate,
            'pendingInvoiceAmount': pending_amount,
            'overdueInvoices': overdue_count,
            'pendingInvoices': pending_count,
            'partialInvoices': partial_count,
            'scope': 'global' if user.role == 'ADMIN' else 'school',
        },
        'classroomSnapshot': occupancy_data[:6],
        'recentStudentsList': recent_students,
        'recentPaymentsList': recent_payments,
        'examResults': exam_results,
        'examSummaries': exam_summaries,
        'globalExamStats': {
            'present': global_present,
            'admitted': global_admitted,
            'failed': global_failed,
            'rate': rate(global_admitted, global_present),
        },
        'examTrends': exam_trends,
        'alerts': alerts,
    }
