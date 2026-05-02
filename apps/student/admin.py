from django.contrib import admin

from .models import Enrollment, Student

# Register your models here.

@admin.register(Student)
class StudentAdmin(admin.ModelAdmin):
    list_display = ['matricule', 'get_full_name', 'classe_actuelle', 'is_active']
    list_filter = ['classe_actuelle', 'is_active', 'admission_date']
    search_fields = ['matricule', 'user__first_name', 'user__last_name']
    
    def get_full_name(self, obj):
        return obj.user.get_full_name()
    get_full_name.short_description = 'Name'


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ['student', 'classe', 'annee_scolaire', 'status']
    list_filter = ['classe', 'annee_scolaire', 'status']
    search_fields = ['student__matricule']
