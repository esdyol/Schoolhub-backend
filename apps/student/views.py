"""
Student views.
"""

from django.db.models import Count, Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import IsAdmin, IsTeacherOrAdmin
from apps.classe.models import get_school_category_from_level_code
from apps.student.models import Enrollment, Student
from apps.student.serializers import (
    EnrollmentSerializer,
    StudentSerializer,
)


class StudentViewSet(viewsets.ModelViewSet):
    """Student management endpoints."""

    queryset = Student.objects.select_related('user', 'classe_actuelle', 'parent_info')
    serializer_class = StudentSerializer
    pagination_class = None
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['classe_actuelle', 'is_active']
    search_fields = ['matricule', 'user__first_name', 'user__last_name']
    ordering_fields = ['matricule', 'admission_date']

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return self.queryset.none()

        if user.role == 'ADMIN':
            queryset = self.queryset
        elif user.school:
            queryset = self.queryset.filter(school=user.school)
        else:
            return self.queryset.none()

        school_category = self.request.query_params.get('school_category')
        if school_category in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE', 'NON_CLASSE'}:
            queryset = self.filter_queryset_by_category(queryset, school_category)

        return queryset

    def filter_queryset_by_category(self, queryset, school_category):
        if school_category == 'PRIMAIRE':
            return queryset.filter(classe_actuelle__school_cycle='PRIMAIRE')
        if school_category == 'COLLEGE':
            return queryset.filter(classe_actuelle__school_cycle='COLLEGE')
        if school_category == 'SECONDAIRE':
            return queryset.filter(classe_actuelle__school_cycle='SECONDAIRE')
        return queryset.filter(classe_actuelle__isnull=True)

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [IsAdmin()]
        return super().get_permissions()

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        queryset = self.get_queryset()

        grade_counts = queryset.aggregate(
            primaire=Count('id', filter=Q(classe_actuelle__school_cycle='PRIMAIRE')),
            college=Count('id', filter=Q(classe_actuelle__school_cycle='COLLEGE')),
            secondaire=Count('id', filter=Q(classe_actuelle__school_cycle='SECONDAIRE')),
            non_classe=Count('id', filter=Q(classe_actuelle__isnull=True)),
            actifs=Count('id', filter=Q(is_active=True)),
            inactifs=Count('id', filter=Q(is_active=False)),
        )

        class_distribution = (
            queryset.filter(classe_actuelle__isnull=False)
            .values(
                'classe_actuelle__id',
                'classe_actuelle__name',
                'classe_actuelle__grade_level',
                'classe_actuelle__level_code',
                'classe_actuelle__school_cycle',
            )
            .annotate(total=Count('id'))
            .order_by('classe_actuelle__grade_level', 'classe_actuelle__name')
        )

        classes = [
            {
                'id': item['classe_actuelle__id'],
                'name': item['classe_actuelle__name'],
                'gradeLevel': item['classe_actuelle__grade_level'],
                'levelCode': item['classe_actuelle__level_code'],
                'schoolCategory': item['classe_actuelle__school_cycle'] or get_school_category_from_level_code(item['classe_actuelle__level_code']),
                'totalStudents': item['total'],
            }
            for item in class_distribution
        ]

        return Response(
            {
                'totals': {
                    'all': queryset.count(),
                    'active': grade_counts['actifs'],
                    'inactive': grade_counts['inactifs'],
                    'primaire': grade_counts['primaire'],
                    'college': grade_counts['college'],
                    'secondaire': grade_counts['secondaire'],
                    'nonClasse': grade_counts['non_classe'],
                },
                'categories': [
                    {
                        'id': 'ALL',
                        'label': 'Tous',
                        'description': "Vue globale de l'effectif eleve.",
                        'count': queryset.count(),
                    },
                    {
                        'id': 'PRIMAIRE',
                        'label': 'Primaire',
                        'description': 'Classes de 1 a 6.',
                        'count': grade_counts['primaire'],
                    },
                    {
                        'id': 'COLLEGE',
                        'label': 'College',
                        'description': 'Classes de 7 a 10.',
                        'count': grade_counts['college'],
                    },
                    {
                        'id': 'SECONDAIRE',
                        'label': 'Secondaire',
                        'description': 'Classes de 11 et plus.',
                        'count': grade_counts['secondaire'],
                    },
                    {
                        'id': 'NON_CLASSE',
                        'label': 'Non classes',
                        'description': 'Eleves sans classe actuelle.',
                        'count': grade_counts['non_classe'],
                    },
                ],
                'classes': classes,
            }
        )


class EnrollmentViewSet(viewsets.ModelViewSet):
    """Enrollment management endpoints."""

    queryset = Enrollment.objects.select_related('student', 'classe')
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated, IsTeacherOrAdmin]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'classe', 'annee_scolaire', 'status']
    ordering_fields = ['enrollment_date']

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.school:
            return self.queryset.filter(student__school=user.school)
        return self.queryset.none()
