"""
Services d'import en masse pour SchoolHub.
Chaque fonction parse un fichier (CSV ou Excel), valide les lignes,
et retourne un rapport { 'valid': [...], 'errors': [...] }.
"""

import csv
import io
from datetime import datetime

from django.db import transaction

from apps.authentication.models import CustomUser, School
from apps.classe.models import Class
from apps.student.models import Student, Enrollment
from apps.subjects.models import Subject
from apps.teachers.models import Teacher, SubjectAssignment


# ─────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────

def read_uploaded_file(file_obj):
    """
    Lit un fichier CSV ou Excel uploade et retourne une liste de dicts.
    Supporte .csv, .xlsx, .xls
    """
    name = file_obj.name.lower()

    if name.endswith('.csv'):
        content = file_obj.read().decode('utf-8-sig')
        reader = csv.DictReader(io.StringIO(content), delimiter=';')
        # Essayer avec virgule si aucune colonne trouvee
        rows = list(reader)
        if rows and len(rows[0]) <= 1:
            content = file_obj.read().decode('utf-8-sig') if hasattr(file_obj, 'seek') else content
            if hasattr(file_obj, 'seek'):
                file_obj.seek(0)
                content = file_obj.read().decode('utf-8-sig')
            reader = csv.DictReader(io.StringIO(content), delimiter=',')
            rows = list(reader)
        return rows

    elif name.endswith(('.xlsx', '.xls')):
        try:
            import openpyxl
        except ImportError:
            raise ValueError("Le module openpyxl n'est pas installe. Installez-le avec: pip install openpyxl")

        wb = openpyxl.load_workbook(file_obj, read_only=True)
        ws = wb.active
        rows_iter = ws.iter_rows(values_only=True)
        headers = [str(h).strip().lower() if h else '' for h in next(rows_iter)]
        data = []
        for row in rows_iter:
            row_dict = {}
            for idx, val in enumerate(row):
                if idx < len(headers) and headers[idx]:
                    row_dict[headers[idx]] = str(val).strip() if val is not None else ''
            if any(row_dict.values()):
                data.append(row_dict)
        return data
    else:
        raise ValueError("Format non supporte. Utilisez .csv, .xlsx ou .xls")


import unicodedata

def normalize_keys(row):
    """Normalise les cles du dict (minuscules, sans espaces, sans accents) et mappe les synonymes."""
    normalized = {}
    for k, v in row.items():
        if isinstance(k, str):
            # Enlever les accents
            k_clean = unicodedata.normalize('NFKD', k).encode('ASCII', 'ignore').decode('utf-8')
            k_clean = k_clean.strip().lower().replace(' ', '_').replace("'", "_")
            
            # Mappage de synonymes courants
            if k_clean in ['prenoms', 'first_name']:
                k_clean = 'prenom'
            elif k_clean in ['noms', 'last_name', 'nom_de_l_eleve', 'nom_eleve']:
                k_clean = 'nom'
            elif k_clean in ['date_de_naissance', 'ne_le', 'dob', 'naissance']:
                k_clean = 'date_naissance'
            elif k_clean in ['sexe', 'genre', 'gender']:
                k_clean = 'sexe'
            elif k_clean in ['telephone_parent', 'contact_parent', 'tel_parent']:
                k_clean = 'telephone_parent'
            elif k_clean in ['nom_du_parent', 'parent']:
                k_clean = 'nom_parent'
                
            normalized[k_clean] = str(v).strip() if v is not None else ''
    return normalized


def parse_date(value):
    """Parse une date depuis plusieurs formats courants."""
    if not value:
        return None
    
    # Gérer les dates venant d'Excel (si c'est un format string ISO)
    if isinstance(value, str) and len(value) >= 10 and value[4] == '-' and value[7] == '-':
        try:
            return datetime.strptime(value[:10], '%Y-%m-%d').date()
        except ValueError:
            pass

    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y', '%d.%m.%Y'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def generate_username(first_name, last_name, existing_usernames):
    """Genere un username unique a partir du prenom et nom."""
    base = unicodedata.normalize('NFKD', f"{first_name[0]}{last_name}").encode('ASCII', 'ignore').decode('utf-8')
    base = base.lower().replace(' ', '').replace("'", "")
    username = base
    counter = 1
    while username in existing_usernames:
        username = f"{base}{counter}"
        counter += 1
    existing_usernames.add(username)
    return username


