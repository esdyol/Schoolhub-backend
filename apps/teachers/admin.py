"""
Teacher admin configuration.
"""

from django.contrib import admin
from apps.teachers.models import Teacher, SubjectAssignment


@admin.register(Teacher)
class TeacherAdmin(admin.ModelAdmin):
    list_display = ['teacher_id', 'get_full_name', 'specialization', 'is_active']
    list_filter = ['is_class_teacher', 'is_active', 'hire_date']
    search_fields = ['teacher_id', 'user__first_name', 'user__last_name']
    
    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Name'


@admin.register(SubjectAssignment)
class SubjectAssignmentAdmin(admin.ModelAdmin):
    list_display = ['teacher', 'subject', 'class_assigned', 'academic_year']
    list_filter = ['academic_year', 'subject', 'class_assigned']
    search_fields = ['teacher__teacher_id', 'subject__name']
