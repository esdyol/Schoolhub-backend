"""
Grade views.
"""

from django.db.models import Avg, Count
from django.http import HttpResponse
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets, serializers as drf_serializers
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.exceptions import PermissionDenied

from apps.authentication.permissions import IsAdmin, IsParent, IsTeacher, IsTeacherOrAdmin
from apps.classe.models import Class
from apps.grades.models import Exam, Grade, ReportCard, BulletinAvailability
from apps.grades.serializers import ExamSerializer, GradeSerializer, ReportCardSerializer
from apps.grades.bulletin_pdf import generate_bulletin_pdf
from apps.notifications.models import Notification
from apps.student.models import Student
from apps.teachers.models import Teacher


TERM_LABELS = {
    'FIRST': '1er trimestre',
    'SECOND': '2eme trimestre',
    'THIRD': '3eme trimestre',
}
EXAM_CLASS_LEVELS = {'3EME', 'TLE'}


def get_academic_term_from_exam_date(value):
    if not value:
        return None

    month = value.month
    if 9 <= month <= 12:
        return 'FIRST'
    if 1 <= month <= 3:
        return 'SECOND'
    if 4 <= month <= 7:
        return 'THIRD'
    return None

def check_term_is_open(school, academic_year, term):
    if not school or not academic_year or not term:
        return
    is_closed = BulletinAvailability.objects.filter(
        school=school,
        academic_year=academic_year,
        term=term,
        is_available=True
    ).exists()
    if is_closed:
        raise PermissionDenied("Saisie impossible, ce trimestre est cloture et publie.")


def get_normalized_exam_type(exam):
    label = f'{exam.exam_type or ""} {exam.name or ""}'.upper()

    if 'BLANC' in label:
        return 'EXAMEN_BLANC'
    if 'DEVOIR' in label:
        return 'DEVOIR'
    if str(exam.exam_type or '').upper() in {'MIDTERM', 'FINAL', 'QUIZ', 'ASSIGNMENT', 'PROJECT', 'PRACTICAL'}:
        return 'DEVOIR'
    return 'EVALUATION'


class ExamViewSet(viewsets.ModelViewSet):
    """Exam management endpoints."""

    queryset = Exam.objects.select_related('subject', 'class_obj')
    serializer_class = ExamSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['exam_type', 'subject', 'class_obj']
    ordering_fields = ['exam_date']

    def get_queryset(self):
        queryset = self.queryset
        user = self.request.user
        if user.is_authenticated and user.role != 'ADMIN':
            if user.school:
                queryset = queryset.filter(class_obj__school=user.school)
            else:
                return queryset.none()

        academic_year = self.request.query_params.get('academic_year')
        school_cycle = self.request.query_params.get('school_cycle')
        class_id = self.request.query_params.get('class_id')

        if academic_year:
            queryset = queryset.filter(class_obj__academic_year=academic_year)
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            queryset = queryset.filter(class_obj__school_cycle=school_cycle)
        if class_id:
            queryset = queryset.filter(class_obj_id=class_id)

        return queryset

    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            return [IsTeacherOrAdmin()]
        return super().get_permissions()

    def perform_create(self, serializer):
        class_obj = serializer.validated_data.get('class_obj')
        term = serializer.validated_data.get('term')
        if class_obj:
            check_term_is_open(class_obj.school, class_obj.academic_year, term)
        serializer.save()

    def perform_update(self, serializer):
        class_obj = serializer.validated_data.get('class_obj', serializer.instance.class_obj)
        term = serializer.validated_data.get('term', serializer.instance.term)
        if class_obj:
            check_term_is_open(class_obj.school, class_obj.academic_year, term)
        serializer.save()

    def perform_destroy(self, instance):
        if instance.class_obj:
            check_term_is_open(instance.class_obj.school, instance.class_obj.academic_year, instance.term)
        instance.delete()


