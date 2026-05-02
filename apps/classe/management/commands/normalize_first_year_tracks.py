from collections import defaultdict

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.attendance.models import AttendanceRecord
from apps.classe.models import Class
from apps.grades.models import Exam, Grade
from apps.payments.models import FeeStructure
from apps.student.models import Enrollment, Student
from apps.subjects.models import SubjectClassAssignment
from apps.teachers.models import SubjectAssignment


TRACK_SPLITS = {
    'AB': ('A', 'B'),
    'CD': ('C', 'D'),
}


class Command(BaseCommand):
    help = "Scinde les classes combinees 1ere AB/CD en series separees 1ere A/B/C/D."

    def add_arguments(self, parser):
        parser.add_argument('--dry-run', action='store_true', help='Affiche les operations sans modifier la base.')

    def handle(self, *args, **options):
        dry_run = options['dry_run']

        with transaction.atomic():
            source_classes = list(
                Class.objects.select_related('class_teacher', 'school')
                .filter(level_code='1ERE', academic_track__in=TRACK_SPLITS.keys())
                .order_by('academic_year', 'academic_track', 'id')
            )

            if not source_classes:
                self.stdout.write(self.style.WARNING('Aucune classe 1ere AB/CD a normaliser.'))
                if dry_run:
                    transaction.set_rollback(True)
                return

            for source_class in source_classes:
                target_tracks = TRACK_SPLITS[source_class.academic_track]
                target_classes = [self.get_or_create_target_class(source_class, track, dry_run) for track in target_tracks]
                target_by_track = {target.academic_track: target for target in target_classes}
                target_cycle = [target_by_track[track] for track in target_tracks]

                student_targets = self.reassign_students(source_class, target_cycle, dry_run)
                self.reassign_enrollments(source_class, student_targets, target_cycle, dry_run)
                self.reassign_attendance(source_class, student_targets, dry_run)
                self.copy_fee_structures(source_class, target_cycle, dry_run)
                self.copy_subject_class_assignments(source_class, target_cycle, dry_run)
                self.copy_teacher_assignments(source_class, target_cycle, dry_run)
                self.copy_exams_and_grades(source_class, student_targets, target_cycle, dry_run)

                self.stdout.write(
                    self.style.SUCCESS(
                        f"{'[dry-run] ' if dry_run else ''}Normalisation preparee pour {source_class.name} ({source_class.academic_year}) -> "
                        + ', '.join(target.name for target in target_cycle)
                    )
                )

                if not dry_run:
                    source_class.delete()

            if dry_run:
                transaction.set_rollback(True)
                self.stdout.write(self.style.WARNING('Dry-run termine, aucune modification n a ete enregistree.'))

    def get_or_create_target_class(self, source_class, track, dry_run):
        target_class, created = Class.objects.get_or_create(
            level_code='1ERE',
            academic_track=track,
            section=source_class.section,
            academic_year=source_class.academic_year,
            defaults={
                'name': '',
                'grade_level': source_class.grade_level,
                'school_cycle': source_class.school_cycle,
                'class_teacher': source_class.class_teacher,
                'max_capacity': source_class.max_capacity,
                'room_number': source_class.room_number,
                'school': source_class.school,
            },
        )

        if created:
            self.stdout.write(
                self.style.SUCCESS(
                    f"{'[dry-run] ' if dry_run else ''}Creation de {target_class.name} pour {source_class.academic_year}"
                )
            )
        return target_class

    def assign_student_targets(self, students, target_classes):
        assignments = {}
        for index, student in enumerate(students):
            assignments[student.id] = target_classes[index % len(target_classes)]
        return assignments

    def reassign_students(self, source_class, target_classes, dry_run):
        students = list(Student.objects.filter(classe_actuelle=source_class).order_by('id'))
        student_targets = self.assign_student_targets(students, target_classes)

        for student in students:
            target_class = student_targets[student.id]
            self.stdout.write(
                f"{'[dry-run] ' if dry_run else ''}Eleve {student.matricule} -> {target_class.name}"
            )
            if not dry_run:
                student.classe_actuelle = target_class
                student.save(update_fields=['classe_actuelle'])

        return student_targets

    def resolve_target_for_student(self, student_id, student_targets, fallback_targets):
        if student_id in student_targets:
            return student_targets[student_id]
        return fallback_targets[student_id % len(fallback_targets)]

    def reassign_enrollments(self, source_class, student_targets, target_classes, dry_run):
        enrollments = list(Enrollment.objects.filter(classe=source_class).select_related('student').order_by('student_id', 'id'))
        for enrollment in enrollments:
            target_class = self.resolve_target_for_student(enrollment.student_id, student_targets, target_classes)
            existing = Enrollment.objects.filter(
                student=enrollment.student,
                classe=target_class,
                annee_scolaire=enrollment.annee_scolaire,
            ).exclude(pk=enrollment.pk).first()

            self.stdout.write(
                f"{'[dry-run] ' if dry_run else ''}Inscription {enrollment.student.matricule} -> {target_class.name}"
            )
            if dry_run:
                continue

            if existing:
                enrollment.delete()
                continue

            enrollment.classe = target_class
            enrollment.save(update_fields=['classe'])

    def reassign_attendance(self, source_class, student_targets, dry_run):
        records = AttendanceRecord.objects.filter(class_obj=source_class).select_related('student').order_by('student_id', 'attendance_date')
        for record in records:
            target_class = student_targets.get(record.student_id)
            if not target_class:
                continue

            existing = AttendanceRecord.objects.filter(
                student=record.student,
                class_obj=target_class,
                attendance_date=record.attendance_date,
            ).exclude(pk=record.pk).first()

            self.stdout.write(
                f"{'[dry-run] ' if dry_run else ''}Presence {record.student.matricule} {record.attendance_date} -> {target_class.name}"
            )
            if dry_run:
                continue

            if existing:
                record.delete()
                continue

            record.class_obj = target_class
            record.save(update_fields=['class_obj'])

    def copy_fee_structures(self, source_class, target_classes, dry_run):
        for fee_structure in FeeStructure.objects.filter(class_obj=source_class):
            for target_class in target_classes:
                self.stdout.write(
                    f"{'[dry-run] ' if dry_run else ''}Frais {fee_structure.academic_year} copies vers {target_class.name}"
                )
                if dry_run:
                    continue

                FeeStructure.objects.get_or_create(
                    class_obj=target_class,
                    academic_year=fee_structure.academic_year,
                    defaults={
                        'tuition_fee': fee_structure.tuition_fee,
                        'registration_fee': fee_structure.registration_fee,
                        'examination_fee': fee_structure.examination_fee,
                        'miscellaneous_fee': fee_structure.miscellaneous_fee,
                        'total_fee': fee_structure.total_fee,
                    },
                )
        if not dry_run:
            FeeStructure.objects.filter(class_obj=source_class).delete()

    def copy_subject_class_assignments(self, source_class, target_classes, dry_run):
        assignments = SubjectClassAssignment.objects.filter(class_obj=source_class).select_related('subject')
        for assignment in assignments:
            for target_class in target_classes:
                self.stdout.write(
                    f"{'[dry-run] ' if dry_run else ''}Cours-classe {assignment.subject.name} -> {target_class.name}"
                )
                if dry_run:
                    continue

                SubjectClassAssignment.objects.get_or_create(
                    subject=assignment.subject,
                    class_obj=target_class,
                    academic_year=assignment.academic_year,
                    defaults={'is_active': assignment.is_active},
                )
        if not dry_run:
            assignments.delete()

    def copy_teacher_assignments(self, source_class, target_classes, dry_run):
        assignments = SubjectAssignment.objects.filter(class_assigned=source_class).select_related('teacher', 'subject')
        for assignment in assignments:
            for target_class in target_classes:
                self.stdout.write(
                    f"{'[dry-run] ' if dry_run else ''}Affectation {assignment.subject.name} / {assignment.teacher.teacher_id} -> {target_class.name}"
                )
                if dry_run:
                    continue

                SubjectAssignment.objects.get_or_create(
                    teacher=assignment.teacher,
                    subject=assignment.subject,
                    class_assigned=target_class,
                    academic_year=assignment.academic_year,
                )
        if not dry_run:
            assignments.delete()

    def copy_exams_and_grades(self, source_class, student_targets, target_classes, dry_run):
        source_exams = list(Exam.objects.filter(class_obj=source_class).select_related('subject'))
        if not source_exams:
            return

        exam_map = defaultdict(dict)
        for exam in source_exams:
            for target_class in target_classes:
                new_name = exam.name.replace(source_class.name, target_class.name)
                self.stdout.write(
                    f"{'[dry-run] ' if dry_run else ''}Examen {exam.name} -> {target_class.name}"
                )
                if dry_run:
                    continue

                target_exam, _ = Exam.objects.get_or_create(
                    name=new_name,
                    subject=exam.subject,
                    class_obj=target_class,
                    exam_type=exam.exam_type,
                    exam_date=exam.exam_date,
                    defaults={
                        'total_marks': exam.total_marks,
                        'pass_marks': exam.pass_marks,
                    },
                )
                exam_map[exam.id][target_class.id] = target_exam

        source_grades = Grade.objects.filter(exam__class_obj=source_class).select_related('student', 'exam')
        for grade in source_grades:
            target_class = student_targets.get(grade.student_id)
            if not target_class or dry_run:
                continue

            target_exam = exam_map.get(grade.exam_id, {}).get(target_class.id)
            if not target_exam:
                continue

            Grade.objects.update_or_create(
                student=grade.student,
                exam=target_exam,
                defaults={
                    'marks': grade.marks,
                    'comments': grade.comments,
                },
            )

        if not dry_run:
            Grade.objects.filter(exam__class_obj=source_class).delete()
            Exam.objects.filter(class_obj=source_class).delete()
