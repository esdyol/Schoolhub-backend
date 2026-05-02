"""
Subject serializers.
"""

from rest_framework import serializers

from apps.subjects.models import Subject, SubjectClassAssignment


class SubjectClassAssignmentSerializer(serializers.ModelSerializer):
    class_name = serializers.SerializerMethodField(read_only=True)
    school_cycle = serializers.SerializerMethodField(read_only=True)
    level_code = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = SubjectClassAssignment
        fields = [
            'id',
            'subject',
            'class_obj',
            'class_name',
            'school_cycle',
            'level_code',
            'academic_year',
            'is_active',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_class_name(self, obj):
        return obj.class_obj.name

    def get_school_cycle(self, obj):
        return obj.class_obj.school_cycle

    def get_level_code(self, obj):
        return obj.class_obj.level_code


class SubjectSerializer(serializers.ModelSerializer):
    """Serializer for Subject model."""

    school_categories = serializers.SerializerMethodField(read_only=True)
    class_assignments = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Subject
        fields = [
            'id',
            'code',
            'name',
            'description',
            'credit_hours',
            'grade_levels',
            'is_mandatory',
            'school_categories',
            'class_assignments',
        ]
        read_only_fields = ['id']

    def get_school_categories(self, obj):
        categories = []
        assignments = obj.class_assignments.select_related('class_obj').filter(is_active=True)
        for assignment in assignments:
            category = assignment.class_obj.school_cycle
            if category and category not in categories:
                categories.append(category)
        return categories

    def get_class_assignments(self, obj):
        request = self.context.get('request')
        assignments = obj.class_assignments.select_related('class_obj').filter(is_active=True)

        if request and getattr(request, 'user', None) and request.user.is_authenticated and request.user.role != 'ADMIN':
            if request.user.school:
                assignments = assignments.filter(class_obj__school=request.user.school)
            else:
                assignments = assignments.none()

        return [
            {
                'id': assignment.id,
                'classId': assignment.class_obj.id,
                'name': assignment.class_obj.name,
                'schoolCycle': assignment.class_obj.school_cycle,
                'levelCode': assignment.class_obj.level_code,
                'academicTrack': assignment.class_obj.academic_track,
                'academicYear': assignment.academic_year,
            }
            for assignment in assignments.order_by('class_obj__grade_level', 'class_obj__name')
        ]
