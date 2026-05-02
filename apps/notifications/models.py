"""
Notifications app models.
"""

from django.db import models
from django.conf import settings


class Notification(models.Model):
    """System notifications for users."""
    
    NOTIFICATION_TYPES = [
        ('GRADE', 'Grade Posted'),
        ('PAYMENT', 'Payment Reminder'),
        ('ANNOUNCEMENT', 'Announcement'),
        ('ATTENDANCE', 'Attendance Alert'),
        ('EVENT', 'School Event'),
        ('BULLETIN_DOWNLOAD', 'Bulletin Downloaded'),
        ('OTHER', 'Other'),
    ]
    
    recipient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='notifications'
    )
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES)
    title = models.CharField(max_length=200)
    message = models.TextField()
    related_object_type = models.CharField(max_length=50, blank=True)
    related_object_id = models.IntegerField(null=True, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.recipient.email}"


class EmailLog(models.Model):
    """Log of sent emails."""
    
    recipient_email = models.EmailField()
    subject = models.CharField(max_length=255)
    sent_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(
        max_length=20,
        choices=[
            ('SUCCESS', 'Success'),
            ('FAILED', 'Failed'),
            ('PENDING', 'Pending'),
        ],
        default='PENDING'
    )
    error_message = models.TextField(blank=True)
    
    class Meta:
        db_table = 'email_logs'
        ordering = ['-sent_at']
    
    def __str__(self):
        return f"Email to {self.recipient_email}"
