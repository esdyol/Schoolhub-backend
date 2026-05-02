from django.db import migrations, models


def populate_class_structure(apps, schema_editor):
    Class = apps.get_model('classe', 'Class')

    level_map = {
        1: ('PRIMAIRE', 'M1'),
        2: ('PRIMAIRE', 'M2'),
        3: ('PRIMAIRE', 'CI'),
        4: ('PRIMAIRE', 'CP'),
        5: ('PRIMAIRE', 'CE1'),
        6: ('PRIMAIRE', 'CE2'),
        7: ('PRIMAIRE', 'CM1'),
        8: ('PRIMAIRE', 'CM2'),
        9: ('COLLEGE', '6EME'),
        10: ('COLLEGE', '5EME'),
        11: ('COLLEGE', '4EME'),
        12: ('COLLEGE', '3EME'),
        13: ('SECONDAIRE', '2NDE'),
        14: ('SECONDAIRE', '1ERE'),
        15: ('SECONDAIRE', 'TLE'),
    }

    display_map = {
        'M1': 'Maternelle 1',
        'M2': 'Maternelle 2',
        'CI': 'CI',
        'CP': 'CP',
        'CE1': 'CE1',
        'CE2': 'CE2',
        'CM1': 'CM1',
        'CM2': 'CM2',
        '6EME': '6eme',
        '5EME': '5eme',
        '4EME': '4eme',
        '3EME': '3eme',
        '2NDE': '2nde',
        '1ERE': '1ere',
        'TLE': 'Terminale',
    }

    for class_obj in Class.objects.all():
        school_cycle, level_code = level_map.get(class_obj.grade_level, ('PRIMAIRE', 'CI'))
        class_obj.school_cycle = school_cycle
        class_obj.level_code = level_code
        class_obj.academic_track = class_obj.section or ''
        suffix_parts = [part for part in [class_obj.academic_track, class_obj.section] if part and part != class_obj.academic_track]
        base_name = display_map.get(level_code, class_obj.name)
        class_obj.name = f"{base_name} {' '.join(suffix_parts)}".strip() if suffix_parts else (
            f"{base_name} {class_obj.academic_track}".strip()
        )
        class_obj.save(update_fields=['school_cycle', 'level_code', 'academic_track', 'name'])


class Migration(migrations.Migration):

    dependencies = [
        ('classe', '0003_class_school'),
    ]

    operations = [
        migrations.AlterField(
            model_name='class',
            name='section',
            field=models.CharField(blank=True, default='', max_length=4),
        ),
        migrations.AddField(
            model_name='class',
            name='academic_track',
            field=models.CharField(blank=True, choices=[('', 'Aucune'), ('AB', 'AB'), ('CD', 'CD'), ('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')], default='', max_length=4),
        ),
        migrations.AddField(
            model_name='class',
            name='level_code',
            field=models.CharField(choices=[('M1', 'Maternelle 1'), ('M2', 'Maternelle 2'), ('CI', 'CI'), ('CP', 'CP'), ('CE1', 'CE1'), ('CE2', 'CE2'), ('CM1', 'CM1'), ('CM2', 'CM2'), ('6EME', '6eme'), ('5EME', '5eme'), ('4EME', '4eme'), ('3EME', '3eme'), ('2NDE', '2nde'), ('1ERE', '1ere'), ('TLE', 'Terminale')], default='CI', max_length=10),
        ),
        migrations.AddField(
            model_name='class',
            name='school_cycle',
            field=models.CharField(choices=[('PRIMAIRE', 'Primaire'), ('COLLEGE', 'College'), ('SECONDAIRE', 'Secondaire')], default='PRIMAIRE', max_length=20),
        ),
        migrations.RunPython(populate_class_structure, migrations.RunPython.noop),
        migrations.AlterUniqueTogether(
            name='class',
            unique_together={('level_code', 'academic_track', 'section', 'academic_year')},
        ),
    ]