class GradeViewSet(viewsets.ModelViewSet):
    """Grade management endpoints."""

    queryset = Grade.objects.select_related('student__user', 'exam__subject', 'exam__class_obj')
    serializer_class = GradeSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'exam']
    ordering_fields = ['created_at']

    def get_queryset(self):
        queryset = self.queryset
        user = self.request.user
        if user.is_authenticated and user.role != 'ADMIN':
            if user.school:
                queryset = queryset.filter(student__school=user.school)
            else:
                return queryset.none()

        academic_year = self.request.query_params.get('academic_year')
        school_cycle = self.request.query_params.get('school_cycle')
        class_id = self.request.query_params.get('class_id')
        subject_id = self.request.query_params.get('subject_id')

        if academic_year:
            queryset = queryset.filter(exam__class_obj__academic_year=academic_year)
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            queryset = queryset.filter(exam__class_obj__school_cycle=school_cycle)
        if class_id:
            queryset = queryset.filter(exam__class_obj_id=class_id)
        if subject_id:
            queryset = queryset.filter(exam__subject_id=subject_id)

        return queryset

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        grades = self.get_queryset()
        user = request.user

        classes = Class.objects.all()
        if user.is_authenticated and user.role != 'ADMIN':
            if user.school:
                classes = classes.filter(school=user.school)
            else:
                classes = classes.none()

        academic_year = request.query_params.get('academic_year')
        school_cycle = request.query_params.get('school_cycle')
        class_id = request.query_params.get('class_id')
        subject_id = request.query_params.get('subject_id')
        if academic_year:
            classes = classes.filter(academic_year=academic_year)
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            classes = classes.filter(school_cycle=school_cycle)
        if class_id:
            classes = classes.filter(id=class_id)

        class_breakdown = (
            grades.values('exam__class_obj__id', 'exam__class_obj__name', 'exam__class_obj__school_cycle')
            .annotate(average=Avg('marks'), total=Count('id'))
            .order_by('exam__class_obj__name')
        )
        subject_breakdown = (
            grades.values('exam__subject__id', 'exam__subject__name')
            .annotate(average=Avg('marks'), total=Count('id'))
            .order_by('exam__subject__name')
        )
        recent_exams = Exam.objects.select_related('subject', 'class_obj')
        if user.is_authenticated and user.role != 'ADMIN':
            if user.school:
                recent_exams = recent_exams.filter(class_obj__school=user.school)
            else:
                recent_exams = recent_exams.none()
        if academic_year:
            recent_exams = recent_exams.filter(class_obj__academic_year=academic_year)
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            recent_exams = recent_exams.filter(class_obj__school_cycle=school_cycle)
        if class_id:
            recent_exams = recent_exams.filter(class_obj_id=class_id)
        if subject_id:
            recent_exams = recent_exams.filter(subject_id=subject_id)
        recent_exams = recent_exams.order_by('-exam_date')[:8]

        recent_grades = grades.order_by('-created_at')[:10]

        framework_exams = Exam.objects.select_related('subject', 'class_obj')
        if user.is_authenticated and user.role != 'ADMIN':
            if user.school:
                framework_exams = framework_exams.filter(class_obj__school=user.school)
            else:
                framework_exams = framework_exams.none()
        if academic_year:
            framework_exams = framework_exams.filter(class_obj__academic_year=academic_year)
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            framework_exams = framework_exams.filter(class_obj__school_cycle=school_cycle)
        if class_id:
            framework_exams = framework_exams.filter(class_obj_id=class_id)
        if subject_id:
            framework_exams = framework_exams.filter(subject_id=subject_id)

        framework_terms = {
            term_id: {
                'id': term_id,
                'label': label,
                'expected': 2,
                'actual': 0,
                'missing': 2,
            }
            for term_id, label in TERM_LABELS.items()
        }
        blank_exams_count = 0
        for exam in framework_exams:
            normalized_type = get_normalized_exam_type(exam)
            if normalized_type == 'EXAMEN_BLANC':
                blank_exams_count += 1
                continue

            term_id = get_academic_term_from_exam_date(exam.exam_date)
            if term_id and normalized_type == 'DEVOIR':
                framework_terms[term_id]['actual'] += 1

        for term in framework_terms.values():
            term['missing'] = max(0, term['expected'] - term['actual'])

        selected_classes = list(classes.only('id', 'name', 'level_code'))
        exam_white_required = any(class_obj.level_code in EXAM_CLASS_LEVELS for class_obj in selected_classes)
        framework_status = {
            'scopeClassCount': len(selected_classes),
            'scopeClasses': [
                {
                    'id': class_obj.id,
                    'name': class_obj.name,
                    'levelCode': class_obj.level_code,
                }
                for class_obj in selected_classes
            ],
            'terms': list(framework_terms.values()),
            'blankExams': {
                'required': exam_white_required,
                'count': blank_exams_count,
                'missing': 0 if blank_exams_count or not exam_white_required else 1,
            },
        }

        academic_years = list(
            Class.objects.order_by('-academic_year').values_list('academic_year', flat=True).distinct()
        )

        return Response(
            {
                'academicYears': [year for year in academic_years if year],
                'totals': {
                    'grades': grades.count(),
                    'average': round(grades.aggregate(avg=Avg('marks'))['avg'] or 0, 2),
                    'exams': Exam.objects.filter(
                        id__in=grades.values_list('exam_id', flat=True).distinct()
                    ).count(),
                    'reportCards': ReportCard.objects.filter(
                        academic_year=academic_year if academic_year else None
                    ).count() if academic_year else ReportCard.objects.count(),
                },
                'cycles': [
                    {
                        'id': 'PRIMAIRE',
                        'label': 'Primaire',
                        'classCount': classes.filter(school_cycle='PRIMAIRE').count(),
                        'gradeCount': grades.filter(exam__class_obj__school_cycle='PRIMAIRE').count(),
                    },
                    {
                        'id': 'COLLEGE',
                        'label': 'College',
                        'classCount': classes.filter(school_cycle='COLLEGE').count(),
                        'gradeCount': grades.filter(exam__class_obj__school_cycle='COLLEGE').count(),
                    },
                    {
                        'id': 'SECONDAIRE',
                        'label': 'Secondaire',
                        'classCount': classes.filter(school_cycle='SECONDAIRE').count(),
                        'gradeCount': grades.filter(exam__class_obj__school_cycle='SECONDAIRE').count(),
                    },
                ],
                'classBreakdown': [
                    {
                        'id': item['exam__class_obj__id'],
                        'name': item['exam__class_obj__name'],
                        'schoolCycle': item['exam__class_obj__school_cycle'],
                        'average': round(item['average'] or 0, 2),
                        'totalGrades': item['total'],
                    }
                    for item in class_breakdown
                ],
                'subjectBreakdown': [
                    {
                        'id': item['exam__subject__id'],
                        'name': item['exam__subject__name'],
                        'average': round(item['average'] or 0, 2),
                        'totalGrades': item['total'],
                    }
                    for item in subject_breakdown
                ],
                'recentExams': [
                    {
                        'id': exam.id,
                        'name': exam.name,
                        'examType': exam.exam_type,
                        'subjectName': exam.subject.name,
                        'className': exam.class_obj.name,
                        'schoolCycle': exam.class_obj.school_cycle,
                        'classLevelCode': exam.class_obj.level_code,
                        'academicYear': exam.class_obj.academic_year,
                        'examDate': exam.exam_date,
                    }
                    for exam in recent_exams
                ],
                'recentGrades': [
                    {
                        'id': grade.id,
                        'studentName': grade.student.user.get_full_name() or grade.student.user.username,
                        'examName': grade.exam.name,
                        'examType': grade.exam.exam_type,
                        'subjectName': grade.exam.subject.name,
                        'className': grade.exam.class_obj.name,
                        'classLevelCode': grade.exam.class_obj.level_code,
                        'marks': grade.marks,
                        'gradeLetter': grade.grade_letter,
                        'examDate': grade.exam.exam_date,
                        'createdAt': grade.created_at,
                    }
                    for grade in recent_grades
                ],
                'frameworkStatus': framework_status,
            }
        )

    @action(detail=False, methods=['get'], url_path='pending', permission_classes=[IsAuthenticated, IsTeacher])
    def pending(self, request):
        """Return a list of missing grades for the current teacher's classes."""
        try:
            teacher = Teacher.objects.get(user=request.user)
        except Teacher.DoesNotExist:
            return Response({'detail': 'Professeur introuvable.'}, status=404)

        classes = Class.objects.filter(class_teacher=teacher)
        exams = Exam.objects.filter(class_obj__in=classes)

        pending = []
        for exam in exams:
            students_in_class = Student.objects.filter(classe_actuelle=exam.class_obj, school=request.user.school)
            graded_student_ids = Grade.objects.filter(exam=exam).values_list('student_id', flat=True)
            missing_students = students_in_class.exclude(id__in=graded_student_ids)

            for student in missing_students:
                pending.append({
                    'exam_id': exam.id,
                    'exam_name': exam.name,
                    'class_name': exam.class_obj.name,
                    'student_id': student.id,
                    'student_matricule': student.matricule,
                    'student_name': student.user.get_full_name(),
                })

        return Response(pending)

    @action(detail=False, methods=['post'], url_path='bulk-create', permission_classes=[IsAuthenticated, IsTeacherOrAdmin])
    def bulk_create(self, request):
        """Record multiple grades for an exam at once."""
        exam_id = request.data.get('exam_id')
        grades_data = request.data.get('grades', [])

        if not exam_id or not grades_data:
            return Response({'error': 'exam_id et grades sont requis'}, status=400)

        try:
            exam = Exam.objects.select_related('class_obj').get(id=exam_id)
        except Exam.DoesNotExist:
            return Response({'error': 'Examen introuvable'}, status=404)

        if exam.class_obj:
            check_term_is_open(exam.class_obj.school, exam.class_obj.academic_year, exam.term)

        created_count = 0
        updated_count = 0

        for g in grades_data:
            student_id = g.get('student_id')
            marks = g.get('marks')
            comments = g.get('comments', '')

            if student_id is None or marks is None:
                continue
            
            # Traiter les valeurs vides du frontend
            if marks == '':
                continue

            try:
                marks = float(marks)
            except ValueError:
                continue

            grade, created = Grade.objects.update_or_create(
                student_id=student_id,
                exam=exam,
                defaults={'marks': marks, 'comments': comments}
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        return Response({
            'message': 'Notes enregistrees avec succes',
            'created': created_count,
            'updated': updated_count
        })

    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy', 'bulk_create']:
            return [IsTeacherOrAdmin()]
        return super().get_permissions()

    def perform_create(self, serializer):
        exam = serializer.validated_data.get('exam')
        if exam and exam.class_obj:
            check_term_is_open(exam.class_obj.school, exam.class_obj.academic_year, exam.term)
        serializer.save()

    def perform_update(self, serializer):
        exam = serializer.validated_data.get('exam', serializer.instance.exam)
        if exam and exam.class_obj:
            check_term_is_open(exam.class_obj.school, exam.class_obj.academic_year, exam.term)
        serializer.save()

    def perform_destroy(self, instance):
        if instance.exam and instance.exam.class_obj:
            check_term_is_open(instance.exam.class_obj.school, instance.exam.class_obj.academic_year, instance.exam.term)
        instance.delete()


class ReportCardViewSet(viewsets.ModelViewSet):
    """Report card endpoints."""

    queryset = ReportCard.objects.select_related('student__user')
    serializer_class = ReportCardSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'academic_year', 'term']
    ordering_fields = ['generated_date']

    def get_queryset(self):
        queryset = self.queryset
        user = self.request.user
        if user.is_authenticated and user.role != 'ADMIN':
            if user.school:
                queryset = queryset.filter(student__school=user.school)
            else:
                return queryset.none()
        return queryset

    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            return [IsAdmin()]
        return super().get_permissions()


