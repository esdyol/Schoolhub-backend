from django.db.models import Count, Q
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.attendance.models import AttendanceRecord
from apps.attendance.serializers import AttendanceRecordSerializer
from apps.authentication.permissions import IsAdmin, IsTeacherOrAdmin
from apps.classe.models import Class


class AttendanceRecordViewSet(viewsets.ModelViewSet):
    queryset = AttendanceRecord.objects.select_related('student__user', 'class_obj')
    serializer_class = AttendanceRecordSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['student', 'class_obj', 'status', 'attendance_date']
    ordering_fields = ['attendance_date', 'created_at']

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
        attendance_date = self.request.query_params.get('attendance_date')

        if academic_year:
            queryset = queryset.filter(class_obj__academic_year=academic_year)
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            queryset = queryset.filter(class_obj__school_cycle=school_cycle)
        if class_id:
            queryset = queryset.filter(class_obj_id=class_id)
        if attendance_date:
            queryset = queryset.filter(attendance_date=attendance_date)

        return queryset

    @action(detail=False, methods=['get'], url_path='summary')
    def summary(self, request):
        records = self.get_queryset()
        user = request.user

        classes = Class.objects.all()
        if user.is_authenticated and user.role != 'ADMIN':
            if user.school:
                classes = classes.filter(school=user.school)
            else:
                classes = classes.none()

        academic_year = request.query_params.get('academic_year')
        school_cycle = request.query_params.get('school_cycle')
        if academic_year:
            classes = classes.filter(academic_year=academic_year)
        if school_cycle in {'PRIMAIRE', 'COLLEGE', 'SECONDAIRE'}:
            classes = classes.filter(school_cycle=school_cycle)

        cycle_breakdown = []
        for cycle in ['PRIMAIRE', 'COLLEGE', 'SECONDAIRE']:
            cycle_records = records.filter(class_obj__school_cycle=cycle)
            cycle_breakdown.append(
                {
                    'id': cycle,
                    'label': 'Primaire' if cycle == 'PRIMAIRE' else 'College' if cycle == 'COLLEGE' else 'Secondaire',
                    'present': cycle_records.filter(status='PRESENT').count(),
                    'absent': cycle_records.filter(status='ABSENT').count(),
                    'late': cycle_records.filter(status='LATE').count(),
                    'excused': cycle_records.filter(status='EXCUSED').count(),
                    'classCount': classes.filter(school_cycle=cycle).count(),
                }
            )

        class_breakdown = (
            records.values('class_obj__id', 'class_obj__name', 'class_obj__school_cycle')
            .annotate(
                present=Count('id', filter=Q(status='PRESENT')),
                absent=Count('id', filter=Q(status='ABSENT')),
                late=Count('id', filter=Q(status='LATE')),
                excused=Count('id', filter=Q(status='EXCUSED')),
            )
            .order_by('class_obj__name')
        )

        academic_years = list(
          Class.objects.order_by('-academic_year').values_list('academic_year', flat=True).distinct()
        )

        return Response(
            {
                'academicYears': [year for year in academic_years if year],
                'totals': {
                    'records': records.count(),
                    'present': records.filter(status='PRESENT').count(),
                    'absent': records.filter(status='ABSENT').count(),
                    'late': records.filter(status='LATE').count(),
                },
                'cycles': cycle_breakdown,
                'classBreakdown': [
                    {
                        'id': item['class_obj__id'],
                        'name': item['class_obj__name'],
                        'schoolCycle': item['class_obj__school_cycle'],
                        'present': item['present'],
                        'absent': item['absent'],
                        'late': item['late'],
                        'excused': item['excused'],
                    }
                    for item in class_breakdown
                ],
            }
        )

    def perform_create(self, serializer):
        serializer.save(recorded_by=self.request.user)

    def get_permissions(self):
        if self.action in ['create', 'update', 'destroy']:
            return [IsTeacherOrAdmin()]
        return super().get_permissions()
