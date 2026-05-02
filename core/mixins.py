from django.db import models

class TenantMixin(models.Model):
    """
    Mixin for models that belong to a specific school.
    """
    school = models.ForeignKey(
        'authentication.School',
        on_delete=models.CASCADE,
        related_name="%(class)s_set",
        null=True,
        blank=True
    )

    class Meta:
        abstract = True

class TenantManager(models.Manager):
    """
    Manager to filter querysets by the user's school.
    """
    def get_queryset(self):
        # We need a way to pass the school_id here, 
        # usually via middleware or manually in the view.
        return super().get_queryset()
