from collections import defaultdict
from django.db.models import Avg, Sum
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.authentication.permissions import IsAdmin
from apps.classe.models import Class
from apps.student.models import Student, Enrollment
from apps.grades.models import Grade

def calculate_student_annual_average(student_id, academic_year):
    """
    Calcule la moyenne annuelle d'un élève.
    Retourne { 'term1': x, 'term2': y, 'term3': z, 'annual': a }
    """
    grades = Grade.objects.filter(
        student_id=student_id,
        exam__class_obj__academic_year=academic_year
    ).select_related('exam__subject')
    
    terms_data = {'FIRST': [], 'SECOND': [], 'THIRD': []}
    term_map = {1: 'FIRST', 2: 'SECOND', 3: 'THIRD'}
    
    for term_num in [1, 2, 3]:
        term_key = term_map[term_num]
        term_grades = [g for g in grades if g.exam.term == term_key]
        student_averages = defaultdict(lambda: {'interrogations': [], 'devoirs': [], 'coeff': 1})
        for cg in term_grades:
            subj = cg.exam.subject
            note_sur_20 = (cg.marks / cg.exam.total_marks) * 20 if cg.exam.total_marks > 0 else 0
            student_averages[subj.name]['coeff'] = subj.credit_hours or 1
            if cg.exam.exam_type == 'QUIZ':
                student_averages[subj.name]['interrogations'].append(note_sur_20)
            else:
                student_averages[subj.name]['devoirs'].append(note_sur_20)
        
        total_weighted = 0
        total_coeff = 0
        for subj_name, data in student_averages.items():
            ints = data['interrogations']
            devs = data['devoirs']
            moy_int = sum(ints) / len(ints) if ints else None
            moy_dev = sum(devs) / len(devs) if devs else None
            
            if moy_int is not None and moy_dev is not None:
                avg = (moy_int + moy_dev) / 2
            elif moy_int is not None:
                avg = moy_int
            elif moy_dev is not None:
                avg = moy_dev
            else:
                continue
                
            coeff = data['coeff']
            total_weighted += avg * coeff
            total_coeff += coeff
            
        final_term_avg = total_weighted / total_coeff if total_coeff > 0 else None
        terms_data[term_key] = final_term_avg
        
    valid_terms = [t for t in terms_data.values() if t is not None]
    annual_avg = sum(valid_terms) / len(valid_terms) if valid_terms else None
    
    return {
        'term1': terms_data['FIRST'],
        'term2': terms_data['SECOND'],
        'term3': terms_data['THIRD'],
        'annual': annual_avg
    }


@api_view(['GET'])
@permission_classes([IsAuthenticated, IsAdmin])
def year_transition_data(request):
    """
    Récupère les données pour la clôture de classe.
    Fournit la liste des élèves avec leurs moyennes et une suggestion de décision.
    """
    school = request.user.school
    current_year = request.query_params.get('current_year', '2025-2026')
    next_year = request.query_params.get('next_year', '2026-2027')
    class_id = request.query_params.get('class_id')
    
    if not class_id:
        classes = Class.objects.filter(school=school, academic_year=current_year).values('id', 'name')
        return Response({'classes': list(classes)})
        
    try:
        current_class = Class.objects.get(id=class_id, school=school)
    except Class.DoesNotExist:
        return Response({'error': 'Classe introuvable.'}, status=404)
        
    # Find next year classes for mapping (to transfer students to)
    next_year_classes = Class.objects.filter(school=school, academic_year=next_year).values('id', 'name')
    
    # Students
    students = Student.objects.filter(
        classe_actuelle=current_class,
        is_active=True
    ).select_related('user')
    
    results = []
    for s in students:
        avgs = calculate_student_annual_average(s.id, current_year)
        
        # Suggest decision
        suggestion = 'EN_ATTENTE'
        if avgs['annual'] is not None:
            if avgs['annual'] >= 10:
                suggestion = 'ADMIS'
            elif avgs['annual'] >= 7:
                suggestion = 'REDOUBLANT'
            else:
                suggestion = 'EXCLU'
                
        results.append({
            'id': s.id,
            'matricule': s.matricule,
            'full_name': s.user.get_full_name() or s.user.username,
            'averages': avgs,
            'decision': suggestion,
        })
        
    return Response({
        'current_class': {'id': current_class.id, 'name': current_class.name},
        'next_year_classes': list(next_year_classes),
        'students': results
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated, IsAdmin])
def year_transition_process(request):
    """
    Traite la clôture et le passage de classe pour un groupe d'élèves.
    Payload:
    {
        "current_year": "2025-2026",
        "next_year": "2026-2027",
        "current_class_id": 24,
        "decisions": [
            { "student_id": 5, "decision": "ADMIS", "target_class_id": 25 },
            { "student_id": 6, "decision": "REDOUBLANT", "target_class_id": 24 },
            { "student_id": 7, "decision": "EXCLU" }
        ]
    }
    """
    school = request.user.school
    data = request.data
    current_year = data.get('current_year')
    next_year = data.get('next_year')
    decisions = data.get('decisions', [])
    
    if not current_year or not next_year or not decisions:
        return Response({'error': 'Données incomplètes.'}, status=400)
        
    # Process each student
    success_count = 0
    for d in decisions:
        try:
            student = Student.objects.get(id=d['student_id'], school=school)
            decision = d.get('decision')
            target_class_id = d.get('target_class_id')
            
            # End current enrollment
            Enrollment.objects.filter(
                student=student,
                annee_scolaire=current_year
            ).update(status='completed')
            
            if decision == 'EXCLU':
                student.is_active = False
                student.classe_actuelle = None
                student.save()
                
            elif decision in ['ADMIS', 'REDOUBLANT'] and target_class_id:
                target_class = Class.objects.get(id=target_class_id, school=school)
                student.classe_actuelle = target_class
                student.save()
                
                # Create new enrollment
                Enrollment.objects.get_or_create(
                    school=school,
                    student=student,
                    classe=target_class,
                    annee_scolaire=next_year,
                    defaults={'status': 'active'}
                )
            
            success_count += 1
        except Exception as e:
            continue
            
    return Response({
        'success': True,
        'message': f'Passage de classe validé pour {success_count} élèves.'
    })
