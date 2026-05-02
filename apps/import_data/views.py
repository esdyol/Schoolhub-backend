"""
Vues API pour l'import en masse de donnees.
"""

from rest_framework import status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from django.http import HttpResponse

from apps.authentication.permissions import IsAdmin
from apps.import_data.services import (
    read_uploaded_file,
    validate_students, import_students,
    validate_teachers, import_teachers,
    validate_classes, import_classes,
    generate_csv_template,
)


class ImportPreviewView(APIView):
    """
    POST /api/import/preview/
    Upload un fichier et retourne un rapport de validation SANS creer les donnees.
    Body: multipart/form-data avec 'file' et 'type' (students|teachers|classes)
    """
    permission_classes = [IsAuthenticated, IsAdmin]
    parser_classes = [MultiPartParser]

    def post(self, request):
        file_obj = request.FILES.get('file')
        import_type = request.data.get('type', '').lower()
        academic_year = request.data.get('academic_year', '2025-2026')

        if not file_obj:
            return Response({'error': 'Aucun fichier fourni.'}, status=400)
        if import_type not in ('students', 'teachers', 'classes'):
            return Response({'error': "Type invalide. Utilisez: students, teachers, classes"}, status=400)

        school = request.user.school
        if not school:
            return Response({'error': "L'utilisateur n'est associe a aucune ecole."}, status=400)

        try:
            rows = read_uploaded_file(file_obj)
        except ValueError as e:
            return Response({'error': str(e)}, status=400)
        except Exception as e:
            return Response({'error': f"Erreur de lecture du fichier: {str(e)}"}, status=400)

        if not rows:
            return Response({'error': 'Le fichier est vide.'}, status=400)

        try:
            if import_type == 'students':
                valid, errors = validate_students(rows, school, academic_year)
            elif import_type == 'teachers':
                valid, errors = validate_teachers(rows, school)
            else:
                valid, errors = validate_classes(rows, school, academic_year)
        except Exception as e:
            import traceback
            return Response({'error': f"Erreur critique lors de l'analyse : {str(e)} | {traceback.format_exc()}"}, status=400)

        preview_data = []
        for v in valid[:20]:
            item = dict(v)
            if 'classe' in item and item['classe']:
                item['classe'] = item['classe'].name
            preview_data.append(item)

        return Response({
            'type': import_type,
            'totalRows': len(rows),
            'validCount': len(valid),
            'errorCount': len(errors),
            'preview': preview_data,  # Donnees nettoyees pour le JSON
            'errors': errors[:50],  # Limiter les erreurs a 50
        })


class ImportConfirmView(APIView):
    """
    POST /api/import/confirm/
    Re-lit le fichier et cree les donnees en base.
    Body: multipart/form-data avec 'file' et 'type' (students|teachers|classes)
    """
    permission_classes = [IsAuthenticated, IsAdmin]
    parser_classes = [MultiPartParser]

    def post(self, request):
        file_obj = request.FILES.get('file')
        import_type = request.data.get('type', '').lower()
        academic_year = request.data.get('academic_year', '2025-2026')

        if not file_obj:
            return Response({'error': 'Aucun fichier fourni.'}, status=400)
        if import_type not in ('students', 'teachers', 'classes'):
            return Response({'error': "Type invalide."}, status=400)

        school = request.user.school
        if not school:
            return Response({'error': "L'utilisateur n'est associe a aucune ecole."}, status=400)

        try:
            rows = read_uploaded_file(file_obj)
        except (ValueError, Exception) as e:
            return Response({'error': str(e)}, status=400)

        try:
            if import_type == 'students':
                valid, errors = validate_students(rows, school, academic_year)
                created = import_students(valid, school, academic_year)
                default_password = 'eleve2026'
            elif import_type == 'teachers':
                valid, errors = validate_teachers(rows, school)
                created = import_teachers(valid, school)
                default_password = 'prof2026'
            else:
                valid, errors = validate_classes(rows, school, academic_year)
                created = import_classes(valid, school, academic_year)
                default_password = None
        except Exception as e:
            return Response({'error': f"Erreur lors de l'import: {str(e)}"}, status=500)

        result = {
            'type': import_type,
            'createdCount': len(created),
            'errorCount': len(errors),
            'created': created,
            'errors': errors[:50],
        }
        if default_password:
            result['defaultPassword'] = default_password

        return Response(result, status=status.HTTP_201_CREATED)


from rest_framework.permissions import AllowAny

class ImportTemplateView(APIView):
    """
    GET /api/import/template/<type>/
    Telecharge un modele CSV pour le type donne.
    """
    permission_classes = [AllowAny]

    def get(self, request, import_type):
        filename, content = generate_csv_template(import_type)
        if not content:
            return Response({'error': 'Type de template invalide.'}, status=400)

        response = HttpResponse(content, content_type='text/csv; charset=utf-8')
        response['Content-Disposition'] = f'attachment; filename="{filename}"'
        return response
