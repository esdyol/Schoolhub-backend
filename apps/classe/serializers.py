"""
Class serializers.
"""

from rest_framework import serializers
from apps.classe.models import Class, Timetable


class ClassSerializer(serializers.ModelSerializer):
    """Serializer for Class model."""

    students_count = serializers.SerializerMethodField(read_only=True)
    studentsCount = serializers.SerializerMethodField(read_only=True)
    class_teacher_name = serializers.SerializerMethodField(read_only=True)
    classTeacherName = serializers.SerializerMethodField(read_only=True)
    school_category = serializers.SerializerMethodField(read_only=True)
    academicYear = serializers.SerializerMethodField(read_only=True)
    roomNumber = serializers.SerializerMethodField(read_only=True)
    capacity = serializers.SerializerMethodField(read_only=True)
    
    class Meta:
        model = Class
        fields = [
            'id', 'name', 'grade_level', 'section', 'school_cycle', 'level_code', 'academic_track',
            'school_category', 'class_teacher',
            'class_teacher_name', 'academic_year', 'max_capacity', 'room_number',
            'students_count', 'studentsCount', 'classTeacherName', 'academicYear',
            'roomNumber', 'capacity'
        ]
        read_only_fields = ['id']

    def get_students_count(self, obj):
        # Use related_name 'students' on Student.classe_actuelle
        return obj.students.count()

    def get_studentsCount(self, obj):
        return self.get_students_count(obj)

    def get_class_teacher_name(self, obj):
        if obj.class_teacher and hasattr(obj.class_teacher, 'user'):
            return obj.class_teacher.user.get_full_name()
        return None

    def get_classTeacherName(self, obj):
        return self.get_class_teacher_name(obj)

    def get_school_category(self, obj):
        return obj.school_category

    def get_academicYear(self, obj):
        return obj.academic_year

    def get_roomNumber(self, obj):
        return obj.room_number

    def get_capacity(self, obj):
        return obj.max_capacity


class TimetableSerializer(serializers.ModelSerializer):
    """Serializer for Timetable model."""
    
    class Meta:
        model = Timetable
        fields = [
            'id', 'class_obj', 'schedule', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
