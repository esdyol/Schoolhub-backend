from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.attendance.models import AttendanceRecord
from apps.authentication.models import School
from apps.classe.models import Class
from apps.dashboard.models import NationalExamResult
from apps.grades.models import Exam, Grade, ReportCard
from apps.payments.models import FeeStructure, Invoice, Payment
from apps.student.models import Enrollment, Student
from apps.subjects.models import Subject, SubjectClassAssignment
from apps.teachers.models import SubjectAssignment, Teacher


User = get_user_model()


ACADEMIC_YEARS = ["2024-2025", "2025-2026"]

CLASS_BLUEPRINTS = [
    ("M1", "", "A"),
    ("M2", "", "A"),
    ("CI", "", "A"),
    ("CP", "", "A"),
    ("CE1", "", "A"),
    ("CE2", "", "A"),
    ("CM1", "", "A"),
    ("CM2", "", "A"),
    ("6EME", "", "A"),
    ("5EME", "", "A"),
    ("4EME", "", "A"),
    ("3EME", "", "A"),
    ("2NDE", "AB", ""),
    ("2NDE", "CD", ""),
    ("1ERE", "A", ""),
    ("1ERE", "B", ""),
    ("1ERE", "C", ""),
    ("1ERE", "D", ""),
    ("TLE", "A", ""),
    ("TLE", "B", ""),
    ("TLE", "C", ""),
    ("TLE", "D", ""),
]

SUBJECT_BLUEPRINTS = [
    ("MATH101", "Mathematiques", [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], True, 4),
    ("FREN101", "Francais", [3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15], True, 4),
    ("SCI101", "Sciences", [4, 5, 6, 7, 8, 9, 10, 11, 12], True, 3),
    ("HIST101", "Histoire-Geographie", [9, 10, 11, 12, 13, 14, 15], True, 3),
    ("ANGL101", "Anglais", [9, 10, 11, 12, 13, 14, 15], True, 3),
    ("PHYS101", "Physique-Chimie", [13, 14, 15], True, 4),
    ("COMP101", "Comptabilite", [13, 14, 15], False, 3),
]

TEACHER_BLUEPRINTS = [
    ("teacher.primaire", "Adele", "Kouassi", "T-PR-001", "Pedagogie generale", "Primaire"),
    ("teacher.college", "Blaise", "Adje", "T-CO-001", "Lettres modernes", "College"),
    ("teacher.sciences", "Clarisse", "Mensah", "T-SC-001", "Sciences physiques", "Secondaire"),
    ("teacher.maths", "Didier", "Sossa", "T-MA-001", "Mathematiques", "Secondaire"),
    ("teacher.langues", "Esther", "Dossou", "T-LA-001", "Francais-Anglais", "College"),
    ("teacher.coordo", "Frederic", "Hountondji", "T-PP-001", "Coordination pedagogique", "Tous cycles"),
]

STUDENT_NAME_POOL = [
    ("Arielle", "Kiki"),
    ("Basile", "Tossou"),
    ("Carine", "Houngue"),
    ("Daniel", "Atta"),
    ("Emilie", "Adjah"),
    ("Fabrice", "Azon"),
    ("Grace", "Hounsa"),
    ("Herve", "Kouakou"),
    ("Ines", "Dovonou"),
    ("Joachim", "Tchiakpe"),
]

EXAM_SERIES = {
    "CEP": [("Global", 0)],
    "BEPC": [("Global", 0)],
    "BAC": [("A", 0), ("B", 1), ("C", 2), ("D", 3)],
}


