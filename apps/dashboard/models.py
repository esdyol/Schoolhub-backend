from django.core.exceptions import ValidationError
from django.db import models

from core.mixins import TenantMixin


class NationalExamResult(TenantMixin):
    class ExamType(models.TextChoices):
        CEP = 'CEP', 'CEP'
        BEPC = 'BEPC', 'BEPC'
        BAC = 'BAC', 'BAC'

    academic_year = models.CharField(max_length=9)
    exam_type = models.CharField(max_length=10, choices=ExamType.choices)
    series_label = models.CharField(max_length=50)
    present_count = models.PositiveIntegerField(default=0)
    admitted_count = models.PositiveIntegerField(default=0)
    display_order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'national_exam_results'
        ordering = ['academic_year', 'exam_type', 'display_order', 'series_label']
        unique_together = ['school', 'academic_year', 'exam_type', 'series_label']
        verbose_name = 'National exam result'
        verbose_name_plural = 'National exam results'

    def clean(self):
        if self.admitted_count > self.present_count:
            raise ValidationError({'admitted_count': "Le nombre d'admis ne peut pas depasser le nombre de presents."})

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)

    def __str__(self):
        school_name = self.school.name if self.school else 'Global'
        return f'{self.exam_type} {self.series_label} - {self.academic_year} ({school_name})'
