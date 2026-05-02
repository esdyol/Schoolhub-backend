from rest_framework import serializers
from .models import Enrollment, Student
from apps.authentication.serializers import UserSerializer


class StudentSerializer(serializers.ModelSerializer):
    """Serializer for Student model."""

    user = UserSerializer(read_only=True)
    classe_actuelle_name = serializers.SerializerMethodField(read_only=True)
    classe_actuelle_details = serializers.SerializerMethodField(read_only=True)
    parent_full_name = serializers.SerializerMethodField(read_only=True)
    grade_level = serializers.SerializerMethodField(read_only=True)
    school_category = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Student
        fields = [
            'id', 'user', 'matricule', 'admission_date', 'classe_actuelle',
            'classe_actuelle_name', 'classe_actuelle_details', 'parent_info', 'parent_full_name',
            'address', 'contact_urgent', 'condition_medicale', 'is_active',
            'grade_level', 'school_category'
        ]
        read_only_fields = ['id', 'matricule']

    def get_classe_actuelle_name(self, obj):
        return obj.classe_actuelle.name if obj.classe_actuelle else None

    def get_classe_actuelle_details(self, obj):
        if not obj.classe_actuelle:
            return None

        return {
            'id': obj.classe_actuelle.id,
            'name': obj.classe_actuelle.name,
            'grade_level': obj.classe_actuelle.grade_level,
            'school_cycle': obj.classe_actuelle.school_cycle,
            'level_code': obj.classe_actuelle.level_code,
            'academic_year': obj.classe_actuelle.academic_year,
        }

    def get_parent_full_name(self, obj):
        if obj.parent_info:
            return f"{obj.parent_info.first_name or ''} {obj.parent_info.last_name or ''}".strip()
        return None

    def get_grade_level(self, obj):
        return obj.classe_actuelle.grade_level if obj.classe_actuelle else None

    def get_school_category(self, obj):
        if obj.classe_actuelle:
            return obj.classe_actuelle.school_category
        return 'NON_CLASSE'


class EnrollmentSerializer(serializers.ModelSerializer):
    """Serializer for Enrollment model."""
    
    class Meta:
        model = Enrollment
        fields = [
            'id', 'student', 'classe', 'annee_scolaire',
            'enrollment_date', 'status'
        ]
        read_only_fields = ['id', 'enrollment_date']