# ─────────────────────────────────────────────
#  Bulletins : Disponibilite + Telechargement PDF
# ─────────────────────────────────────────────

class BulletinAvailabilitySerializer(drf_serializers.ModelSerializer):
    """Inline serializer for bulletin availability."""
    term_label = drf_serializers.SerializerMethodField()

    class Meta:
        model = BulletinAvailability
        fields = ['id', 'academic_year', 'term', 'term_label', 'start_date', 'end_date', 'is_available', 'published_at', 'created_at']
        read_only_fields = ['id', 'published_at', 'created_at']

    def get_term_label(self, obj):
        labels = {'FIRST': '1er Trimestre', 'SECOND': '2eme Trimestre', 'THIRD': '3eme Trimestre'}
        return labels.get(obj.term, obj.term)


class BulletinAvailabilityViewSet(viewsets.ModelViewSet):
    """Admin endpoint to manage bulletin availability per term."""
    serializer_class = BulletinAvailabilitySerializer
    permission_classes = [IsAuthenticated, IsAdmin]

    def get_queryset(self):
        school = self.request.user.school
        if not school:
            return BulletinAvailability.objects.none()
        return BulletinAvailability.objects.filter(school=school)

    def perform_create(self, serializer):
        is_available = serializer.validated_data.get('is_available', False)
        obj = serializer.save(
            school=self.request.user.school,
            published_by=self.request.user if is_available else None,
            published_at=timezone.now() if is_available else None,
        )
        if is_available:
            self.send_availability_email(obj)

    def perform_update(self, serializer):
        is_available = serializer.validated_data.get('is_available', False)
        kwargs = {}
        if is_available:
            kwargs['published_by'] = self.request.user
            kwargs['published_at'] = timezone.now()
        obj = serializer.save(**kwargs)
        if is_available and 'is_available' in serializer.validated_data:
            self.send_availability_email(obj)

    @action(detail=True, methods=['post'], url_path='toggle')
    def toggle(self, request, pk=None):
        """Toggle availability on/off."""
        obj = self.get_object()
        obj.is_available = not obj.is_available
        if obj.is_available:
            obj.published_at = timezone.now()
            obj.published_by = request.user
        obj.save()
        if obj.is_available:
            self.send_availability_email(obj)
        return Response(BulletinAvailabilitySerializer(obj).data)
        
    def send_availability_email(self, availability_obj):
        from django.core.mail import EmailMessage
        from django.conf import settings
        from apps.student.models import Student
        import threading

        def send_emails():
            parents = Student.objects.filter(
                school=availability_obj.school, 
                is_active=True,
                parent_info__isnull=False
            ).select_related('parent_info')
            
            recipient_list = [student.parent_info.email for student in parents if student.parent_info.email]
            recipient_list = list(set(recipient_list))
            
            term_labels = {'FIRST': '1er Trimestre', 'SECOND': '2ème Trimestre', 'THIRD': '3ème Trimestre'}
            term_name = term_labels.get(availability_obj.term, availability_obj.term)
            
            subject = f"Vos bulletins du {term_name} sont disponibles"
            message = f"Bonjour,\n\nLes bulletins du {term_name} ({availability_obj.academic_year}) sont maintenant disponibles sur votre espace SchoolHub.\n\nVous pouvez vous connecter pour les télécharger.\n\nCordialement,\nLa Direction - {availability_obj.school.name}"
            
            if recipient_list:
                email = EmailMessage(
                    subject=subject,
                    body=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[settings.DEFAULT_FROM_EMAIL], # Envoi à soi-même pour cacher les autres
                    bcc=recipient_list
                )
                try:
                    email.send(fail_silently=True)
                except Exception as e:
                    print(f"Erreur d'envoi d'e-mail : {e}")
                
        threading.Thread(target=send_emails).start()