# ─────────────────────────────────────────────
#  Import Eleves
# ─────────────────────────────────────────────

def validate_students(rows, school, academic_year):
    """
    Valide les lignes d'import eleves.
    Colonnes attendues: prenom, nom, date_naissance, sexe, classe, matricule (optionnel),
                        telephone, nom_parent, telephone_parent
    """
    valid = []
    errors = []
    existing_matricules = set(Student.objects.values_list('matricule', flat=True))
    existing_usernames = set(CustomUser.objects.values_list('username', flat=True))

    # Charger les classes disponibles
    classes_map = {}
    for cls in Class.objects.filter(academic_year=academic_year):
        classes_map[cls.name.lower()] = cls
        classes_map[cls.level_code.lower()] = cls
        # Aussi accepter "6eme a", "6EME A", etc.
        key = f"{cls.level_code} {cls.section}".strip().lower()
        classes_map[key] = cls
        
        # Variante avec 'eme' collé
        alt_key = key.replace('eme', '').replace(' ', '')
        classes_map[alt_key] = cls # ex: '6a'

    for idx, raw_row in enumerate(rows, start=2):
        row = normalize_keys(raw_row)
        line_errors = []

        prenom = row.get('prenom', '').strip()
        nom = row.get('nom', '').strip()
        date_naissance = row.get('date_naissance', '').strip()
        sexe = row.get('sexe', '').strip().upper()
        
        # Nettoyer le nom de la classe (enlever les accents comme è dans 6ème)
        classe_str = row.get('classe', '').strip().lower()
        classe_str = unicodedata.normalize('NFKD', classe_str).encode('ASCII', 'ignore').decode('utf-8')
        
        matricule = row.get('matricule', '').strip()
        telephone = row.get('telephone', '').strip()
        nom_parent = row.get('nom_parent', '').strip()
        tel_parent = row.get('telephone_parent', '').strip()

        if not prenom:
            line_errors.append("Prenom manquant")
        if not nom:
            line_errors.append("Nom manquant")
        if not date_naissance:
            line_errors.append("Date de naissance manquante")
        else:
            parsed_date = parse_date(date_naissance)
            if not parsed_date:
                line_errors.append(f"Date invalide: {date_naissance}")

        if classe_str:
            # Essayer de trouver la classe exacte ou approchante
            matched_class = classes_map.get(classe_str)
            if not matched_class:
                # Essayer en retirant les espaces (ex: "6eme a" -> "6emea")
                matched_class = classes_map.get(classe_str.replace(' ', ''))
            
            if not matched_class:
                line_errors.append(f"Classe inconnue: {classe_str}")
        else:
            matched_class = None

        if matricule and matricule in existing_matricules:
            line_errors.append(f"Matricule deja utilise: {matricule}")

        if line_errors:
            errors.append({'line': idx, 'data': raw_row, 'errors': line_errors})
        else:
            username = generate_username(prenom, nom, existing_usernames)
            if matricule:
                existing_matricules.add(matricule)
            valid.append({
                'line': idx,
                'prenom': prenom,
                'nom': nom,
                'date_naissance': parse_date(date_naissance),
                'sexe': sexe,
                'classe': matched_class,
                'matricule': matricule,
                'username': username,
                'telephone': telephone,
                'nom_parent': nom_parent,
                'telephone_parent': tel_parent,
            })

    return valid, errors


