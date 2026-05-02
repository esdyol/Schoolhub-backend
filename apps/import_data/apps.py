from django.apps import AppConfig


class ImportDataConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.import_data'
    label = 'import_data'
    verbose_name = 'Import de donnees'