class BulletinDownloadView(APIView):
    """
    GET /api/grades/bulletins/download/<student_id>/?term=FIRST&academic_year=2025-2026
    Parents download a PDF bulletin for their child.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, student_id):
        user = request.user

        # Verifier le role (parent ou admin)
        if user.role not in ('PARENT', 'ADMIN'):
            return Response({'error': 'Acces reserve aux parents.'}, status=403)

        # Recuperer l'eleve
        try:
            student = Student.objects.select_related('user', 'classe_actuelle', 'school').get(id=student_id)
        except Student.DoesNotExist:
            return Response({'error': 'Eleve introuvable.'}, status=404)

        # Verifier que le parent a bien le droit (son enfant)
        if user.role == 'PARENT' and student.parent_info != user:
            return Response({'error': 'Vous ne pouvez telecharger que le bulletin de votre enfant.'}, status=403)

        term = request.query_params.get('term', 'FIRST')
        academic_year = request.query_params.get('academic_year', '2025-2026')

        # Verifier la disponibilite du bulletin
        school = student.school or user.school
        availability = BulletinAvailability.objects.filter(
            school=school,
            academic_year=academic_year,
            term=term,
            is_available=True,
        ).first()

        if not availability and user.role != 'ADMIN':
            return Response({
                'error': 'Le bulletin de ce trimestre n\'est pas encore disponible. '
                         'Veuillez attendre que l\'administration le publie.'
            }, status=403)

        # Verifier les paiements (Recouvrement)
        from django.db.models import Sum
        from apps.payments.models import FeeStructure, Payment
        
        fee_structure = FeeStructure.objects.filter(
            class_obj=student.classe_actuelle, 
            academic_year=academic_year
        ).first()

        if fee_structure and user.role != 'ADMIN':
            total_paid = Payment.objects.filter(
                invoice__student=student,
                invoice__academic_year=academic_year
            ).aggregate(Sum('amount_paid'))['amount_paid__sum'] or 0
            
            required_amount = fee_structure.registration_fee
            
            if term == 'FIRST':
                required_amount += fee_structure.tranche1_amount
            elif term == 'SECOND':
                required_amount += fee_structure.tranche1_amount + fee_structure.tranche2_amount
            elif term in ['THIRD', 'ANNUAL']:
                required_amount += fee_structure.tranche1_amount + fee_structure.tranche2_amount + fee_structure.tranche3_amount
                
            if total_paid < required_amount:
                manquant = required_amount - total_paid
                return Response({
                    'error': f'Paiement requis. Il manque {manquant} FCFA pour accéder à ce bulletin.',
                    'payment_required': True,
                    'missing_amount': manquant
                }, status=403)

        # Recuperer les notes de l'eleve pour ce trimestre (base sur le champ term explicite)
        grades = Grade.objects.filter(
            student=student,
            exam__class_obj__academic_year=academic_year,
            exam__term=term,
        ).select_related('exam__subject', 'exam__class_obj')

        if not grades.exists():
            return Response({
                'error': 'Aucune note trouvee pour ce trimestre. '
                         'Le professeur n\'a peut-etre pas encore saisi les notes.'
            }, status=404)

        # Construire les donnees par matiere (Int, Dev, Moyenne)
        from collections import defaultdict
        subject_data = defaultdict(lambda: {'interrogations': [], 'devoirs': [], 'coeff': 1})

        for g in grades:
            subj = g.exam.subject
            key = subj.name
            subject_data[key]['coeff'] = subj.credit_hours or 1
            subject_data[key]['subject_name'] = key
            
            note_sur_20 = (g.marks / g.exam.total_marks) * 20 if g.exam.total_marks > 0 else 0
            if g.exam.exam_type == 'QUIZ':
                subject_data[key]['interrogations'].append(note_sur_20)
            else:
                subject_data[key]['devoirs'].append(note_sur_20)

        grades_by_subject = []
        for key, data in subject_data.items():
            ints = data['interrogations']
            devs = data['devoirs']
            moy_int = sum(ints) / len(ints) if ints else None
            moy_dev = sum(devs) / len(devs) if devs else None
            
            if moy_int is not None and moy_dev is not None:
                avg_marks = (moy_int + moy_dev) / 2
            elif moy_int is not None:
                avg_marks = moy_int
            elif moy_dev is not None:
                avg_marks = moy_dev
            else:
                avg_marks = 0

            grades_by_subject.append({
                'subject_name': data['subject_name'],
                'coefficient': data['coeff'],
                'interrogations': ints,
                'devoirs': devs,
                'moy_int': round(moy_int, 2) if moy_int is not None else None,
                'moy_dev': round(moy_dev, 2) if moy_dev is not None else None,
                'marks': round(avg_marks, 2),
                'total_marks': 20,
            })

        # Calcul du rang de l'eleve
        class_grades = Grade.objects.filter(
            student__classe_actuelle=student.classe_actuelle,
            exam__class_obj__academic_year=academic_year,
            exam__term=term,
        ).select_related('exam__subject')

        student_averages = defaultdict(lambda: {'interrogations': defaultdict(list), 'devoirs': defaultdict(list), 'coeffs': {}})
        for cg in class_grades:
            subj = cg.exam.subject
            sid = cg.student_id
            note_sur_20 = (cg.marks / cg.exam.total_marks) * 20 if cg.exam.total_marks > 0 else 0
            student_averages[sid]['coeffs'][subj.name] = subj.credit_hours or 1
            if cg.exam.exam_type == 'QUIZ':
                student_averages[sid]['interrogations'][subj.name].append(note_sur_20)
            else:
                student_averages[sid]['devoirs'][subj.name].append(note_sur_20)

        averages = []
        for sid, data in student_averages.items():
            total_weighted = 0
            total_coeff = 0
            for subj_name, coeff in data['coeffs'].items():
                ints = data['interrogations'].get(subj_name, [])
                devs = data['devoirs'].get(subj_name, [])
                moy_int = sum(ints) / len(ints) if ints else None
                moy_dev = sum(devs) / len(devs) if devs else None
                
                if moy_int is not None and moy_dev is not None:
                    avg = (moy_int + moy_dev) / 2
                elif moy_int is not None:
                    avg = moy_int
                elif moy_dev is not None:
                    avg = moy_dev
                else:
                    continue
                total_weighted += avg * coeff
                total_coeff += coeff
            
            final_avg = total_weighted / total_coeff if total_coeff > 0 else 0
            averages.append((sid, final_avg))


        averages.sort(key=lambda x: x[1], reverse=True)
        rank = 1
        for i, (sid, avg) in enumerate(averages):
            if sid == student.id:
                rank = i + 1
                break
                
        class_size = Student.objects.filter(classe_actuelle=student.classe_actuelle).count()
        class_size = max(class_size, len(averages))

        # Generer le PDF
        pdf_buffer = generate_bulletin_pdf(
            student=student,
            academic_year=academic_year,
            term=term,
            grades_by_subject=grades_by_subject,
            school=school,
            rank=rank,
            class_size=class_size,
        )

        # Creer une notification pour les admins
        full_name = student.user.get_full_name() or student.user.username
        parent_name = user.get_full_name() or user.username
        term_label = {'FIRST': '1er Trim.', 'SECOND': '2eme Trim.', 'THIRD': '3eme Trim.'}.get(term, term)

        # Notifier tous les admins de l'ecole
        from apps.authentication.models import CustomUser
        admins = CustomUser.objects.filter(school=school, role='ADMIN', is_active=True)
        for admin_user in admins:
            Notification.objects.create(
                recipient=admin_user,
                notification_type='BULLETIN_DOWNLOAD',
                title='Bulletin telecharge',
                message=f"Le parent {parent_name} a telecharge le bulletin de {full_name} "
                        f"({student.matricule}) - {term_label} {academic_year}.",
                related_object_type='Student',
                related_object_id=student.id,
            )

        # Retourner le PDF
        filename = f"bulletin_{student.matricule}_{academic_year}_{term}.pdf"
        response = HttpResponse(pdf_buffer.getvalue(), content_type='application/pdf')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response


class BulletinStatusView(APIView):
    """
    GET /api/grades/bulletins/status/?academic_year=2025-2026
    Public endpoint (for parents) to check which terms have bulletins available.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request):
        school = request.user.school
        academic_year = request.query_params.get('academic_year', '2025-2026')

        if not school:
            return Response([])

        availabilities = BulletinAvailability.objects.filter(
            school=school,
            academic_year=academic_year,
        )

        result = []
        for a in availabilities:
            result.append({
                'term': a.term,
                'term_label': {'FIRST': '1er Trimestre', 'SECOND': '2eme Trimestre', 'THIRD': '3eme Trimestre'}.get(a.term, a.term),
                'is_available': a.is_available,
                'published_at': a.published_at,
            })

        return Response(result)


