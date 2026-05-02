"""
Notification views.
"""

from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework import filters

from apps.notifications.models import Notification, EmailLog
from apps.notifications.serializers import NotificationSerializer, EmailLogSerializer


class NotificationViewSet(viewsets.ModelViewSet):
    """Notification management endpoints."""
    
    serializer_class = NotificationSerializer
    pagination_class = None
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['notification_type', 'is_read']
    ordering_fields = ['created_at']
    
    def get_queryset(self):
        """Get notifications for the current user."""
        return Notification.objects.filter(recipient=self.request.user)
    
    @action(detail=False, methods=['post'])
    def mark_all_as_read(self, request):
        """Mark all notifications as read."""
        self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({'message': 'All notifications marked as read.'})
    
    @action(detail=True, methods=['post'])
    def mark_as_read(self, request, pk=None):
        """Mark a single notification as read."""
        notification = self.get_object()
        notification.is_read = True
        notification.save()
        return Response({'message': 'Notification marked as read.'})


class EmailLogViewSet(viewsets.ReadOnlyModelViewSet):
    """Email log viewing endpoints."""
    
    queryset = EmailLog.objects.all()
    serializer_class = EmailLogSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.OrderingFilter]
    filterset_fields = ['status']
    ordering_fields = ['sent_at']


class SendAnnouncementView(APIView):
    """
    POST /api/notifications/send-announcement/
    Body: { title, message, target: 'ALL'|'PARENTS'|'TEACHERS', send_email: bool }
    Creates in-app notifications for the targeted group and optionally sends emails.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.role != 'ADMIN':
            return Response({'error': 'Acces reserve aux administrateurs.'}, status=403)

        title = request.data.get('title', '').strip()
        message = request.data.get('message', '').strip()
        target = request.data.get('target', 'ALL').upper()
        send_email = request.data.get('send_email', False)

        if not title or not message:
            return Response({'error': 'Le titre et le message sont obligatoires.'}, status=400)

        school = user.school
        if not school:
            return Response({'error': 'Aucune ecole associee a votre compte.'}, status=400)

        from apps.authentication.models import CustomUser

        # Build recipient queryset based on target
        recipients_qs = CustomUser.objects.filter(school=school, is_active=True)
        if target == 'PARENTS':
            recipients_qs = recipients_qs.filter(role='PARENT')
        elif target == 'TEACHERS':
            recipients_qs = recipients_qs.filter(role='TEACHER')
        elif target == 'ALL':
            recipients_qs = recipients_qs.exclude(role='ADMIN')
        else:
            return Response({'error': f"Cible inconnue: {target}. Utilisez ALL, PARENTS ou TEACHERS."}, status=400)

        recipient_list = list(recipients_qs)

        # Create in-app notifications
        notifications = []
        for recipient in recipient_list:
            notifications.append(Notification(
                recipient=recipient,
                notification_type='ANNOUNCEMENT',
                title=title,
                message=message,
            ))
        Notification.objects.bulk_create(notifications)

        email_sent_count = 0

        # Optionally send emails
        if send_email:
            import threading

            email_addresses = [
                r.email for r in recipient_list
                if r.email and '@' in r.email and not r.email.endswith('@school.local')
            ]

            def send_emails_async():
                from django.core.mail import EmailMessage
                from django.conf import settings

                if not email_addresses:
                    return

                email = EmailMessage(
                    subject=f"[{school.name}] {title}",
                    body=f"Bonjour,\n\n{message}\n\nCordialement,\nLa Direction - {school.name}",
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    to=[settings.DEFAULT_FROM_EMAIL],
                    bcc=email_addresses,
                )
                try:
                    email.send(fail_silently=False)
                    for addr in email_addresses:
                        EmailLog.objects.create(
                            recipient_email=addr,
                            subject=title,
                            status='SUCCESS',
                        )
                except Exception as e:
                    for addr in email_addresses:
                        EmailLog.objects.create(
                            recipient_email=addr,
                            subject=title,
                            status='FAILED',
                            error_message=str(e),
                        )

            threading.Thread(target=send_emails_async).start()
            email_sent_count = len(email_addresses)

        target_labels = {'ALL': 'Tout le monde', 'PARENTS': 'Parents', 'TEACHERS': 'Professeurs'}

        return Response({
            'success': True,
            'notifications_created': len(notifications),
            'emails_queued': email_sent_count if send_email else 0,
            'target': target_labels.get(target, target),
            'message': f"Annonce envoyee a {len(notifications)} destinataire(s)."
                       + (f" {email_sent_count} email(s) en cours d'envoi." if send_email else ""),
        }, status=201)
