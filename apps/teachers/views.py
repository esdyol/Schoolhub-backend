"""
Teacher views.
"""

from collections import defaultdict

from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import IsAdmin, IsTeacher
from apps.classe.models import Class
from apps.classe.serializers import ClassSerializer
from apps.teachers.models import SubjectAssignment, Teacher
from apps.teachers.serializers import SubjectAssignmentSerializer, TeacherSerializer


class TeacherViewSet(viewsets.ModelViewSet):
    """Teacher management endpoints."""

    queryset = Teacher.objects.select_related('user')
    serializer_class = TeacherSerializer
    pagination_class = None
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['is_class_teacher', 'is_active']
    search_fields = ['teacher_id', 'user__first_name', 'user__last_name']
    ordering_fields = ['teacher_id', 'hire_date']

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

        school_cycle = self.request.query_params.get('school_cycle')
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            queryset = queryset.filter(subject_assignments__class_assigned__school_cycle=school_cycle).distinct()

        return queryset

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        teachers = self.get_queryset()
        assignments = SubjectAssignment.objects.select_related('teacher', 'subject', 'class_assigned')

        if request.user.is_authenticated and request.user.role != 'ADMIN':
            if request.user.school:
                assignments = assignments.filter(teacher__school=request.user.school)
            else:
                assignments = assignments.none()

        school_cycle = request.query_params.get('school_cycle')
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            assignments = assignments.filter(class_assigned__school_cycle=school_cycle)

        cycle_assignment_counts = {
            'PRIMAIRE': assignments.filter(class_assigned__school_cycle='PRIMAIRE').count(),
            'COLLEGE': assignments.filter(class_assigned__school_cycle='COLLEGE').count(),
            'SECONDAIRE': assignments.filter(class_assigned__school_cycle='SECONDAIRE').count(),
        }
        teacher_counts = {
            'PRIMAIRE': teachers.filter(subject_assignments__class_assigned__school_cycle='PRIMAIRE').distinct().count(),
            'COLLEGE': teachers.filter(subject_assignments__class_assigned__school_cycle='COLLEGE').distinct().count(),
            'SECONDAIRE': teachers.filter(subject_assignments__class_assigned__school_cycle='SECONDAIRE').distinct().count(),
        }

        latest_assignments = []
        for assignment in assignments.order_by('-created_at')[:8]:
            latest_assignments.append(
                {
                    'id': assignment.id,
                    'teacherName': assignment.teacher.user.get_full_name() or assignment.teacher.user.username,
                    'subjectName': assignment.subject.name,
                    'className': assignment.class_assigned.name,
                    'schoolCycle': assignment.class_assigned.school_cycle,
                    'academicYear': assignment.academic_year,
                }
            )

        principal_classes = Class.objects.select_related('class_teacher__user')
        if request.user.is_authenticated and request.user.role != 'ADMIN':
            if request.user.school:
                principal_classes = principal_classes.filter(school=request.user.school)
            else:
                principal_classes = principal_classes.none()

        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            principal_classes = principal_classes.filter(school_cycle=school_cycle)

        principal_assignments = [
            {
                'id': class_obj.id,
                'className': class_obj.name,
                'teacherName': class_obj.class_teacher.user.get_full_name() or class_obj.class_teacher.user.username,
                'schoolCycle': class_obj.school_cycle,
                'academicYear': class_obj.academic_year,
            }
            for class_obj in principal_classes.filter(class_teacher__isnull=False).order_by('academic_year', 'grade_level', 'name')
        ]

        return Response(
            {
                'totals': {
                    'teachers': teachers.count(),
                    'activeTeachers': teachers.filter(is_active=True).count(),
                    'assignments': assignments.count(),
                    'classTeachers': teachers.filter(is_class_teacher=True).count(),
                },
                'cycles': [
                    {
                        'id': 'PRIMAIRE',
                        'label': 'Primaire',
                        'teacherCount': teacher_counts['PRIMAIRE'],
                        'assignmentCount': cycle_assignment_counts['PRIMAIRE'],
                    },
                    {
                        'id': 'COLLEGE',
                        'label': 'College',
                        'teacherCount': teacher_counts['COLLEGE'],
                        'assignmentCount': cycle_assignment_counts['COLLEGE'],
                    },
                    {
                        'id': 'SECONDAIRE',
                        'label': 'Secondaire',
                        'teacherCount': teacher_counts['SECONDAIRE'],
                        'assignmentCount': cycle_assignment_counts['SECONDAIRE'],
                    },
                ],
                'latestAssignments': latest_assignments,
                'principalAssignments': principal_assignments,
            }
        )

    @action(detail=False, methods=['get'], url_path='my-classes', permission_classes=[IsAuthenticated, IsTeacher])
    def my_classes(self, request):
        """Return classes managed by the current teacher."""
        try:
            teacher = Teacher.objects.get(user=request.user)
        except Teacher.DoesNotExist:
            return Response({'detail': 'Professeur introuvable.'}, status=404)

        classes = Class.objects.filter(class_teacher=teacher)
        serializer = ClassSerializer(classes, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['get'], url_path='my-assignments', permission_classes=[IsAuthenticated, IsTeacher])
    def my_assignments(self, request):
        """Return classes and subjects assigned to the current teacher."""
        try:
            teacher = Teacher.objects.get(user=request.user)
        except Teacher.DoesNotExist:
            return Response({'detail': 'Professeur introuvable.'}, status=404)

        assignments = SubjectAssignment.objects.filter(teacher=teacher).select_related('subject', 'class_assigned')
        
        data = []
        for a in assignments:
            data.append({
                'id': a.id,
                'class_id': a.class_assigned.id,
                'class_name': a.class_assigned.name,
                'subject_id': a.subject.id,
                'subject_name': a.subject.name,
                'academic_year': a.academic_year
            })

        return Response(data)

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [IsAdmin()]
        return super().get_permissions()


class SubjectAssignmentViewSet(viewsets.ModelViewSet):
    """Subject assignment management endpoints."""

    queryset = SubjectAssignment.objects.select_related('teacher', 'subject', 'class_assigned')
    serializer_class = SubjectAssignmentSerializer
    pagination_class = None
    permission_classes = [IsAuthenticated, IsAdmin]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['teacher', 'subject', 'class_assigned', 'academic_year']
    ordering_fields = ['created_at']

    def get_queryset(self):
        user = self.request.user
        if user.is_authenticated and user.role == 'ADMIN':
            return self.queryset
        if user.is_authenticated and user.school:
            return self.queryset.filter(teacher__school=user.school)
        return self.queryset.none()