class SubjectTermCompletionViewSet(viewsets.ViewSet):
    """Endpoints to manage and track teacher grading completion."""
    permission_classes = [IsAuthenticated]

    @action(detail=False, methods=['GET'])
    def status(self, request):
        from .models import SubjectTermCompletion
        from apps.classe.models import Class
        class_id = request.query_params.get('class_id')
        term = request.query_params.get('term')
        academic_year = request.query_params.get('academic_year')
        subject_id = request.query_params.get('subject_id')

        if class_id and not academic_year:
            class_obj = Class.objects.filter(id=class_id).first()
            if class_obj:
                academic_year = class_obj.academic_year

        qs = SubjectTermCompletion.objects.filter(class_obj__school=request.user.school)
        if class_id: qs = qs.filter(class_obj_id=class_id)
        if term: qs = qs.filter(term=term)
        if academic_year: qs = qs.filter(academic_year=academic_year)
        if subject_id: qs = qs.filter(subject_id=subject_id)

        data = qs.values('id', 'class_obj_id', 'subject_id', 'subject__name', 'teacher__username', 'is_completed', 'completed_at', 'term')
        return Response(list(data))

    @action(detail=False, methods=['GET'])
    def progress(self, request):
        from apps.classe.models import Class
        from .models import SubjectTermCompletion
        
        academic_year = request.query_params.get('academic_year')
        term = request.query_params.get('term')

        if not academic_year or not term:
            return Response({"error": "academic_year and term required"}, status=400)

        classes = Class.objects.filter(school=request.user.school, academic_year=academic_year).prefetch_related('subject_assignments__subject')
        completions = SubjectTermCompletion.objects.filter(
            class_obj__school=request.user.school, 
            academic_year=academic_year, 
            term=term, 
            is_completed=True
        ).values_list('class_obj_id', 'subject_id')

        completed_set = set(completions)

        progress_data = []
        for c in classes:
            subjects = []
            for assignment in c.subject_assignments.all():
                s = assignment.subject
                is_completed = (c.id, s.id) in completed_set
                subjects.append({
                    'subject_id': s.id,
                    'subject_name': s.name,
                    'is_completed': is_completed
                })
            
            total = len(subjects)
            completed_count = sum(1 for s in subjects if s['is_completed'])
            
            progress_data.append({
                'class_id': c.id,
                'class_name': c.name,
                'total_subjects': total,
                'completed_subjects': completed_count,
                'is_fully_completed': total > 0 and total == completed_count,
                'subjects': subjects
            })

        return Response(progress_data)

    @action(detail=False, methods=['POST'])
    def toggle(self, request):
        from .models import SubjectTermCompletion
        from django.utils import timezone
        from apps.classe.models import Class
        
        class_id = request.data.get('class_id')
        subject_id = request.data.get('subject_id')
        term = request.data.get('term')
        academic_year = request.data.get('academic_year')

        if not academic_year and class_id:
            class_obj = Class.objects.filter(id=class_id).first()
            if class_obj:
                academic_year = class_obj.academic_year

        if not all([class_id, subject_id, term, academic_year]):
            return Response({"error": "Missing parameters"}, status=400)

        completion, created = SubjectTermCompletion.objects.get_or_create(
            class_obj_id=class_id,
            subject_id=subject_id,
            academic_year=academic_year,
            term=term,
            defaults={'teacher': request.user}
        )

        if not (request.user.role == 'ADMIN' or completion.teacher == request.user):
            return Response({"error": "Action non autorisee"}, status=403)

        completion.is_completed = not completion.is_completed
        completion.completed_at = timezone.now() if completion.is_completed else None
        completion.save()

        return Response({
            "is_completed": completion.is_completed, 
            "completed_at": completion.completed_at
        })
