from .models import Parent
from rest_framework import serializers

class ParentSerializer(serializers.ModelSerializer):
    """Serializer for Parent model."""
    
    class Meta:
        model = Parent
        fields = ['id', 'first_name', 'last_name', 'email', 'phone_number', 'created_at']
        read_only_fields = ['id', 'created_at']

