from django.db import models

from core.mixins import TenantMixin


LEVEL_ORDER_MAP = {
    'M1': 1,
    'M2': 2,
    'CI': 3,
    'CP': 4,
    'CE1': 5,
    'CE2': 6,
    'CM1': 7,
    'CM2': 8,
    '6EME': 9,
    '5EME': 10,
    '4EME': 11,
    '3EME': 12,
    '2NDE': 13,
    '1ERE': 14,
    'TLE': 15,
}


def get_school_category_from_level_code(level_code):
    if level_code in {'M1', 'M2', 'CI', 'CP', 'CE1', 'CE2', 'CM1', 'CM2'}:
        return 'PRIMAIRE'
    if level_code in {'6EME', '5EME', '4EME', '3EME'}:
        return 'COLLEGE'
    if level_code in {'2NDE', '1ERE', 'TLE'}:
        return 'SECONDAIRE'
    return 'NON_CLASSE'


class Class(TenantMixin):
    class SchoolCycle(models.TextChoices):
        PRIMAIRE = 'PRIMAIRE', 'Primaire'
        COLLEGE = 'COLLEGE', 'College'
        SECONDAIRE = 'SECONDAIRE', 'Secondaire'

    class LevelCode(models.TextChoices):
        M1 = 'M1', 'Maternelle 1'
        M2 = 'M2', 'Maternelle 2'
        CI = 'CI', 'CI'
        CP = 'CP', 'CP'
        CE1 = 'CE1', 'CE1'
        CE2 = 'CE2', 'CE2'
        CM1 = 'CM1', 'CM1'
        CM2 = 'CM2', 'CM2'
        SIXIEME = '6EME', '6eme'
        CINQUIEME = '5EME', '5eme'
        QUATRIEME = '4EME', '4eme'
        TROISIEME = '3EME', '3eme'
        SECONDE = '2NDE', '2nde'
        PREMIERE = '1ERE', '1ere'
        TERMINALE = 'TLE', 'Terminale'

    class AcademicTrack(models.TextChoices):
        NONE = '', 'Aucune'
        AB = 'AB', 'AB'
        CD = 'CD', 'CD'
        A = 'A', 'A'
        B = 'B', 'B'
        C = 'C', 'C'
        D = 'D', 'D'

    name = models.CharField(max_length=50)
    grade_level = models.IntegerField()
    section = models.CharField(max_length=4, blank=True, default='')
    school_cycle = models.CharField(max_length=20, choices=SchoolCycle.choices, default=SchoolCycle.PRIMAIRE)
    level_code = models.CharField(max_length=10, choices=LevelCode.choices, default=LevelCode.CI)
    academic_track = models.CharField(max_length=4, choices=AcademicTrack.choices, blank=True, default='')
    class_teacher = models.ForeignKey(
        'teachers.Teacher',
        on_delete=models.SET_NULL,
        null=True,
        related_name='managed_classes'
    )
    academic_year = models.CharField(max_length=9)
    max_capacity = models.IntegerField(default=40)
    room_number = models.CharField(max_length=10, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'classes'
        unique_together = ['level_code', 'academic_track', 'section', 'academic_year']
        verbose_name_plural = 'Classes'
        ordering = ['grade_level', 'level_code', 'academic_track', 'section']

    def save(self, *args, **kwargs):
        self.grade_level = LEVEL_ORDER_MAP.get(self.level_code, self.grade_level or 0)
        self.school_cycle = get_school_category_from_level_code(self.level_code)
        self.name = self.build_name()
        super().save(*args, **kwargs)

    def build_name(self):
        label = self.get_level_code_display()
        suffix_parts = [part for part in [self.academic_track, self.section] if part]
        return f"{label} {' '.join(suffix_parts)}".strip()

    @property
    def school_category(self):
        return get_school_category_from_level_code(self.level_code)

    def __str__(self):
        return self.name


class Timetable(models.Model):
    """Class timetable with schedule."""

    class_obj = models.OneToOneField(
        Class,
        on_delete=models.CASCADE,
        related_name='timetable'
    )
    schedule = models.JSONField(
        default=dict,
        help_text="JSON schedule with day as key and periods as value"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'timetables'
        verbose_name_plural = 'Timetables'

    def __str__(self):
        return f"Timetable for {self.class_obj.name}"
