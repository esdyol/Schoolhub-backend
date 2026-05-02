from django.contrib import admin

from .models import NationalExamResult


@admin.register(NationalExamResult)
class NationalExamResultAdmin(admin.ModelAdmin):
    list_display = [
        'exam_type',
        'series_label',
        'academic_year',
        'school',
        'present_count',
        'admitted_count',
        'display_order',
    ]
    list_filter = ['exam_type', 'academic_year', 'school']
    search_fields = ['series_label', 'academic_year', 'school__name']
    ordering = ['-academic_year', 'exam_type', 'display_order', 'series_label']
