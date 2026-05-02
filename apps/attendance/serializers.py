from rest_framework import serializers

from apps.attendance.models import AttendanceRecord


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField(read_only=True)
    student_matricule = serializers.SerializerMethodField(read_only=True)
    class_name = serializers.SerializerMethodField(read_only=True)
    school_cycle = serializers.SerializerMethodField(read_only=True)
    academic_year = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = [
            'id',
            'student',
            'student_name',
            'student_matricule',
            'class_obj',
            'class_name',
            'school_cycle',
            'academic_year',
            'attendance_date',
            'status',
            'notes',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']

    def get_student_name(self, obj):
        return obj.student.user.get_full_name() or obj.student.user.username

    def get_student_matricule(self, obj):
        return obj.student.matricule

    def get_class_name(self, obj):
        return obj.class_obj.name

    def get_school_cycle(self, obj):
        return obj.class_obj.school_cycle

    def get_academic_year(self, obj):
        return obj.class_obj.academic_year
