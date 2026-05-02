"""
Management command to initialize the database with sample data.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from apps.classe.models import Class
from apps.subjects.models import Subject
from datetime import date

User = get_user_model()


class Command(BaseCommand):
    help = 'Initialize database with sample data'
    
    def handle(self, *args, **options):
        # Create sample users
        if not User.objects.filter(username='admin').exists():
            User.objects.create_superuser(
                username='admin',
                email='admin@schoolhub.com',
                password='admin123',
                role='ADMIN'
            )
            self.stdout.write(self.style.SUCCESS('Admin user created'))
        
        if not User.objects.filter(username='teacher1').exists():
            User.objects.create_user(
                username='teacher1',
                email='teacher1@schoolhub.com',
                password='teacher123',
                role='TEACHER'
            )
            self.stdout.write(self.style.SUCCESS('Teacher user created'))
        
        if not User.objects.filter(username='student1').exists():
            User.objects.create_user(
                username='student1',
                email='student1@schoolhub.com',
                password='student123',
                role='STUDENT'
            )
            self.stdout.write(self.style.SUCCESS('Student user created'))
        
        # Create sample classes
        if not Class.objects.exists():
            sample_classes = [
                ('PRIMAIRE', 'M1', '', ''),
                ('PRIMAIRE', 'M2', '', ''),
                ('PRIMAIRE', 'CI', '', ''),
                ('PRIMAIRE', 'CP', '', ''),
                ('PRIMAIRE', 'CE1', '', ''),
                ('PRIMAIRE', 'CE2', '', ''),
                ('PRIMAIRE', 'CM1', '', ''),
                ('PRIMAIRE', 'CM2', '', ''),
                ('COLLEGE', '6EME', '', ''),
                ('COLLEGE', '5EME', '', ''),
                ('COLLEGE', '4EME', '', ''),
                ('COLLEGE', '3EME', '', ''),
                ('SECONDAIRE', '2NDE', 'AB', ''),
                ('SECONDAIRE', '2NDE', 'CD', ''),
                ('SECONDAIRE', '1ERE', 'AB', ''),
                ('SECONDAIRE', '1ERE', 'CD', ''),
                ('SECONDAIRE', 'TLE', 'A', ''),
                ('SECONDAIRE', 'TLE', 'B', ''),
                ('SECONDAIRE', 'TLE', 'C', ''),
                ('SECONDAIRE', 'TLE', 'D', ''),
            ]

            for school_cycle, level_code, academic_track, section in sample_classes:
                Class.objects.create(
                    name='',
                    grade_level=0,
                    section=section,
                    school_cycle=school_cycle,
                    level_code=level_code,
                    academic_track=academic_track,
                    academic_year='2024-2025'
                )
            self.stdout.write(self.style.SUCCESS('Sample classes created'))
        
        # Create sample subjects
        if not Subject.objects.exists():
            subjects = [
                ('MATH', 'Mathematics', 4, [9, 10, 11, 12]),
                ('ENG', 'English', 4, [9, 10, 11, 12]),
                ('SCI', 'Science', 4, [9, 10, 11, 12]),
                ('HIST', 'History', 3, [9, 10, 11, 12]),
                ('GEO', 'Geography', 3, [9, 10, 11, 12]),
            ]
            
            for code, name, credits, grades in subjects:
                Subject.objects.create(
                    code=code,
                    name=name,
                    credit_hours=credits,
                    grade_levels=grades
                )
            
            self.stdout.write(self.style.SUCCESS('Sample subjects created'))
        
        self.stdout.write(self.style.SUCCESS('Database initialized successfully!'))
