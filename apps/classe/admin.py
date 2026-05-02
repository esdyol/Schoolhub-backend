"""
Class admin configuration.
"""

from django.contrib import admin
from apps.classe.models import Class, Timetable


@admin.register(Class)
class ClassAdmin(admin.ModelAdmin):
    list_display = ['name', 'school_cycle', 'level_code', 'academic_track', 'section', 'class_teacher', 'academic_year']
    list_filter = ['school_cycle', 'level_code', 'academic_year']
    search_fields = ['name', 'room_number']


@admin.register(Timetable)
class TimetableAdmin(admin.ModelAdmin):
    list_display = ['class_obj', 'created_at']
    list_filter = ['created_at']