@transaction.atomic
def import_students(valid_rows, school, academic_year):
    """Cree les eleves valides en base."""
    created = []
    counter = Student.objects.count() + 1

    for row in valid_rows:
        # Génération d'un mot de passe par défaut plus sécurisé (ex: Jean@2010)
        dob_year = row['date_naissance'].year if row['date_naissance'] else '2026'
        default_password = f"{row['prenom'].capitalize()}@{dob_year}"

        user = CustomUser.objects.create_user(
            username=row['username'],
            first_name=row['prenom'],
            last_name=row['nom'],
            email=f"{row['username']}@school.local",
            password=default_password,
            role='STUDENT',
            school=school,
        )

        matricule = row['matricule'] or f"MAT-{academic_year[:4]}-{counter:04d}"
        counter += 1

        student = Student.objects.create(
            user=user,
            school=school,
            matricule=matricule,
            date_of_birth=row['date_naissance'],
            address='',
            phone_number=row['telephone'],
            admission_date=datetime.now().date(),
            classe_actuelle=row['classe'],
            contact_urgent=row['telephone_parent'],
            is_active=True,
        )

        if row['classe']:
            Enrollment.objects.create(
                student=student,
                classe=row['classe'],
                annee_scolaire=academic_year,
                school=school,
                status='active',
            )

        created.append({
            'matricule': student.matricule,
            'nom_complet': f"{row['prenom']} {row['nom']}",
            'username': row['username'],
            'classe': row['classe'].name if row['classe'] else 'Non affecte',
        })

    return created


# ─────────────────────────────────────────────
#  Import Enseignants
# ─────────────────────────────────────────────

def validate_teachers(rows, school):
    """
    Colonnes attendues: prenom, nom, specialisation, qualification,
                        date_embauche, telephone, email
    """
    valid = []
    errors = []
    existing_usernames = set(CustomUser.objects.values_list('username', flat=True))
    existing_ids = set(Teacher.objects.values_list('teacher_id', flat=True))

    for idx, raw_row in enumerate(rows, start=2):
        row = normalize_keys(raw_row)
        line_errors = []

        prenom = row.get('prenom', '').strip()
        nom = row.get('nom', '').strip()
        specialisation = row.get('specialisation', row.get('specialization', '')).strip()
        qualification = row.get('qualification', '').strip()
        date_embauche = row.get('date_embauche', row.get('hire_date', '')).strip()
        telephone = row.get('telephone', '').strip()
        email = row.get('email', '').strip()

        if not prenom:
            line_errors.append("Prenom manquant")
        if not nom:
            line_errors.append("Nom manquant")
        if not specialisation:
            line_errors.append("Specialisation manquante")

        if line_errors:
            errors.append({'line': idx, 'data': raw_row, 'errors': line_errors})
        else:
            username = generate_username(prenom, nom, existing_usernames)
            # Auto-generate teacher_id
            teacher_counter = len(existing_ids) + len(valid) + 1
            teacher_id = f"TCH-{teacher_counter:03d}"
            while teacher_id in existing_ids:
                teacher_counter += 1
                teacher_id = f"TCH-{teacher_counter:03d}"

            valid.append({
                'line': idx,
                'prenom': prenom,
                'nom': nom,
                'username': username,
                'email': email or f"{username}@school.local",
                'telephone': telephone,
                'specialisation': specialisation,
                'qualification': qualification or 'Non renseigne',
                'date_embauche': parse_date(date_embauche) or datetime.now().date(),
                'teacher_id': teacher_id,
            })

    return valid, errors


@transaction.atomic
def import_teachers(valid_rows, school):
    """Cree les enseignants valides en base."""
    created = []
    for row in valid_rows:
        # Génération d'un mot de passe par défaut (ex: Marie@2024)
        hire_year = row['date_embauche'].year if row['date_embauche'] else '2026'
        default_password = f"{row['prenom'].capitalize()}@{hire_year}"

        user = CustomUser.objects.create_user(
            username=row['username'],
            first_name=row['prenom'],
            last_name=row['nom'],
            email=row['email'],
            password=default_password,
            role='TEACHER',
            school=school,
            phone_number=row['telephone'],
        )

        teacher = Teacher.objects.create(
            user=user,
            school=school,
            teacher_id=row['teacher_id'],
            specialization=row['specialisation'],
            qualification=row['qualification'],
            hire_date=row['date_embauche'],
            is_active=True,
        )

        created.append({
            'teacher_id': teacher.teacher_id,
            'nom_complet': f"{row['prenom']} {row['nom']}",
            'username': row['username'],
            'specialisation': row['specialisation'],
        })

    return created


# ─────────────────────────────────────────────
#  Import Classes
# ─────────────────────────────────────────────

