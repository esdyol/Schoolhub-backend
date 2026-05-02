"""
Authentication admin configuration.
"""

from django.contrib import admin
from apps.authentication.models import CustomUser, School, CarouselImage

class CarouselImageInline(admin.TabularInline):
    model = CarouselImage
    extra = 1

@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ['name', 'email', 'phone', 'is_active']
    search_fields = ['name', 'email']
    list_filter = ['is_active']
    prepopulated_fields = {'slug': ('name',)}
    inlines = [CarouselImageInline]


@admin.register(CustomUser)
class CustomUserAdmin(admin.ModelAdmin):
    list_display = ['username', 'email', 'role', 'is_active']
    list_filter = ['role', 'is_active', 'created_at']
    search_fields = ['username', 'email', 'first_name', 'last_name']
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        ('Personal info', {'fields': ('first_name', 'last_name', 'email', 'phone_number', 'date_of_birth')}),
        ('Role & Status', {'fields': ('role', 'is_active')}),
        ('Permissions', {'fields': ('is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('Important dates', {'fields': ('last_login', 'date_joined')}),
    )

