"""
Teacher serializers.
"""

from rest_framework import serializers

from apps.authentication.serializers import UserSerializer
from apps.teachers.models import SubjectAssignment, Teacher


class SubjectAssignmentSerializer(serializers.ModelSerializer):
    subject_name = serializers.SerializerMethodField(read_only=True)
    class_name = serializers.SerializerMethodField(read_only=True)
    school_cycle = serializers.SerializerMethodField(read_only=True)
    level_code = serializers.SerializerMethodField(read_only=True)
    teacher_name = serializers.SerializerMethodField(read_only=True)
    teacher_specialization = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = SubjectAssignment
        fields = [
            'id',
            'teacher',
            'teacher_name',
            'teacher_specialization',
            'subject',
            'subject_name',
            'class_assigned',
            'class_name',
            'school_cycle',
            'level_code',
            'academic_year',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_subject_name(self, obj):
        return obj.subject.name

    def get_class_name(self, obj):
        return obj.class_assigned.name

    def get_school_cycle(self, obj):
        return obj.class_assigned.school_cycle

    def get_level_code(self, obj):
        return obj.class_assigned.level_code

    def get_teacher_name(self, obj):
        return obj.teacher.user.get_full_name() or obj.teacher.user.username

    def get_teacher_specialization(self, obj):
        return obj.teacher.specialization


class TeacherSerializer(serializers.ModelSerializer):
    """Serializer for Teacher model."""

    user = UserSerializer(read_only=True)
    assignments = serializers.SerializerMethodField(read_only=True)
    assignment_count = serializers.SerializerMethodField(read_only=True)
    school_categories = serializers.SerializerMethodField(read_only=True)
    principal_classes = serializers.SerializerMethodField(read_only=True)
    principalClasses = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Teacher
        fields = [
            'id',
            'user',
            'teacher_id',
            'hire_date',
            'qualification',
            'specialization',
            'is_class_teacher',
            'is_active',
            'assignment_count',
            'school_categories',
            'principal_classes',
            'principalClasses',
            'assignments',
        ]
        read_only_fields = ['id', 'teacher_id']

    def get_assignments(self, obj):
        assignments = obj.subject_assignments.select_related('subject', 'class_assigned').all()
        return [
            {
                'id': assignment.id,
                'subjectId': assignment.subject.id,
                'subjectName': assignment.subject.name,
                'classId': assignment.class_assigned.id,
                'className': assignment.class_assigned.name,
                'schoolCycle': assignment.class_assigned.school_cycle,
                'levelCode': assignment.class_assigned.level_code,
                'academicYear': assignment.academic_year,
            }
            for assignment in assignments.order_by('academic_year', 'class_assigned__grade_level', 'subject__name')
        ]

    def get_assignment_count(self, obj):
        return obj.subject_assignments.count()

    def get_school_categories(self, obj):
        categories = []
        for assignment in obj.subject_assignments.select_related('class_assigned').all():
            category = assignment.class_assigned.school_cycle
            if category and category not in categories:
                categories.append(category)
        return categories

    def get_principal_classes(self, obj):
        return [
            {
                'id': class_obj.id,
                'name': class_obj.name,
                'schoolCycle': class_obj.school_cycle,
                'academicYear': class_obj.academic_year,
            }
            for class_obj in obj.managed_classes.all().order_by('academic_year', 'grade_level', 'name')
        ]

    def get_principalClasses(self, obj):
        return self.get_principal_classes(obj)
