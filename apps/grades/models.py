"""
Grades app models.
"""

from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, MaxValueValidator


class Exam(models.Model):
    """Examination/Assessment definition."""
    
    class ExamType(models.TextChoices):
        QUIZ = 'QUIZ', 'Quiz'
        MIDTERM = 'MIDTERM', 'Midterm Exam'
        FINAL = 'FINAL', 'Final Exam'
        ASSIGNMENT = 'ASSIGNMENT', 'Assignment'
        PROJECT = 'PROJECT', 'Project'
        PRACTICAL = 'PRACTICAL', 'Practical'
    
    name = models.CharField(max_length=100)
    exam_type = models.CharField(max_length=20, choices=ExamType.choices)
    term = models.CharField(
        max_length=20,
        choices=[
            ('FIRST', '1er Trimestre'),
            ('SECOND', '2eme Trimestre'),
            ('THIRD', '3eme Trimestre'),
        ],
        default='FIRST'
    )
    subject = models.ForeignKey(
        'subjects.Subject',
        on_delete=models.CASCADE,
        related_name='exams'
    )
    class_obj = models.ForeignKey(
        'classe.Class',
        on_delete=models.CASCADE,
        related_name='exams'
    )
    total_marks = models.IntegerField(default=100)
    pass_marks = models.IntegerField(default=40)
    exam_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'exams'
        ordering = ['-exam_date']
    
    def __str__(self):
        return f"{self.name} - {self.subject.name} ({self.get_term_display()})"


class Grade(models.Model):
    """Individual grade for a student in an exam."""
    
    student = models.ForeignKey(
        'student.Student',
        on_delete=models.CASCADE,
        related_name='grades'
    )
    exam = models.ForeignKey(
        Exam,
        on_delete=models.CASCADE,
        related_name='grades'
    )
    marks = models.FloatField(
        validators=[MinValueValidator(0), MaxValueValidator(100)]
    )
    grade_letter = models.CharField(max_length=2, blank=True)  # A, B, C, etc.
    comments = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'grades'
        unique_together = ['student', 'exam']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.student.matricule} - {self.exam.name}"
    
    def save(self, *args, **kwargs):
        """Calculate grade letter based on marks."""
        if self.marks >= 90:
            self.grade_letter = 'A'
        elif self.marks >= 80:
            self.grade_letter = 'B'
        elif self.marks >= 70:
            self.grade_letter = 'C'
        elif self.marks >= 60:
            self.grade_letter = 'D'
        else:
            self.grade_letter = 'F'
        super().save(*args, **kwargs)


class ReportCard(models.Model):
    """Student's report card for an academic term."""
    
    student = models.ForeignKey(
        'student.Student',
        on_delete=models.CASCADE,
        related_name='report_cards'
    )
    academic_year = models.CharField(max_length=9)  # e.g., "2024-2025"
    term = models.CharField(
        max_length=20,
        choices=[
            ('FIRST', 'First Term'),
            ('SECOND', 'Second Term'),
            ('THIRD', 'Third Term'),
        ]
    )
    gpa = models.FloatField(validators=[MinValueValidator(0), MaxValueValidator(4.0)])
    overall_grade = models.CharField(max_length=2)
    generated_date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'report_cards'
        unique_together = ['student', 'academic_year', 'term']
    
    def __str__(self):
        return f"{self.student.matricule} - {self.academic_year} {self.term}"


class BulletinAvailability(models.Model):
    """Tracks which term/year bulletins are available for parent download.
    Only an admin can create/toggle these records."""

    school = models.ForeignKey(
        'authentication.School',
        on_delete=models.CASCADE,
        related_name='bulletin_availabilities'
    )
    academic_year = models.CharField(max_length=9)  # e.g. "2025-2026"
    term = models.CharField(
        max_length=20,
        choices=[
            ('FIRST', '1er Trimestre'),
            ('SECOND', '2eme Trimestre'),
            ('THIRD', '3eme Trimestre'),
        ]
    )
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    is_available = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    published_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='published_bulletins'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'bulletin_availability'
        unique_together = ['school', 'academic_year', 'term']
        ordering = ['-academic_year', 'term']

    def __str__(self):
        status = "Disponible" if self.is_available else "Non disponible"
        return f"Bulletin {self.academic_year} {self.term} - {status}"

class SubjectTermCompletion(models.Model):
    """Tracks if a teacher has finished grading a subject for a specific class and term."""
    class_obj = models.ForeignKey('classe.Class', on_delete=models.CASCADE, related_name='term_completions')
    subject = models.ForeignKey('subjects.Subject', on_delete=models.CASCADE, related_name='term_completions')
    teacher = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    academic_year = models.CharField(max_length=9)
    term = models.CharField(
        max_length=20,
        choices=[
            ('FIRST', '1er Trimestre'),
            ('SECOND', '2eme Trimestre'),
            ('THIRD', '3eme Trimestre'),
        ]
    )
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'subject_term_completion'
        unique_together = ['class_obj', 'subject', 'academic_year', 'term']

    def __str__(self):
        return f"{self.subject.name} - {self.class_obj.name} - {self.term} ({'Fini' if self.is_completed else 'En cours'})"
