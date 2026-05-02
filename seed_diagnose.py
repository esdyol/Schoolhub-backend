import os
import sys
import django
from django.utils import timezone

# Setup Django environment
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
django.setup()

from apps.authentication.models import CustomUser
from apps.student.models import Student
from apps.teachers.models import Teacher
from apps.subjects.models import Subject
from apps.classe.models import Class

def diagnostic():
    print("--- DIAGNOSTIC DU BACKEND ---")
    
    # 1. Verification des Utilisateurs
    print(f"Utilisateurs totaux: {CustomUser.objects.count()}")
    for user in CustomUser.objects.all():
        print(f" - {user.username} | Role: {user.role} | Superuser: {user.is_superuser}")
        if (user.is_superuser or user.is_staff) and user.role != 'ADMIN':
            print(f"   [!] Reparation du role pour {user.username} -> ADMIN")
            user.role = 'ADMIN'
            user.save()

    # 2. Verification des Donnees de Base
    classes_count = Class.objects.count()
    subjects_count = Subject.objects.count()
    teachers_count = Teacher.objects.count()
    students_count = Student.objects.count()
    
    print(f"Classes: {classes_count}")
    print(f"Matières: {subjects_count}")
    print(f"Professeurs: {teachers_count}")
    print(f"Étudiants: {students_count}")

    # 3. Seeding si necessaire
    if classes_count == 0:
        print("--- SEEDING: Creation de donnees de test ---")
        
        # Matiere
        sub, _ = Subject.objects.get_or_create(
            code="MATH101", 
            defaults={"name": "Mathématiques", "is_mandatory": True}
        )
        print(" + Matière 'Mathématiques' créée.")

        # Classe
        cls, _ = Class.objects.get_or_create(
            name="6ème A", 
            defaults={"grade_level": 6, "section": "A"}
        )
        print(" + Classe '6ème A' créée.")

        # Admin User check
        admin = CustomUser.objects.filter(is_superuser=True).first()
        if not admin:
            print(" [!] Aucun superutilisateur trouvé. Veuillez en créer un avec 'python manage.py createsuperuser'")
        
        # Test Teacher
        t_user, _ = CustomUser.objects.get_or_create(
            username="prof_test",
            defaults={"email": "prof@test.com", "role": "TEACHER", "first_name": "Jean", "last_name": "Dupont"}
        )
        if _: t_user.set_password("pass1234"); t_user.save()
        
        teacher, _ = Teacher.objects.get_or_create(
            user=t_user,
            defaults={"teacher_id": "T001", "hire_date": timezone.now().date(), "qualification": "Master", "specialization": "Maths"}
        )
        print(" + Professeur 'Jean Dupont' créé (login: prof_test / pass1234).")

        # Test Student
        s_user, _ = CustomUser.objects.get_or_create(
            username="eleve_test",
            defaults={"email": "eleve@test.com", "role": "STUDENT", "first_name": "Alice", "last_name": "Bernard"}
        )
        if _: s_user.set_password("pass1234"); s_user.save()
        
        student, _ = Student.objects.get_or_create(
            user=s_user,
            defaults={
                "matricule": "S2024001", 
                "date_of_birth": "2012-05-15", 
                "address": "123 Rue de l'Ecole",
                "phone_number": "0123456789",
                "admission_date": timezone.now().date(),
                "classe_actuelle": cls
            }
        )
        print(" + Étudiant 'Alice Bernard' créé (login: eleve_test / pass1234).")

    print("\n--- TERMINE ---")
    print("Veuillez maintenant redémarrer le serveur et essayer de vous connecter.")

if __name__ == "__main__":
    diagnostic()