class Command(BaseCommand):
    help = "Injecte quelques donnees de demonstration coherentes dans le backend."

    def handle(self, *args, **options):
        school = self.get_or_create_school()
        admin_user = self.get_or_create_admin(school)
        teachers = self.get_or_create_teachers(school)
        classes = self.get_or_create_classes(school, teachers)
        subjects = self.get_or_create_subjects()
        self.get_or_create_subject_class_assignments(subjects, classes)
        students = self.get_or_create_students(school, classes)
        self.get_or_create_subject_assignments(teachers, subjects, classes)
        exams = self.get_or_create_exams(subjects, classes)
        self.get_or_create_grades(students, exams)
        self.get_or_create_report_cards(students)
        self.get_or_create_attendance(admin_user, students)
        self.get_or_create_fee_structures(classes)
        self.get_or_create_finance_data(school, students)
        self.get_or_create_national_exam_results(school)
        self.stdout.write(self.style.SUCCESS(self.build_summary(school)))

    def get_or_create_school(self):
        school, created = School.objects.get_or_create(
            slug="ecole-test",
            defaults={
                "name": "Ecole Test",
                "address": "Cotonou",
                "phone": "+22900000000",
                "email": "contact@ecoletest.bj",
            },
        )
        if not created and school.name != "Ecole Test":
            school.name = "Ecole Test"
            school.save(update_fields=["name"])
        return school

    def get_or_create_admin(self, school):
        admin, created = User.objects.get_or_create(
            username="admin.ecole",
            defaults={
                "first_name": "Admin",
                "last_name": "Ecole",
                "email": "admin@ecoletest.bj",
                "role": "ADMIN",
                "school": school,
                "is_staff": True,
            },
        )
        if created:
            admin.set_password("admin123")
            admin.save()
        else:
            fields = []
            if admin.school_id != school.id:
                admin.school = school
                fields.append("school")
            if admin.role != "ADMIN":
                admin.role = "ADMIN"
                fields.append("role")
            if not admin.is_staff:
                admin.is_staff = True
                fields.append("is_staff")
            if fields:
                admin.save(update_fields=fields)
        return admin

    def get_or_create_teachers(self, school):
        teachers = []
        for index, (username, first_name, last_name, teacher_id, qualification, specialization) in enumerate(TEACHER_BLUEPRINTS, start=1):
            user, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": f"{username}@ecoletest.bj",
                    "role": "TEACHER",
                    "school": school,
                },
            )
            if created:
                user.set_password("teacher123")
                user.save()
            else:
                fields = []
                if user.school_id != school.id:
                    user.school = school
                    fields.append("school")
                if user.role != "TEACHER":
                    user.role = "TEACHER"
                    fields.append("role")
                if fields:
                    user.save(update_fields=fields)

            teacher, teacher_created = Teacher.objects.get_or_create(
                user=user,
                defaults={
                    "teacher_id": teacher_id,
                    "hire_date": date(2024, min(index, 12), min(index + 2, 28)),
                    "qualification": qualification,
                    "specialization": specialization,
                    "is_class_teacher": True,
                    "is_active": True,
                    "school": school,
                },
            )
            if not teacher_created:
                fields = []
                if teacher.school_id != school.id:
                    teacher.school = school
                    fields.append("school")
                if teacher.teacher_id != teacher_id:
                    teacher.teacher_id = teacher_id
                    fields.append("teacher_id")
                if not teacher.is_active:
                    teacher.is_active = True
                    fields.append("is_active")
                if not teacher.is_class_teacher:
                    teacher.is_class_teacher = True
                    fields.append("is_class_teacher")
                if fields:
                    teacher.save(update_fields=fields)
            teachers.append(teacher)
        return teachers

    def get_or_create_classes(self, school, teachers):
        teacher_by_level = {
            "M1": teachers[0],
            "M2": teachers[0],
            "CI": teachers[0],
            "CP": teachers[0],
            "CE1": teachers[0],
            "CE2": teachers[0],
            "CM1": teachers[0],
            "CM2": teachers[0],
            "6EME": teachers[1],
            "5EME": teachers[1],
            "4EME": teachers[4],
            "3EME": teachers[4],
            "2NDE": teachers[2],
            "1ERE": teachers[3],
            "TLE": teachers[5],
        }
        classes = []
        room_counter = 1
        for academic_year in ACADEMIC_YEARS:
            for level_code, academic_track, section in CLASS_BLUEPRINTS:
                class_obj, created = Class.objects.get_or_create(
                    level_code=level_code,
                    academic_track=academic_track,
                    section=section,
                    academic_year=academic_year,
                    defaults={
                        "name": "",
                        "grade_level": 0,
                        "class_teacher": teacher_by_level[level_code],
                        "max_capacity": 45,
                        "room_number": f"S{room_counter:02d}",
                        "school": school,
                    },
                )
                if not created:
                    fields = []
                    if class_obj.school_id != school.id:
                        class_obj.school = school
                        fields.append("school")
                    if class_obj.class_teacher_id != teacher_by_level[level_code].id:
                        class_obj.class_teacher = teacher_by_level[level_code]
                        fields.append("class_teacher")
                    if not class_obj.room_number:
                        class_obj.room_number = f"S{room_counter:02d}"
                        fields.append("room_number")
                    if fields:
                        class_obj.save(update_fields=fields)
                classes.append(class_obj)
                room_counter += 1
        return classes

    def get_or_create_subjects(self):
        subjects = []
        for code, name, grade_levels, mandatory, credit_hours in SUBJECT_BLUEPRINTS:
            subject, created = Subject.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "description": f"Cours de {name}",
                    "credit_hours": credit_hours,
                    "grade_levels": grade_levels,
                    "is_mandatory": mandatory,
                },
            )
            if not created:
                fields = []
                if subject.name != name:
                    subject.name = name
                    fields.append("name")
                if subject.grade_levels != grade_levels:
                    subject.grade_levels = grade_levels
                    fields.append("grade_levels")
                if subject.is_mandatory != mandatory:
                    subject.is_mandatory = mandatory
                    fields.append("is_mandatory")
                if subject.credit_hours != credit_hours:
                    subject.credit_hours = credit_hours
                    fields.append("credit_hours")
                if fields:
                    subject.save(update_fields=fields)
            subjects.append(subject)
        return subjects

    def get_or_create_subject_class_assignments(self, subjects, classes):
        for subject in subjects:
            allowed_levels = set(subject.grade_levels or [])
            for class_obj in classes:
                if class_obj.grade_level not in allowed_levels:
                    continue
                SubjectClassAssignment.objects.get_or_create(
                    subject=subject,
                    class_obj=class_obj,
                    academic_year=class_obj.academic_year,
                    defaults={"is_active": True},
                )

    def get_or_create_students(self, school, classes):
        students = []
        current_year_classes = [class_obj for class_obj in classes if class_obj.academic_year == "2025-2026"]
        student_index = 1
        for class_obj in current_year_classes:
            count_per_class = 3 if class_obj.level_code in {"CM2", "3EME", "TLE"} else 2
            for offset in range(count_per_class):
                first_name, last_name = STUDENT_NAME_POOL[(student_index + offset) % len(STUDENT_NAME_POOL)]
                username = f"student.{class_obj.level_code.lower()}.{class_obj.academic_track.lower() or class_obj.section.lower() or 'a'}.{offset + 1}"
                user, created = User.objects.get_or_create(
                    username=username,
                    defaults={
                        "first_name": first_name,
                        "last_name": f"{last_name}{student_index}",
                        "email": f"{username}@ecoletest.bj",
                        "role": "STUDENT",
                        "school": school,
                    },
                )
                if created:
                    user.set_password("student123")
                    user.save()
                else:
                    fields = []
                    if user.school_id != school.id:
                        user.school = school
                        fields.append("school")
                    if user.role != "STUDENT":
                        user.role = "STUDENT"
                        fields.append("role")
                    if fields:
                        user.save(update_fields=fields)

                matricule = f"ST{student_index:04d}"
                birth_year = max(2006, 2025 - class_obj.grade_level)
                student, created_student = Student.objects.get_or_create(
                    user=user,
                    defaults={
                        "matricule": matricule,
                        "date_of_birth": date(birth_year, ((offset % 9) + 1), min((offset + 1) * 4, 28)),
                        "address": "Cotonou",
                        "phone_number": f"+2299700{student_index:04d}",
                        "admission_date": date(2025, 9, 15),
                        "classe_actuelle": class_obj,
                        "contact_urgent": "+22990000000",
                        "is_active": True,
                        "school": school,
                    },
                )
                if not created_student:
                    fields = []
                    if student.school_id != school.id:
                        student.school = school
                        fields.append("school")
                    if student.classe_actuelle_id != class_obj.id:
                        student.classe_actuelle = class_obj
                        fields.append("classe_actuelle")
                    if not student.is_active:
                        student.is_active = True
                        fields.append("is_active")
                    if fields:
                        student.save(update_fields=fields)

                previous_class = self.find_previous_year_class(classes, class_obj)
                if previous_class is not None:
                    Enrollment.objects.get_or_create(
                        student=student,
                        classe=previous_class,
                        annee_scolaire=previous_class.academic_year,
                        defaults={"status": "completed"},
                    )
                Enrollment.objects.get_or_create(
                    student=student,
                    classe=class_obj,
                    annee_scolaire=class_obj.academic_year,
                    defaults={"status": "active"},
                )
                students.append(student)
                student_index += 1
        return students

    def find_previous_year_class(self, classes, current_class):
        for class_obj in classes:
            if (
                class_obj.academic_year == "2024-2025"
                and class_obj.level_code == current_class.level_code
                and class_obj.academic_track == current_class.academic_track
                and class_obj.section == current_class.section
            ):
                return class_obj
        return None

    def get_or_create_subject_assignments(self, teachers, subjects, classes):
        subject_map = {subject.code: subject for subject in subjects}
        for class_obj in classes:
            if class_obj.school_cycle == "PRIMAIRE":
                assignments = [
                    ("MATH101", teachers[0]),
                    ("FREN101", teachers[0]),
                    ("SCI101", teachers[0]),
                ]
            elif class_obj.school_cycle == "COLLEGE":
                assignments = [
                    ("MATH101", teachers[3]),
                    ("FREN101", teachers[4]),
                    ("SCI101", teachers[1]),
                    ("HIST101", teachers[1]),
                    ("ANGL101", teachers[4]),
                ]
            else:
                assignments = [
                    ("MATH101", teachers[3]),
                    ("FREN101", teachers[4]),
                    ("ANGL101", teachers[4]),
                    ("PHYS101", teachers[2]),
                    ("COMP101", teachers[5]),
                ]
            for subject_code, teacher in assignments:
                subject = subject_map.get(subject_code)
                if subject is None:
                    continue
                SubjectAssignment.objects.get_or_create(
                    teacher=teacher,
                    subject=subject,
                    class_assigned=class_obj,
                    academic_year=class_obj.academic_year,
                )

    def get_or_create_exams(self, subjects, classes):
        exams = []
        subject_map = {subject.code: subject for subject in subjects}
        current_year_classes = [class_obj for class_obj in classes if class_obj.academic_year == "2025-2026"]
        for class_obj in current_year_classes:
            subject_codes = ["MATH101", "FREN101"]
            if class_obj.school_cycle != "PRIMAIRE":
                subject_codes.append("ANGL101")
            if class_obj.school_cycle == "SECONDAIRE":
                subject_codes.append("PHYS101")
            for index, subject_code in enumerate(subject_codes, start=1):
                subject = subject_map.get(subject_code)
                if subject is None:
                    continue
                exam, _ = Exam.objects.get_or_create(
                    name=f"{subject.name} - {class_obj.name}",
                    subject=subject,
                    class_obj=class_obj,
                    defaults={
                        "exam_type": "MIDTERM" if index % 2 else "FINAL",
                        "total_marks": 100,
                        "pass_marks": 50,
                        "exam_date": date(2026, min(index + 1, 12), min((class_obj.grade_level % 9 + index) * 2, 28)),
                    },
                )
                exams.append(exam)
        return exams

    def get_or_create_grades(self, students, exams):
        students_by_class = {}
        for student in students:
            if student.classe_actuelle_id:
                students_by_class.setdefault(student.classe_actuelle_id, []).append(student)
        for exam in exams:
            for index, student in enumerate(students_by_class.get(exam.class_obj_id, []), start=1):
                marks = 42 + ((exam.class_obj.grade_level * 7 + exam.id + index * 9) % 53)
                Grade.objects.update_or_create(
                    student=student,
                    exam=exam,
                    defaults={
                        "marks": marks,
                        "comments": "Bonne progression" if marks >= exam.pass_marks else "Renforcer les acquis",
                    },
                )

    def get_or_create_report_cards(self, students):
        for student in students:
            grades = Grade.objects.filter(student=student, exam__class_obj=student.classe_actuelle)
            if not grades.exists():
                continue
            average = sum(item.marks for item in grades) / grades.count()
            gpa = min(4.0, round((average / 100) * 4, 2))
            if average >= 85:
                overall_grade = "A"
            elif average >= 70:
                overall_grade = "B"
            elif average >= 55:
                overall_grade = "C"
            elif average >= 40:
                overall_grade = "D"
            else:
                overall_grade = "F"
            ReportCard.objects.update_or_create(
                student=student,
                academic_year=student.classe_actuelle.academic_year,
                term="FIRST",
                defaults={
                    "gpa": gpa,
                    "overall_grade": overall_grade,
                },
            )

    def get_or_create_attendance(self, admin_user, students):
        target_dates = [date(2026, 3, 22) - timedelta(days=gap) for gap in range(5)]
        statuses = ["PRESENT", "ABSENT", "LATE", "EXCUSED"]
        for student in students:
            if student.classe_actuelle is None:
                continue
            for offset, attendance_date in enumerate(target_dates):
                status = statuses[(student.id + offset) % len(statuses)]
                AttendanceRecord.objects.update_or_create(
                    student=student,
                    class_obj=student.classe_actuelle,
                    attendance_date=attendance_date,
                    defaults={
                        "status": status,
                        "notes": "" if status == "PRESENT" else (
                            "Absence enregistree" if status == "ABSENT" else
                            "Arrive en retard" if status == "LATE" else
                            "Justificatif parent fourni"
                        ),
                        "recorded_by": admin_user,
                    },
                )

    def get_or_create_fee_structures(self, classes):
        for class_obj in classes:
            tuition = Decimal("45000.00") + Decimal(class_obj.grade_level * 2500)
            registration = Decimal("10000.00")
            examination = Decimal("5000.00") if class_obj.level_code in {"CM2", "3EME", "TLE"} else Decimal("2500.00")
            miscellaneous = Decimal("3500.00")
            total = tuition + registration + examination + miscellaneous
            FeeStructure.objects.update_or_create(
                class_obj=class_obj,
                academic_year=class_obj.academic_year,
                defaults={
                    "tuition_fee": tuition,
                    "registration_fee": registration,
                    "examination_fee": examination,
                    "miscellaneous_fee": miscellaneous,
                    "total_fee": total,
                },
            )

    def get_or_create_finance_data(self, school, students):
        for index, student in enumerate(students[:18], start=1):
            academic_year = student.classe_actuelle.academic_year if student.classe_actuelle else "2025-2026"
            amount = Decimal("85000.00") + Decimal(index * 3000)
            status = "PAID" if index % 3 == 0 else "PARTIAL" if index % 3 == 1 else "PENDING"
            invoice, created = Invoice.objects.get_or_create(
                invoice_number=f"INV-{academic_year.replace('-', '')}-{index:03d}",
                defaults={
                    "student": student,
                    "academic_year": academic_year,
                    "amount": amount,
                    "due_date": date(2026, 4, min(index + 5, 28)),
                    "status": status,
                },
            )
            if not created:
                fields = []
                if invoice.student_id != student.id:
                    invoice.student = student
                    fields.append("student")
                if invoice.status != status:
                    invoice.status = status
                    fields.append("status")
                if invoice.amount != amount:
                    invoice.amount = amount
                    fields.append("amount")
                if fields:
                    invoice.save(update_fields=fields)

            if status == "PAID":
                Payment.objects.get_or_create(
                    invoice=invoice,
                    transaction_id=f"TRX-{invoice.invoice_number}",
                    defaults={
                        "amount_paid": invoice.amount,
                        "payment_method": "CASH",
                        "notes": "Paiement complet",
                        "school": school,
                    },
                )
            elif status == "PARTIAL":
                Payment.objects.get_or_create(
                    invoice=invoice,
                    transaction_id=f"TRX-{invoice.invoice_number}-P1",
                    defaults={
                        "amount_paid": invoice.amount / 2,
                        "payment_method": "BANK_TRANSFER",
                        "notes": "Paiement partiel",
                        "school": school,
                    },
                )

    def get_or_create_national_exam_results(self, school):
        exam_counts = {
            "2024-2025": {
                "CEP": {"Global": (36, 29)},
                "BEPC": {"Global": (31, 21)},
                "BAC": {"A": (12, 9), "B": (10, 7), "C": (11, 8), "D": (9, 6)},
            },
            "2025-2026": {
                "CEP": {"Global": (40, 34)},
                "BEPC": {"Global": (33, 24)},
                "BAC": {"A": (14, 11), "B": (12, 9), "C": (13, 10), "D": (11, 8)},
            },
        }
        for academic_year, year_data in exam_counts.items():
            for exam_type, series_map in year_data.items():
                for series_label, order in EXAM_SERIES[exam_type]:
                    present_count, admitted_count = series_map[series_label]
                    NationalExamResult.objects.update_or_create(
                        school=school,
                        academic_year=academic_year,
                        exam_type=exam_type,
                        series_label=series_label,
                        defaults={
                            "present_count": present_count,
                            "admitted_count": admitted_count,
                            "display_order": order,
                        },
                    )

    def build_summary(self, school):
        return (
            "Seed termine | "
            f"eleves: {Student.objects.filter(school=school).count()} | "
            f"enseignants: {Teacher.objects.filter(school=school).count()} | "
            f"classes: {Class.objects.filter(school=school).count()} | "
            f"affectations cours-classes: {SubjectClassAssignment.objects.filter(class_obj__school=school).count()} | "
            f"affectations enseignants: {SubjectAssignment.objects.filter(teacher__school=school).count()} | "
            f"examens: {Exam.objects.filter(class_obj__school=school).count()} | "
            f"notes: {Grade.objects.filter(student__school=school).count()} | "
            f"bulletins: {ReportCard.objects.filter(student__school=school).count()} | "
            f"presences: {AttendanceRecord.objects.filter(student__school=school).count()} | "
            f"factures: {Invoice.objects.filter(student__school=school).count()} | "
            f"paiements: {Payment.objects.filter(school=school).count()} | "
            f"resultats nationaux: {NationalExamResult.objects.filter(school=school).count()}"
        )
