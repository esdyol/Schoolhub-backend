from django.shortcuts import render
from .models import Parent
from .serializers import ParentSerializer
from rest_framework import viewsets
from rest_framework import filters
from apps.authentication.permissions import IsParent
# Create your views here.

class ParentViewSet(viewsets.ModelViewSet):
    """Parent management endpoints."""
    
    queryset = Parent.objects.all()
    serializer_class = ParentSerializer
    permission_classes = [IsParent]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['first_name', 'last_name', 'email']
    ordering_fields = ['first_name', 'last_name', 'created_at']
    ordering = ['last_name', 'first_name']

    def get_permissions(self):
        if self.action in ['create', 'destroy']:
            return [IsParent()]
        return super().get_permissions()