VALID_LEVEL_CODES = {
    'M1', 'M2', 'CI', 'CP', 'CE1', 'CE2', 'CM1', 'CM2',
    '6EME', '5EME', '4EME', '3EME', '2NDE', '1ERE', 'TLE',
}


def validate_classes(rows, school, academic_year):
    """
    Colonnes attendues: niveau (level_code), section, serie (academic_track),
                        capacite, salle
    """
    valid = []
    errors = []

    existing = set(
        Class.objects.filter(academic_year=academic_year)
        .values_list('level_code', 'section', 'academic_track')
    )

    for idx, raw_row in enumerate(rows, start=2):
        row = normalize_keys(raw_row)
        line_errors = []

        niveau = row.get('niveau', row.get('level_code', '')).strip().upper()
        section = row.get('section', 'A').strip().upper()
        serie = row.get('serie', row.get('academic_track', '')).strip().upper()
        capacite = row.get('capacite', row.get('capacity', '40')).strip()
        salle = row.get('salle', row.get('room_number', '')).strip()

        if not niveau:
            line_errors.append("Niveau manquant")
        elif niveau not in VALID_LEVEL_CODES:
            line_errors.append(f"Niveau invalide: {niveau}. Valeurs possibles: {', '.join(sorted(VALID_LEVEL_CODES))}")

        try:
            cap = int(capacite)
        except (ValueError, TypeError):
            cap = 40
            line_errors.append(f"Capacite invalide: {capacite}")

        key = (niveau, section, serie)
        if key in existing:
            line_errors.append(f"Classe {niveau} {serie} {section} existe deja pour {academic_year}")

        if line_errors:
            errors.append({'line': idx, 'data': raw_row, 'errors': line_errors})
        else:
            existing.add(key)
            valid.append({
                'line': idx,
                'level_code': niveau,
                'section': section,
                'academic_track': serie,
                'max_capacity': cap,
                'room_number': salle,
            })

    return valid, errors


@transaction.atomic
def import_classes(valid_rows, school, academic_year):
    """Cree les classes valides en base."""
    created = []
    for row in valid_rows:
        cls = Class(
            school=school,
            level_code=row['level_code'],
            section=row['section'],
            academic_track=row['academic_track'],
            academic_year=academic_year,
            grade_level=0,
            max_capacity=row['max_capacity'],
            room_number=row['room_number'],
        )
        cls.save()  # Triggers build_name() and grade_level auto-assignment

        created.append({
            'name': cls.name,
            'level_code': cls.level_code,
            'capacity': cls.max_capacity,
            'room_number': cls.room_number,
        })

    return created


# ─────────────────────────────────────────────
#  Generation de templates CSV
# ─────────────────────────────────────────────

TEMPLATES = {
    'students': {
        'filename': 'modele_import_eleves.csv',
        'headers': ['prenom', 'nom', 'date_naissance', 'sexe', 'classe', 'matricule', 'telephone', 'nom_parent', 'telephone_parent'],
        'example': ['Ibrahim', 'Kone', '2012-05-15', 'M', '6EME A', '', '+229 97000000', 'Jean Kone', '+229 96000000'],
    },
    'teachers': {
        'filename': 'modele_import_enseignants.csv',
        'headers': ['prenom', 'nom', 'specialisation', 'qualification', 'date_embauche', 'telephone', 'email'],
        'example': ['Amadou', 'Diallo', 'Mathematiques', 'Master', '2020-09-01', '+229 97000000', 'amadou@ecole.com'],
    },
    'classes': {
        'filename': 'modele_import_classes.csv',
        'headers': ['niveau', 'section', 'serie', 'capacite', 'salle'],
        'example': ['6EME', 'A', '', '40', 'S01'],
    },
}


def generate_csv_template(import_type):
    """Genere un fichier CSV modele avec les en-tetes et un exemple."""
    template = TEMPLATES.get(import_type)
    if not template:
        return None, None

    output = io.StringIO()
    writer = csv.writer(output, delimiter=';')
    writer.writerow(template['headers'])
    writer.writerow(template['example'])

    return template['filename'], output.getvalue()
