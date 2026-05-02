"""
Grade admin configuration.
"""

from django.contrib import admin
from apps.grades.models import Exam, Grade, ReportCard, BulletinAvailability


@admin.register(Exam)
class ExamAdmin(admin.ModelAdmin):
    list_display = ['name', 'exam_type', 'subject', 'class_obj', 'exam_date']
    list_filter = ['exam_type', 'exam_date', 'subject']
    search_fields = ['name']


@admin.register(Grade)
class GradeAdmin(admin.ModelAdmin):
    list_display = ['student', 'exam', 'marks', 'grade_letter']
    list_filter = ['grade_letter', 'exam']
    search_fields = ['student__student_id']


@admin.register(ReportCard)
class ReportCardAdmin(admin.ModelAdmin):
    list_display = ['student', 'academic_year', 'term', 'gpa', 'overall_grade']
    list_filter = ['academic_year', 'term']
    search_fields = ['student__student_id']


@admin.register(BulletinAvailability)
class BulletinAvailabilityAdmin(admin.ModelAdmin):
    list_display = ['school', 'academic_year', 'term', 'is_available', 'published_at', 'published_by']
    list_filter = ['academic_year', 'term', 'is_available']
    list_editable = ['is_available']

