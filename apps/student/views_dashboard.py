"""
Student Dashboard views.
"""

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework import status

from apps.student.models import Student
from apps.grades.models import Grade
from apps.classe.models import Timetable

class StudentDashboardView(APIView):
    """Student dashboard endpoints."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        if request.user.role != 'STUDENT':
            return Response(
                {'error': 'Accès réservé aux étudiants.'},
                status=status.HTTP_403_FORBIDDEN
            )
        try:
            student = Student.objects.select_related(
                'user', 'classe_actuelle'
            ).get(user=request.user)
        except Student.DoesNotExist:
            return Response(
                {'error': 'Profil étudiant introuvable.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Get top recent grades for the student
        recent_grades = Grade.objects.filter(student=student).select_related('exam__subject')[:10]
        grades_data = [
            {
                'id': g.id,
                'course_name': g.exam.subject.name,
                'score': g.marks,
                'appreciation': g.grade_letter,
                'date': g.created_at.strftime('%Y-%m-%d'),
                'comment': g.comments
            } for g in recent_grades
        ]

        # Get timetable for the student's class
        timetable_data = None
        if student.classe_actuelle:
            try:
                tt = Timetable.objects.get(class_obj=student.classe_actuelle)
                timetable_data = tt.schedule
            except Timetable.DoesNotExist:
                pass

        data = {
            'id': student.id,
            'username': student.user.username,
            'first_name': student.user.first_name,
            'last_name': student.user.last_name,
            'email': student.user.email,
            'matricule': student.matricule,
            'date_of_birth': student.date_of_birth,
            'classroom_name': student.classe_actuelle.name if student.classe_actuelle else None,
            'classroom_level': student.classe_actuelle.grade_level if student.classe_actuelle else None,
            'grades': grades_data,
            'timetable': timetable_data
        }

        return Response(data)

class ParentChildrenView(APIView):
    """Parent-facing endpoint to retrieve children and their grades."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        # Only parents can access their children
        if request.user.role != 'PARENT':
            return Response({'error': 'Accès réservé aux parents.'}, status=403)

        children = Student.objects.select_related('user', 'classe_actuelle').filter(parent_info=request.user)
        data = []

        for student in children:
            grades = Grade.objects.filter(student=student).select_related('exam__subject').order_by('-created_at')[:10]
            grades_data = [
                {
                    'id': g.id,
                    'exam': {
                        'id': g.exam.id,
                        'name': g.exam.name,
                        'subject': {
                            'id': g.exam.subject.id,
                            'name': g.exam.subject.name
                        }
                    },
                    'marks': g.marks,
                    'grade_letter': g.grade_letter,
                    'comments': g.comments,
                    'created_at': g.created_at,
                }
                for g in grades
            ]

            avg = None
            if grades:
                avg = round(sum(float(g.marks) for g in grades) / len(grades), 2)

            data.append({
                'id': student.id,
                'user': {
                    'first_name': student.user.first_name,
                    'last_name': student.user.last_name,
                    'username': student.user.username,
                    'email': student.user.email,
                },
                'matricule': student.matricule,
                'classe_actuelle_name': student.classe_actuelle.name if student.classe_actuelle else None,
                'classe_actuelle': {
                    'id': student.classe_actuelle.id,
                    'name': student.classe_actuelle.name,
                    'grade_level': student.classe_actuelle.grade_level
                } if student.classe_actuelle else None,
                'gpa': avg or 0,
                'grades': grades_data,
            })

        return Response(data)


class DashboardStatsView(APIView):
    """Admin dashboard stats."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        from apps.student.models import Student
        from apps.teachers.models import Teacher
        from apps.subjects.models import Subject
        from apps.grades.models import Grade
        from django.db.models import Avg

        students_count = Student.objects.filter(is_active=True).count()
        teachers_count = Teacher.objects.filter(is_active=True).count()
        courses_count = Subject.objects.filter(is_mandatory=True).count()
        
        avg_grade = Grade.objects.aggregate(Avg('marks'))['marks__avg']
        
        return Response({
            'studentsCount': students_count,
            'teachersCount': teachers_count,
            'coursesCount': courses_count,
            'averageGrade': round(avg_grade, 2) if avg_grade else 'N/A'
        })
