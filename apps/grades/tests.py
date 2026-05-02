from datetime import date

from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.authentication.models import School
from apps.classe.models import Class
from apps.grades.models import Exam, Grade
from apps.student.models import Student
from apps.subjects.models import Subject


class GradeSummaryTests(APITestCase):
    def setUp(self):
        self.school = School.objects.create(name='College Horizon', slug='college-horizon')
        self.admin = get_user_model().objects.create_user(
            username='admin',
            email='admin@example.com',
            password='adminpass',
            role='ADMIN',
            school=self.school,
            is_staff=True,
        )
        self.client.force_authenticate(self.admin)

        self.class_obj = Class.objects.create(
            school=self.school,
            level_code='3EME',
            academic_year='2025-2026',
            section='A',
            room_number='B12',
        )
        self.other_class = Class.objects.create(
            school=self.school,
            level_code='5EME',
            academic_year='2025-2026',
            section='B',
            room_number='B14',
        )

        self.math = Subject.objects.create(code='MATH', name='Mathematiques', credit_hours=4)
        self.french = Subject.objects.create(code='FR', name='Francais', credit_hours=4)

        student_user = get_user_model().objects.create_user(
            username='student1',
            email='student1@example.com',
            password='studentpass',
            role='STUDENT',
            school=self.school,
            first_name='Ami',
            last_name='Kouassi',
        )
        self.student = Student.objects.create(
            school=self.school,
            user=student_user,
            matricule='MAT001',
            date_of_birth=date(2010, 5, 4),
            address='Porto-Novo',
            phone_number='01020304',
            admission_date=date(2025, 9, 10),
            classe_actuelle=self.class_obj,
        )

        self.first_term_exam = Exam.objects.create(
            name='Devoir 1',
            exam_type='QUIZ',
            subject=self.math,
            class_obj=self.class_obj,
            exam_date=date(2025, 10, 14),
        )
        self.second_term_exam = Exam.objects.create(
            name='Devoir 3',
            exam_type='MIDTERM',
            subject=self.math,
            class_obj=self.class_obj,
            exam_date=date(2026, 2, 11),
        )
        self.blank_exam = Exam.objects.create(
            name='Examen blanc BEPC',
            exam_type='FINAL',
            subject=self.math,
            class_obj=self.class_obj,
            exam_date=date(2026, 4, 20),
        )
        self.filtered_out_exam = Exam.objects.create(
            name='Devoir Francais',
            exam_type='QUIZ',
            subject=self.french,
            class_obj=self.other_class,
            exam_date=date(2026, 3, 6),
        )

        Grade.objects.create(student=self.student, exam=self.first_term_exam, marks=78)

    def test_summary_includes_framework_status_and_filters_recent_exams(self):
        response = self.client.get(
            '/api/grades/grades/summary/',
            {
                'academic_year': '2025-2026',
                'class_id': self.class_obj.id,
                'subject_id': self.math.id,
            },
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        framework = response.data['frameworkStatus']
        terms = {item['id']: item for item in framework['terms']}

        self.assertEqual(terms['FIRST']['actual'], 1)
        self.assertEqual(terms['FIRST']['missing'], 1)
        self.assertEqual(terms['SECOND']['actual'], 1)
        self.assertEqual(terms['SECOND']['missing'], 1)
        self.assertEqual(terms['THIRD']['actual'], 0)
        self.assertEqual(terms['THIRD']['missing'], 2)
        self.assertTrue(framework['blankExams']['required'])
        self.assertEqual(framework['blankExams']['count'], 1)
        self.assertEqual(framework['blankExams']['missing'], 0)

        recent_exam_ids = {item['id'] for item in response.data['recentExams']}
        self.assertIn(self.first_term_exam.id, recent_exam_ids)
        self.assertIn(self.second_term_exam.id, recent_exam_ids)
        self.assertIn(self.blank_exam.id, recent_exam_ids)
        self.assertNotIn(self.filtered_out_exam.id, recent_exam_ids)
