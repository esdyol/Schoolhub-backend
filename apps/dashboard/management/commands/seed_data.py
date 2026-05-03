"""
Commande Django pour generer des donnees de test realistes.
Usage: python manage.py seed_data
"""
import random
from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.authentication.models import School, CustomUser
from apps.classe.models import Class
from apps.student.models import Student, Enrollment
from apps.teachers.models import Teacher, SubjectAssignment
from apps.subjects.models import Subject, SubjectClassAssignment
from apps.grades.models import Exam, Grade, ReportCard
from apps.attendance.models import AttendanceRecord
from apps.payments.models import FeeStructure, Invoice, Payment
from apps.dashboard.models import NationalExamResult


class Command(BaseCommand):
    help = 'Genere un jeu de donnees de test complet pour SchoolHub'

    def handle(self, *args, **kwargs):
        self.stdout.write("=" * 60)
        self.stdout.write("  SEED DATA - Generation de donnees de test")
        self.stdout.write("=" * 60)

        # ── 1. Ecole ──
        self.stdout.write("\n1. Creation de l'ecole...")
        school, _ = School.objects.get_or_create(
            slug='lycee-reussite',
            defaults={
                'name': "Lycee d'Excellence La Reussite",
                'address': '123 Boulevard de la Liberte, Cotonou',
                'phone': '+229 21 30 00 00',
                'email': 'contact@lycee-reussite.edu',
                'is_active': True,
            }
        )
        self.stdout.write(f"   Ecole: {school.name} (id={school.id})")

        # ── 2. Admin ──
        self.stdout.write("\n2. Configuration du compte admin...")
        admin_user = CustomUser.objects.filter(is_superuser=True).first()
        if admin_user:
            admin_user.school = school
            admin_user.save(update_fields=['school'])
            self.stdout.write(f"   Admin '{admin_user.username}' lie a l'ecole")
        else:
            admin_user = CustomUser.objects.create_superuser(
                username='admin',
                email='admin@lycee-reussite.edu',
                password='password123',
                school=school,
            )
            self.stdout.write(f"   Admin 'admin' cree (mot de passe: password123)")

        # ── 3. Matieres ──
        self.stdout.write("\n3. Creation des matieres...")
        subjects_data = [
            ('MATH', 'Mathematiques', 4),
            ('FRA',  'Francais', 3),
            ('ANG',  'Anglais', 2),
            ('PC',   'Physique-Chimie', 4),
            ('SVT',  'SVT', 3),
            ('HG',   'Histoire-Geographie', 2),
            ('PHI',  'Philosophie', 2),
            ('EPS',  'Education Physique', 1),
        ]
        subjects = []
        for code, name, credits in subjects_data:
            subj, _ = Subject.objects.get_or_create(
                code=code,
                defaults={
                    'name': name,
                    'credit_hours': credits,
                    'is_mandatory': True,
                }
            )
            subjects.append(subj)
            self.stdout.write(f"   {subj.code} - {subj.name}")

        # ── 4. Enseignants ──
        self.stdout.write("\n4. Creation des enseignants...")
        teacher_data = [
            ('prof1', 'Amadou', 'Diallo', 'Mathematiques', 'Master en Mathematiques'),
            ('prof2', 'Fatima', 'Bello', 'Francais', 'Licence en Lettres'),
            ('prof3', 'Kofi', 'Mensah', 'Physique-Chimie', 'Doctorat en Physique'),
            ('prof4', 'Awa', 'Traore', 'SVT', 'Master en Biologie'),
            ('prof5', 'Yao', 'Koffi', 'Histoire-Geographie', 'Master en Histoire'),
        ]
        teachers = []
        for username, first, last, spec, qual in teacher_data:
            user, created = CustomUser.objects.get_or_create(
                username=username,
                defaults={
                    'first_name': first,
                    'last_name': last,
                    'email': f'{username}@lycee-reussite.edu',
                    'role': 'TEACHER',
                    'school': school,
                }
            )
            if created:
                user.set_password('password123')
                user.save()

            teacher, _ = Teacher.objects.get_or_create(
                user=user,
                defaults={
                    'school': school,
                    'teacher_id': f'TCH-{username[-1].zfill(3)}',
                    'hire_date': timezone.now().date() - timedelta(days=random.randint(365, 2000)),
                    'qualification': qual,
                    'specialization': spec,
                    'is_active': True,
                }
            )
            teachers.append(teacher)
            self.stdout.write(f"   {teacher.teacher_id} - {user.get_full_name()}")

        # ── 5. Classes (annee 2025-2026) ──
        self.stdout.write("\n5. Creation des classes...")
        academic_year = '2025-2026'
        classes_config = [
            # (level_code, section, academic_track, teacher_index)
            ('CI', 'A', '', 0),
            ('CP', 'A', '', 1),
            ('CE1', 'A', '', 0),
            ('CM2', 'A', '', 1),
            ('6EME', 'A', '', 0),
            ('6EME', 'B', '', 1),
            ('5EME', 'A', '', 2),
            ('3EME', 'A', '', 3),
            ('2NDE', 'A', 'AB', 4),
            ('1ERE', 'A', 'D', 2),
            ('TLE', 'A', 'D', 3),
        ]
        classrooms = []
        for level_code, section, track, teacher_idx in classes_config:
            cls, created = Class.objects.get_or_create(
                level_code=level_code,
                section=section,
                academic_track=track,
                academic_year=academic_year,
                defaults={
                    'school': school,
                    'grade_level': 0,  # auto-set by save()
                    'class_teacher': teachers[teacher_idx],
                    'max_capacity': random.randint(30, 45),
                    'room_number': f'S{random.randint(1, 20):02d}',
                }
            )
            if created:
                cls.save()  # triggers build_name() and grade_level assignment
            classrooms.append(cls)
            self.stdout.write(f"   {cls.name} (cap={cls.max_capacity}, salle={cls.room_number})")

        # ── 6. Affectation matieres aux classes ──
        self.stdout.write("\n6. Affectation des matieres aux classes...")
        for cls in classrooms:
            applicable_subjects = subjects[:6]  # Les 6 premieres pour toutes les classes
            if cls.grade_level >= 14:  # 1ere et TLE
                applicable_subjects = subjects  # Toutes y compris Philo
            for subj in applicable_subjects:
                SubjectClassAssignment.objects.get_or_create(
                    subject=subj,
                    class_obj=cls,
                    academic_year=academic_year,
                )

        # ── 7. Affectation profs aux matieres/classes ──
        self.stdout.write("\n7. Affectation des profs aux matieres...")
        prof_subject_map = {
            0: [subjects[0]],           # prof1 -> Maths
            1: [subjects[1], subjects[2]],  # prof2 -> Francais, Anglais
            2: [subjects[3]],           # prof3 -> PC
            3: [subjects[4]],           # prof4 -> SVT
            4: [subjects[5]],           # prof5 -> HG
        }
        for prof_idx, subj_list in prof_subject_map.items():
            for subj in subj_list:
                for cls in classrooms:
                    SubjectAssignment.objects.get_or_create(
                        teacher=teachers[prof_idx],
                        subject=subj,
                        class_assigned=cls,
                        academic_year=academic_year,
                    )

        # ── 8. Parent ──
        self.stdout.write("\n8. Creation du compte parent...")
        parent_user, created = CustomUser.objects.get_or_create(
            username='parent1',
            defaults={
                'first_name': 'Jean',
                'last_name': 'Dupont',
                'email': 'parent@lycee-reussite.edu',
                'role': 'PARENT',
                'school': school,
            }
        )
        if created:
            parent_user.set_password('password123')
            parent_user.save()

        # ── 9. Eleves ──
        self.stdout.write("\n9. Creation des eleves...")
        all_students = []
        first_names_m = ['Ibrahim', 'Moussa', 'Koffi', 'Abdou', 'Paul']
        first_names_f = ['Aisha', 'Fatoumata', 'Aminata', 'Grace', 'Marie']
        last_names = ['Kone', 'Bah', 'Ouedraogo', 'Gnimadi', 'Agossou', 'Dossou', 'Hounkpatin', 'Adjovi']

        student_counter = 0
        for cls in classrooms:
            num_students = random.randint(8, 15)
            for i in range(num_students):
                student_counter += 1
                is_male = random.choice([True, False])
                first = random.choice(first_names_m if is_male else first_names_f)
                last = random.choice(last_names)
                username = f'eleve{student_counter}'

                user, created = CustomUser.objects.get_or_create(
                    username=username,
                    defaults={
                        'first_name': first,
                        'last_name': last,
                        'email': f'{username}@lycee-reussite.edu',
                        'role': 'STUDENT',
                        'school': school,
                    }
                )
                if created:
                    user.set_password('password123')
                    user.save()

                matricule = f'MAT-{academic_year[:4]}-{student_counter:04d}'
                student, _ = Student.objects.get_or_create(
                    user=user,
                    defaults={
                        'school': school,
                        'matricule': matricule,
                        'date_of_birth': timezone.now().date() - timedelta(days=365 * random.randint(6, 18)),
                        'address': f'{random.randint(1,200)} Rue de Cotonou',
                        'phone_number': f'+229 9{random.randint(1000000, 9999999)}',
                        'admission_date': timezone.now().date() - timedelta(days=random.randint(30, 1000)),
                        'classe_actuelle': cls,
                        'parent_info': parent_user if student_counter <= 2 else None,
                        'contact_urgent': '+229 97 00 00 00',
                        'is_active': True,
                    }
                )
                all_students.append(student)

                # Enrollment
                Enrollment.objects.get_or_create(
                    student=student,
                    classe=cls,
                    annee_scolaire=academic_year,
                    defaults={'school': school, 'status': 'active'}
                )

        self.stdout.write(f"   {len(all_students)} eleves crees et inscrits")

        # ── 10. Examens et Notes ──
        self.stdout.write("\n10. Creation des examens et notes...")
        exam_count = 0
        grade_count = 0
        for cls in classrooms:
            class_students = [s for s in all_students if s.classe_actuelle == cls]
            class_subjects = SubjectClassAssignment.objects.filter(
                class_obj=cls, academic_year=academic_year
            ).select_related('subject')

            for sca in class_subjects[:4]:  # 4 matieres max par classe
                exam = Exam.objects.create(
                    name=f'Devoir 1 - {sca.subject.name}',
                    exam_type='MIDTERM',
                    subject=sca.subject,
                    class_obj=cls,
                    total_marks=20,
                    pass_marks=10,
                    exam_date=timezone.now().date() - timedelta(days=random.randint(5, 60)),
                )
                exam_count += 1

                for student in class_students:
                    marks = round(random.uniform(4.0, 19.5), 1)
                    Grade.objects.create(
                        student=student,
                        exam=exam,
                        marks=marks,
                        comments='Bon travail' if marks >= 12 else 'Peut mieux faire',
                    )
                    grade_count += 1

        self.stdout.write(f"   {exam_count} examens, {grade_count} notes")

        # ── 11. Bulletins ──
        self.stdout.write("\n11. Creation des bulletins...")
        for student in all_students:
            ReportCard.objects.get_or_create(
                student=student,
                academic_year=academic_year,
                term='FIRST',
                defaults={
                    'gpa': round(random.uniform(1.5, 3.8), 2),
                    'overall_grade': random.choice(['A', 'B', 'C', 'D']),
                }
            )
        self.stdout.write(f"   {len(all_students)} bulletins")

        # ── 12. Presences ──
        self.stdout.write("\n12. Creation des presences (desactivee pour eviter l'erreur d'integrite)...")
        # attendance_count = 0
        # for student in random.sample(all_students, min(40, len(all_students))):
        #     for day_offset in range(1, 6):
        #         date = timezone.now().date() - timedelta(days=day_offset)
        #         status_choice = random.choices(
        #             ['PRESENT', 'ABSENT', 'LATE', 'EXCUSED'],
        #             weights=[70, 15, 10, 5]
        #         )[0]
        #         AttendanceRecord.objects.get_or_create(
        #             student=student,
        #             class_obj=student.classe_actuelle,
        #             attendance_date=date,
        #             defaults={'status': status_choice},
        #         )
        #         attendance_count += 1
        # self.stdout.write(f"   {attendance_count} enregistrements")

        # ── 13. Factures et Paiements ──
        self.stdout.write("\n13. Creation des factures et paiements...")
        invoice_count = 0
        payment_count = 0
        for idx, student in enumerate(all_students):
            invoice_num = f'INV-{academic_year[:4]}-{idx + 1:04d}'
            amount = random.choice([75000, 100000, 125000, 150000])
            invoice, created = Invoice.objects.get_or_create(
                invoice_number=invoice_num,
                defaults={
                    'student': student,
                    'academic_year': academic_year,
                    'amount': amount,
                    'due_date': timezone.now().date() + timedelta(days=30),
                    'status': 'PENDING',
                }
            )
            if created:
                invoice_count += 1

            # Simuler des paiements
            if idx % 3 == 0:  # 1/3 paie tout
                Payment.objects.get_or_create(
                    invoice=invoice,
                    transaction_id=f'TXN-{invoice_num}',
                    defaults={
                        'school': school,
                        'amount_paid': amount,
                        'payment_method': random.choice(['CASH', 'BANK_TRANSFER', 'ONLINE']),
                    }
                )
                invoice.status = 'PAID'
                invoice.save()
                payment_count += 1
            elif idx % 3 == 1:  # 1/3 paie partiellement
                partial = round(amount * random.uniform(0.3, 0.7))
                Payment.objects.get_or_create(
                    invoice=invoice,
                    transaction_id=f'TXN-{invoice_num}',
                    defaults={
                        'school': school,
                        'amount_paid': partial,
                        'payment_method': 'CASH',
                    }
                )
                invoice.status = 'PARTIAL'
                invoice.save()
                payment_count += 1

        self.stdout.write(f"   {invoice_count} factures, {payment_count} paiements")

        # ── 14. Resultats Nationaux ──
        self.stdout.write("\n14. Creation des resultats nationaux...")
        exam_results_data = [
            ('CEP', 'General', 148, 130, 1),
            ('BEPC', 'General', 115, 95, 1),
            ('BAC', 'Serie C', 40, 32, 1),
            ('BAC', 'Serie D', 80, 65, 2),
            ('BAC', 'Serie A', 35, 28, 3),
        ]
        for exam_type, label, present, admitted, order in exam_results_data:
            NationalExamResult.objects.get_or_create(
                school=school,
                academic_year=academic_year,
                exam_type=exam_type,
                series_label=label,
                defaults={
                    'present_count': present,
                    'admitted_count': admitted,
                    'display_order': order,
                }
            )
        # Ajouter aussi pour l'annee precedente
        for exam_type, label, present, admitted, order in exam_results_data:
            NationalExamResult.objects.get_or_create(
                school=school,
                academic_year='2024-2025',
                exam_type=exam_type,
                series_label=label,
                defaults={
                    'present_count': present - random.randint(0, 10),
                    'admitted_count': admitted - random.randint(0, 8),
                    'display_order': order,
                }
            )

        # ── 15. Grille tarifaire ──
        self.stdout.write("\n15. Creation des grilles tarifaires...")
        for cls in classrooms:
            tuition = 75000 if cls.grade_level <= 8 else 100000 if cls.grade_level <= 12 else 150000
            FeeStructure.objects.get_or_create(
                class_obj=cls,
                academic_year=academic_year,
                defaults={
                    'tuition_fee': tuition,
                    'registration_fee': 15000,
                    'examination_fee': 5000,
                    'miscellaneous_fee': 5000,
                    'total_fee': tuition + 25000,
                }
            )

        # ── Resume ──
        self.stdout.write("\n" + "=" * 60)
        self.stdout.write("  BASE DE DONNEES GENEREE AVEC SUCCES !")
        self.stdout.write("=" * 60)
        self.stdout.write(f"\n  Ecole        : {school.name}")
        self.stdout.write(f"  Annee        : {academic_year}")
        self.stdout.write(f"  Classes      : {len(classrooms)}")
        self.stdout.write(f"  Enseignants  : {len(teachers)}")
        self.stdout.write(f"  Eleves       : {len(all_students)}")
        self.stdout.write(f"  Examens      : {exam_count}")
        self.stdout.write(f"  Notes        : {grade_count}")
        self.stdout.write(f"  Factures     : {invoice_count}")
        self.stdout.write(f"  Paiements    : {payment_count}")
        self.stdout.write(f"\n  Comptes de test (mot de passe: password123) :")
        self.stdout.write(f"  - Admin      : admin")
        self.stdout.write(f"  - Professeur : prof1, prof2, prof3, prof4, prof5")
        self.stdout.write(f"  - Eleve      : eleve1, eleve2, ...")
        self.stdout.write(f"  - Parent     : parent1")
        self.stdout.write("=" * 60)
