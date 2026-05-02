from django.db import migrations, models
import django.db.models.deletion


def seed_subject_class_assignments(apps, schema_editor):
    Subject = apps.get_model('subjects', 'Subject')
    Class = apps.get_model('classe', 'Class')
    SubjectClassAssignment = apps.get_model('subjects', 'SubjectClassAssignment')

    for subject in Subject.objects.all():
        grade_levels = set(subject.grade_levels or [])
        for class_obj in Class.objects.filter(grade_level__in=grade_levels):
            SubjectClassAssignment.objects.get_or_create(
                subject=subject,
                class_obj=class_obj,
                academic_year=class_obj.academic_year,
            )


class Migration(migrations.Migration):

    dependencies = [
        ('classe', '0004_class_structure_fields'),
        ('subjects', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='SubjectClassAssignment',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('academic_year', models.CharField(max_length=9)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('class_obj', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='subject_assignments', to='classe.class')),
                ('subject', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='class_assignments', to='subjects.subject')),
            ],
            options={
                'verbose_name': 'Subject class assignment',
                'verbose_name_plural': 'Subject class assignments',
                'db_table': 'subject_class_assignments',
                'ordering': ['academic_year', 'class_obj__grade_level', 'subject__code'],
                'unique_together': {('subject', 'class_obj', 'academic_year')},
            },
        ),
        migrations.RunPython(seed_subject_class_assignments, migrations.RunPython.noop),
    ]
