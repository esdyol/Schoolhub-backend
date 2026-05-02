"""
Subject views.
"""

from collections import defaultdict

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import IsAdmin
from apps.classe.models import Class
from apps.subjects.models import Subject, SubjectClassAssignment
from apps.subjects.serializers import SubjectClassAssignmentSerializer, SubjectSerializer


class SubjectViewSet(viewsets.ModelViewSet):
    """Subject management endpoints."""

    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_mandatory']
    search_fields = ['code', 'name']
    ordering_fields = ['code', 'name']

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        classes = Class.objects.all()
        if request.user.is_authenticated and request.user.role != 'ADMIN':
            if request.user.school:
                classes = classes.filter(school=request.user.school)
            else:
                classes = classes.none()

        assignments = SubjectClassAssignment.objects.select_related('subject', 'class_obj').filter(is_active=True)
        if request.user.is_authenticated and request.user.role != 'ADMIN':
            if request.user.school:
                assignments = assignments.filter(class_obj__school=request.user.school)
            else:
                assignments = assignments.none()

        class_counts = {
            'PRIMAIRE': classes.filter(school_cycle='PRIMAIRE').count(),
            'COLLEGE': classes.filter(school_cycle='COLLEGE').count(),
            'SECONDAIRE': classes.filter(school_cycle='SECONDAIRE').count(),
        }

        cycle_subject_sets = defaultdict(set)
        cycle_classes = {'PRIMAIRE': [], 'COLLEGE': [], 'SECONDAIRE': []}

        ordered_classes = classes.order_by('grade_level', 'name')
        for class_obj in ordered_classes:
            cycle_classes[class_obj.school_cycle].append(
                {
                    'id': class_obj.id,
                    'name': class_obj.name,
                    'levelCode': class_obj.level_code,
                    'academicTrack': class_obj.academic_track,
                    'academicYear': class_obj.academic_year,
                    'studentsCount': class_obj.students.count(),
                }
            )

        for assignment in assignments:
            cycle_subject_sets[assignment.class_obj.school_cycle].add(assignment.subject_id)

        return Response(
            {
                'totals': {
                    'subjects': Subject.objects.count(),
                    'mandatory': Subject.objects.filter(is_mandatory=True).count(),
                    'classes': classes.count(),
                    'assignments': assignments.count(),
                },
                'cycles': [
                    {
                        'id': 'PRIMAIRE',
                        'label': 'Primaire',
                        'description': 'Maternelles, CI, CP, CE1, CE2, CM1, CM2',
                        'classCount': class_counts['PRIMAIRE'],
                        'subjectCount': len(cycle_subject_sets['PRIMAIRE']),
                    },
                    {
                        'id': 'COLLEGE',
                        'label': 'College',
                        'description': '6eme, 5eme, 4eme, 3eme',
                        'classCount': class_counts['COLLEGE'],
                        'subjectCount': len(cycle_subject_sets['COLLEGE']),
                    },
                    {
                        'id': 'SECONDAIRE',
                        'label': 'Secondaire',
                        'description': '2nde AB/CD, 1ere AB/CD, Tle A/B/C/D',
                        'classCount': class_counts['SECONDAIRE'],
                        'subjectCount': len(cycle_subject_sets['SECONDAIRE']),
                    },
                ],
                'classesByCycle': cycle_classes,
            }
        )

    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            return [IsAdmin()]
        return super().get_permissions()


class SubjectClassAssignmentViewSet(viewsets.ModelViewSet):
    queryset = SubjectClassAssignment.objects.select_related('subject', 'class_obj')
    serializer_class = SubjectClassAssignmentSerializer
    permission_classes = [IsAuthenticated, IsAdmin]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['subject', 'class_obj', 'academic_year', 'is_active']
    ordering_fields = ['academic_year', 'created_at']

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.role == 'ADMIN':
            return self.queryset
        if user.is_authenticated and user.school:
            return self.queryset.filter(class_obj__school=user.school)
        return self.queryset.none()
