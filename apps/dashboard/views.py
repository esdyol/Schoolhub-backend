from django.apps import apps
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.dashboard.services import build_dashboard_payload
from core.permissions import IsStaff


class DashboardStatsView(APIView):
    permission_classes = [IsAuthenticated, IsStaff]

    def get(self, request):
        user = request.user

        if user.role != 'ADMIN' and not user.school:
            return Response({'error': 'User does not belong to a school.'}, status=400)

        selected_year = request.query_params.get('academic_year')
        return Response(build_dashboard_payload(user=user, selected_year=selected_year))


class LandingInfoView(APIView):
    """Public endpoint returning school info for the landing page."""
    permission_classes = [AllowAny]

    def get(self, request):
        from apps.authentication.models import School
        from apps.student.models import Student
        from apps.teachers.models import Teacher
        from apps.grades.models import Grade
        from apps.dashboard.models import NationalExamResult
        from apps.classe.models import Class
        from django.db.models import Avg, Sum

        school = School.objects.filter(is_active=True).first()
        school_name = school.name if school else 'SchoolHub'
        school_motto = "Une école exigeante, lisible et rassurante pour les familles."

        # Fetch counts
        students_count = Student.objects.filter(is_active=True).count()
        teachers_count = Teacher.objects.filter(is_active=True).count()
        classes_count = Class.objects.filter(school=school).count() if school else 0

        # Global success rate
        total_present = NationalExamResult.objects.filter(school=school).aggregate(total=Sum('present_count'))['total'] or 0
        total_admitted = NationalExamResult.objects.filter(school=school).aggregate(total=Sum('admitted_count'))['total'] or 0
        global_rate = round((total_admitted / total_present) * 100, 1) if total_present > 0 else 88.0

        quick_stats = [
            {'value': f"{global_rate}%", 'label': 'taux global de réussite'},
            {'value': f"{max(teachers_count, 10)}+", 'label': 'enseignants et encadreurs'},
            {'value': str(max(classes_count, 5)), 'label': 'espaces pédagogiques actifs'},
            {'value': '6j/7', 'label': 'suivi scolaire continu'},
        ]

        # Exam results
        exam_results_db = NationalExamResult.objects.filter(school=school).values('exam_type').annotate(
            present=Sum('present_count'),
            admitted=Sum('admitted_count')
        )
        
        exam_results = []
        for res in exam_results_db:
            present = res['present'] or 0
            admitted = res['admitted'] or 0
            failed = present - admitted
            rate = round((admitted / present) * 100, 1) if present > 0 else 0
            exam_results.append({
                'exam': res['exam_type'],
                'participants': present,
                'passed': admitted,
                'failed': failed,
                'rate': f"{rate}%"
            })

        # Carousel Images
        carousel_images_db = school.carousel_images.filter(is_active=True).order_by('display_order') if school else []
        carousel_images = []
        for img in carousel_images_db:
            if img.image:
                carousel_images.append({
                    'url': request.build_absolute_uri(img.image.url),
                    'caption': img.caption
                })

        response_data = {
            'school_name': school_name,
            'school_motto': school_motto,
            'quickStats': quick_stats,
            'carousel_images': carousel_images
        }
        
        if exam_results:
            response_data['examResults'] = exam_results

        return Response(response_data)


class FullBackendStatsView(APIView):
    permission_classes = [IsAuthenticated, IsStaff]

    def get(self, request):
        stats = {}
        allowed_apps = {
            'authentication',
            'student',
            'teachers',
            'classe',
            'grades',
            'notifications',
            'payments',
            'subjects',
            'parent',
            'dashboard',
        }

        for app_config in apps.get_app_configs():
            if app_config.label not in allowed_apps:
                continue
            for model in app_config.get_models():
                key = f"{app_config.label}.{model._meta.model_name}"
                try:
                    stats[key] = model.objects.count()
                except Exception:
                    stats[key] = None

        return Response(stats)
