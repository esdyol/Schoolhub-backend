from django.db import models


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = 'PRESENT', 'Present'
        ABSENT = 'ABSENT', 'Absent'
        LATE = 'LATE', 'Late'
        EXCUSED = 'EXCUSED', 'Excused'

    student = models.ForeignKey(
        'student.Student',
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )
    class_obj = models.ForeignKey(
        'classe.Class',
        on_delete=models.CASCADE,
        related_name='attendance_records'
    )
    attendance_date = models.DateField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PRESENT)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        'authentication.CustomUser',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='recorded_attendance'
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'attendance_records'
        ordering = ['-attendance_date', 'student__matricule']
        unique_together = ['student', 'class_obj', 'attendance_date']

    def save(self, *args, **kwargs):
        if not self.class_obj_id and self.student_id:
            self.class_obj = self.student.classe_actuelle
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.matricule} - {self.attendance_date} - {self.status}"
