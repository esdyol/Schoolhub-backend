"""
Teacher app models.
"""

from django.db import models
from django.conf import settings
from core.mixins import TenantMixin


class Teacher(TenantMixin):
    """Teacher profile with employment information."""
    
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='teacher_profile'
    )
    teacher_id = models.CharField(max_length=20, unique=True)
    hire_date = models.DateField()
    qualification = models.CharField(max_length=200)
    specialization = models.CharField(max_length=100)
    is_class_teacher = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'teachers'
        indexes = [
            models.Index(fields=['teacher_id']),
        ]
        verbose_name = 'Teacher'
        verbose_name_plural = 'Teachers'
    
    def __str__(self):
        return f"{self.teacher_id} - {self.user.get_full_name()}"


class SubjectAssignment(models.Model):
    """Many-to-Many relationship between Teachers and Subjects."""
    
    teacher = models.ForeignKey(
        Teacher,
        on_delete=models.CASCADE,
        related_name='subject_assignments'
    )
    subject = models.ForeignKey(
        'subjects.Subject',
        on_delete=models.CASCADE
    )
    class_assigned = models.ForeignKey(
        'classe.Class',
        on_delete=models.CASCADE
    )
    academic_year = models.CharField(max_length=9)  # e.g., "2024-2025"
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'subject_assignments'
        unique_together = ['teacher', 'subject', 'class_assigned', 'academic_year']
    
    def __str__(self):
        return f"{self.teacher.teacher_id} - {self.subject.name}"
