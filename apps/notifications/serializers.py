"""
Notification serializers.
"""

from rest_framework import serializers
from apps.notifications.models import Notification, EmailLog


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for Notification model."""
    
    class Meta:
        model = Notification
        fields = [
            'id', 'recipient', 'notification_type', 'title', 'message',
            'related_object_type', 'related_object_id', 'is_read', 'read_at',
            'created_at'
        ]
        read_only_fields = ['id', 'read_at', 'created_at']


class EmailLogSerializer(serializers.ModelSerializer):
    """Serializer for EmailLog model."""
    
    class Meta:
        model = EmailLog
        fields = [
            'id', 'recipient_email', 'subject', 'sent_at',
            'status', 'error_message'
        ]
        read_only_fields = ['id', 'sent_at']
