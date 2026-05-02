from django.urls import path
from .views import ImportPreviewView, ImportConfirmView, ImportTemplateView

urlpatterns = [
    path('preview/', ImportPreviewView.as_view(), name='import-preview'),
    path('confirm/', ImportConfirmView.as_view(), name='import-confirm'),
    path('template/<str:import_type>/', ImportTemplateView.as_view(), name='import-template'),
]
