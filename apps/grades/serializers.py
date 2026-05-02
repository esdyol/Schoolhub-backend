"""
Grade serializers.
"""

from rest_framework import serializers

from apps.grades.models import Exam, Grade, ReportCard


class ExamSerializer(serializers.ModelSerializer):
    """Serializer for Exam model."""

    subject_name = serializers.SerializerMethodField(read_only=True)
    subjectName = serializers.SerializerMethodField(read_only=True)
    class_name = serializers.SerializerMethodField(read_only=True)
    className = serializers.SerializerMethodField(read_only=True)
    school_cycle = serializers.SerializerMethodField(read_only=True)
    schoolCycle = serializers.SerializerMethodField(read_only=True)
    academic_year = serializers.SerializerMethodField(read_only=True)
    academicYear = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Exam
        fields = [
            'id',
            'name',
            'exam_type',
            'term',
            'subject',
            'subject_name',
            'subjectName',
            'class_obj',
            'class_name',
            'className',
            'school_cycle',
            'schoolCycle',
            'academic_year',
            'academicYear',
            'total_marks',
            'pass_marks',
            'exam_date',
        ]
        read_only_fields = ['id']

    def get_subject_name(self, obj):
        return obj.subject.name

    def get_subjectName(self, obj):
        return self.get_subject_name(obj)

    def get_class_name(self, obj):
        return obj.class_obj.name

    def get_className(self, obj):
        return self.get_class_name(obj)

    def get_school_cycle(self, obj):
        return obj.class_obj.school_cycle

    def get_schoolCycle(self, obj):
        return self.get_school_cycle(obj)

    def get_academic_year(self, obj):
        return obj.class_obj.academic_year

    def get_academicYear(self, obj):
        return self.get_academic_year(obj)

    def validate(self, attrs):
        class_obj = attrs.get('class_obj', getattr(self.instance, 'class_obj', None))
        subject = attrs.get('subject', getattr(self.instance, 'subject', None))
        term = attrs.get('term', getattr(self.instance, 'term', None))
        exam_type = attrs.get('exam_type', getattr(self.instance, 'exam_type', None))
        name = attrs.get('name', getattr(self.instance, 'name', None))

        if class_obj and subject and term and exam_type and name:
            # Check duplicate name (case-insensitive)
            existing_name = Exam.objects.filter(
                class_obj=class_obj,
                subject=subject,
                term=term,
                name__iexact=name
            )
            if self.instance:
                existing_name = existing_name.exclude(id=self.instance.id)
            if existing_name.exists():
                raise serializers.ValidationError({"name": f"Une evaluation nommee '{name}' existe deja pour ce trimestre."})

            # Check limits
            existing_count = Exam.objects.filter(
                class_obj=class_obj,
                subject=subject,
                term=term,
                exam_type=exam_type
            )
            if self.instance:
                existing_count = existing_count.exclude(id=self.instance.id)
            count = existing_count.count()

            if exam_type == 'QUIZ' and count >= 4:
                raise serializers.ValidationError({"exam_type": "Le nombre maximal d'interrogations (4) est atteint pour ce trimestre."})
            if exam_type == 'ASSIGNMENT' and count >= 2:
                raise serializers.ValidationError({"exam_type": "Le nombre maximal de devoirs (2) est atteint pour ce trimestre."})

        # Check exam_date boundaries
        exam_date = attrs.get('exam_date', getattr(self.instance, 'exam_date', None))
        if class_obj and term and exam_date:
            from apps.grades.models import BulletinAvailability
            term_config = BulletinAvailability.objects.filter(
                school=class_obj.school,
                academic_year=class_obj.academic_year,
                term=term
            ).first()
            if term_config and term_config.start_date and term_config.end_date:
                if not (term_config.start_date <= exam_date <= term_config.end_date):
                    raise serializers.ValidationError({
                        "exam_date": f"La date de l'evaluation doit etre comprise entre le {term_config.start_date.strftime('%d/%m/%Y')} et le {term_config.end_date.strftime('%d/%m/%Y')} pour ce trimestre."
                    })

        # Check completion
        if class_obj and subject and term:
            from apps.grades.models import SubjectTermCompletion
            completion = SubjectTermCompletion.objects.filter(
                class_obj=class_obj,
                subject=subject,
                academic_year=class_obj.academic_year,
                term=term,
                is_completed=True
            ).exists()
            if completion:
                raise serializers.ValidationError({"non_field_errors": "La saisie est cloturee pour cette matiere et ce trimestre."})

        return attrs

