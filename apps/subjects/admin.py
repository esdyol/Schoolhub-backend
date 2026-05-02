"""
Subject admin configuration.
"""

from django.contrib import admin
from apps.subjects.models import Subject, SubjectClassAssignment


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ['code', 'name', 'credit_hours', 'is_mandatory']
    list_filter = ['is_mandatory', 'credit_hours']
    search_fields = ['code', 'name']


@admin.register(SubjectClassAssignment)
class SubjectClassAssignmentAdmin(admin.ModelAdmin):
    list_display = ['subject', 'class_obj', 'academic_year', 'is_active']
    list_filter = ['academic_year', 'is_active', 'class_obj__school_cycle']
    search_fields = ['subject__code', 'subject__name', 'class_obj__name']
