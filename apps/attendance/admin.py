from django.contrib import admin

from apps.attendance.models import AttendanceRecord


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ['student', 'class_obj', 'attendance_date', 'status', 'recorded_by']
    list_filter = ['status', 'attendance_date', 'class_obj__school_cycle', 'class_obj__academic_year']
    search_fields = ['student__matricule', 'student__user__first_name', 'student__user__last_name', 'class_obj__name']
