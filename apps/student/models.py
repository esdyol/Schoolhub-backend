from django.db import models
from django.conf import settings
from core.mixins import TenantMixin
# Create your models here.

class Student(TenantMixin):
    user = models.OneToOneField(settings.AUTH_USER_MODEL,
                                 on_delete=models.CASCADE,
                                 related_name='student_profile'
                                 )
    matricule = models.CharField(max_length=20, unique=True)
    date_of_birth = models.DateField()
    address = models.TextField(max_length=255)
    phone_number = models.CharField(max_length=20)
    admission_date = models.DateField()
    classe_actuelle = models.ForeignKey('classe.Class', 
                                        on_delete=models.SET_NULL, 
                                        null=True,
                                        related_name='students'
                                        )

    parent_info = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='parent_students'
    )

    contact_urgent = models.CharField(max_length=20, blank=True, null=True)
    condition_medicale = models.TextField(blank=True, null=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'students'
        ordering = ['matricule']
        indexes = [
            models.Index(fields=['matricule']),
            models.Index(fields=['classe_actuelle']),
        ]
        verbose_name = 'Student'
        verbose_name_plural = 'Students'
    def __str__(self):
        return f"{self.matricule} - {self.user.get_full_name()}"
    

class Enrollment(TenantMixin):
    student = models.ForeignKey(Student,
                                 on_delete=models.CASCADE, 
                                 related_name='enrollments')
    classe = models.ForeignKey('classe.Class', 
                               on_delete=models.CASCADE, 
                               related_name='enrollments')
    annee_scolaire = models.CharField(max_length=9)  # Format: "2023-2024"
    enrollment_date = models.DateField(auto_now_add=True)
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('inactive', 'Inactive'),
        ('dropped', 'Dropped'),
        ('completed', 'Completed'),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='active'
    )
    class Meta:
        db_table = 'enrollments'
        unique_together = ['student', 'classe', 'annee_scolaire']
        verbose_name = 'Enrollment'
        verbose_name_plural = 'Enrollments'

    def __str__(self):
        return f"{self.student.matricule} enrolled in {self.classe.name}"
