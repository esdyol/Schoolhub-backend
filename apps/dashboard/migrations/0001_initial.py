from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('authentication', '0003_school_alter_customuser_role_customuser_school'),
    ]

    operations = [
        migrations.CreateModel(
            name='NationalExamResult',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('academic_year', models.CharField(max_length=9)),
                ('exam_type', models.CharField(choices=[('CEP', 'CEP'), ('BEPC', 'BEPC'), ('BAC', 'BAC')], max_length=10)),
                ('series_label', models.CharField(max_length=50)),
                ('present_count', models.PositiveIntegerField(default=0)),
                ('admitted_count', models.PositiveIntegerField(default=0)),
                ('display_order', models.PositiveIntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('school', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='nationalexamresult_set', to='authentication.school')),
            ],
            options={
                'verbose_name': 'National exam result',
                'verbose_name_plural': 'National exam results',
                'db_table': 'national_exam_results',
                'ordering': ['academic_year', 'exam_type', 'display_order', 'series_label'],
                'unique_together': {('school', 'academic_year', 'exam_type', 'series_label')},
            },
        ),
    ]