class GradeSerializer(serializers.ModelSerializer):
    """Serializer for Grade model."""

    student_name = serializers.SerializerMethodField(read_only=True)

    def validate(self, attrs):
        exam = attrs.get('exam', getattr(self.instance, 'exam', None))
        if exam:
            from apps.grades.models import SubjectTermCompletion
            completion = SubjectTermCompletion.objects.filter(
                class_obj=exam.class_obj,
                subject=exam.subject,
                academic_year=exam.class_obj.academic_year,
                term=exam.term,
                is_completed=True
            ).exists()
            if completion:
                raise serializers.ValidationError({"non_field_errors": "La saisie est cloturee pour cette matiere et ce trimestre."})
        return attrs
    studentName = serializers.SerializerMethodField(read_only=True)
    student_matricule = serializers.SerializerMethodField(read_only=True)
    studentMatricule = serializers.SerializerMethodField(read_only=True)
    exam_name = serializers.SerializerMethodField(read_only=True)
    examName = serializers.SerializerMethodField(read_only=True)
    exam_type = serializers.SerializerMethodField(read_only=True)
    examType = serializers.SerializerMethodField(read_only=True)
    subject_name = serializers.SerializerMethodField(read_only=True)
    subjectName = serializers.SerializerMethodField(read_only=True)
    subject_code = serializers.SerializerMethodField(read_only=True)
    subjectCode = serializers.SerializerMethodField(read_only=True)
    subject_credit_hours = serializers.SerializerMethodField(read_only=True)
    subjectCreditHours = serializers.SerializerMethodField(read_only=True)
    class_name = serializers.SerializerMethodField(read_only=True)
    className = serializers.SerializerMethodField(read_only=True)
    school_cycle = serializers.SerializerMethodField(read_only=True)
    schoolCycle = serializers.SerializerMethodField(read_only=True)
    exam_date = serializers.SerializerMethodField(read_only=True)
    examDate = serializers.SerializerMethodField(read_only=True)
    academic_year = serializers.SerializerMethodField(read_only=True)
    academicYear = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = Grade
        fields = [
            'id',
            'student',
            'student_name',
            'studentName',
            'student_matricule',
            'studentMatricule',
            'exam',
            'exam_name',
            'examName',
            'exam_type',
            'examType',
            'subject_name',
            'subjectName',
            'subject_code',
            'subjectCode',
            'subject_credit_hours',
            'subjectCreditHours',
            'class_name',
            'className',
            'school_cycle',
            'schoolCycle',
            'academic_year',
            'academicYear',
            'exam_date',
            'examDate',
            'marks',
            'grade_letter',
            'comments',
            'created_at',
        ]
        read_only_fields = ['id', 'grade_letter']

    def get_student_name(self, obj):
        return obj.student.user.get_full_name() or obj.student.user.username

    def get_studentName(self, obj):
        return self.get_student_name(obj)

    def get_student_matricule(self, obj):
        return obj.student.matricule

    def get_studentMatricule(self, obj):
        return self.get_student_matricule(obj)

    def get_exam_name(self, obj):
        return obj.exam.name

    def get_examName(self, obj):
        return self.get_exam_name(obj)

    def get_exam_type(self, obj):
        return obj.exam.exam_type

    def get_examType(self, obj):
        return self.get_exam_type(obj)

    def get_subject_name(self, obj):
        return obj.exam.subject.name

    def get_subjectName(self, obj):
        return self.get_subject_name(obj)

    def get_subject_code(self, obj):
        return obj.exam.subject.code

    def get_subjectCode(self, obj):
        return self.get_subject_code(obj)

    def get_subject_credit_hours(self, obj):
        return obj.exam.subject.credit_hours

    def get_subjectCreditHours(self, obj):
        return self.get_subject_credit_hours(obj)

    def get_class_name(self, obj):
        return obj.exam.class_obj.name

    def get_className(self, obj):
        return self.get_class_name(obj)

    def get_school_cycle(self, obj):
        return obj.exam.class_obj.school_cycle

    def get_schoolCycle(self, obj):
        return self.get_school_cycle(obj)

    def get_exam_date(self, obj):
        return obj.exam.exam_date

    def get_examDate(self, obj):
        return self.get_exam_date(obj)

    def get_academic_year(self, obj):
        return obj.exam.class_obj.academic_year

    def get_academicYear(self, obj):
        return self.get_academic_year(obj)


class ReportCardSerializer(serializers.ModelSerializer):
    """Serializer for ReportCard model."""

    student_name = serializers.SerializerMethodField(read_only=True)
    student_matricule = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = ReportCard
        fields = [
            'id',
            'student',
            'student_name',
            'student_matricule',
            'academic_year',
            'term',
            'gpa',
            'overall_grade',
            'generated_date',
        ]
        read_only_fields = ['id', 'generated_date']

    def get_student_name(self, obj):
        return obj.student.user.get_full_name() or obj.student.user.username

    def get_student_matricule(self, obj):
        return obj.student.matricule
