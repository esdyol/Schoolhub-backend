"""
Subject app models.
"""

from django.db import models


class Subject(models.Model):
    """Academic subject/course."""

    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)
    credit_hours = models.IntegerField(default=3)
    grade_levels = models.JSONField(default=list)
    is_mandatory = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'subjects'
        ordering = ['code']
        verbose_name = 'Subject'
        verbose_name_plural = 'Subjects'

    def __str__(self):
        return f"{self.code} - {self.name}"


class SubjectClassAssignment(models.Model):
    """Explicit association between a subject and a class for an academic year."""

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name='class_assignments'
    )
    class_obj = models.ForeignKey(
        'classe.Class',
        on_delete=models.CASCADE,
        related_name='subject_assignments'
    )
    academic_year = models.CharField(max_length=9)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'subject_class_assignments'
        ordering = ['academic_year', 'class_obj__grade_level', 'subject__code']
        unique_together = ['subject', 'class_obj', 'academic_year']
        verbose_name = 'Subject class assignment'
        verbose_name_plural = 'Subject class assignments'

    def save(self, *args, **kwargs):
        if not self.academic_year:
            self.academic_year = self.class_obj.academic_year
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.subject.code} -> {self.class_obj.name} ({self.academic_year})"
