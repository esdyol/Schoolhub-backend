"""
Service de generation de bulletins scolaires en PDF.
Utilise ReportLab pour generer un bulletin professionnel.
"""

import io
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT


TERM_LABELS = {
    'FIRST': '1er Trimestre',
    'SECOND': '2eme Trimestre',
    'THIRD': '3eme Trimestre',
}


def generate_bulletin_pdf(student, academic_year, term, grades_by_subject, school=None, rank=None, class_size=None):
    """
    Genere un bulletin PDF pour un eleve donne.

    Args:
        student: Instance Student
        academic_year: str, ex: "2025-2026"
        term: str, ex: "FIRST"
        grades_by_subject: list of dicts avec keys: subject_name, coefficient, marks, total_marks
        school: Instance School (optionnel)

    Returns:
        BytesIO buffer contenant le PDF
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # ── Styles personnalises ──
    title_style = ParagraphStyle(
        'BulletinTitle',
        parent=styles['Title'],
        fontSize=18,
        spaceAfter=6,
        textColor=colors.HexColor('#1e293b'),
        alignment=TA_CENTER,
    )
    subtitle_style = ParagraphStyle(
        'BulletinSubtitle',
        parent=styles['Normal'],
        fontSize=11,
        spaceAfter=4,
        textColor=colors.HexColor('#64748b'),
        alignment=TA_CENTER,
    )
    info_style = ParagraphStyle(
        'InfoStyle',
        parent=styles['Normal'],
        fontSize=10,
        spaceAfter=2,
        textColor=colors.HexColor('#334155'),
    )
    bold_info = ParagraphStyle(
        'BoldInfo',
        parent=info_style,
        fontSize=10,
        fontName='Helvetica-Bold',
    )

    # ── En-tete de l'ecole ──
    school_name = school.name if school else "SchoolHub"
    elements.append(Paragraph(school_name, title_style))
    if school and school.address:
        elements.append(Paragraph(school.address, subtitle_style))
    if school and school.phone:
        elements.append(Paragraph(f"Tel: {school.phone}", subtitle_style))
    elements.append(Spacer(1, 8 * mm))

    # ── Titre du bulletin ──
    term_label = TERM_LABELS.get(term, term)
    elements.append(Paragraph(
        f"BULLETIN DE NOTES - {term_label}",
        ParagraphStyle(
            'MainTitle',
            parent=styles['Title'],
            fontSize=14,
            textColor=colors.HexColor('#1e40af'),
            alignment=TA_CENTER,
            spaceAfter=4,
        )
    ))
    elements.append(Paragraph(
        f"Annee scolaire : {academic_year}",
        subtitle_style
    ))
    elements.append(Spacer(1, 6 * mm))

    # ── Infos de l'eleve ──
    full_name = student.user.get_full_name() or student.user.username
    classe_name = student.classe_actuelle.name if student.classe_actuelle else "N/A"

    info_data = [
        [Paragraph(f"<b>Nom complet :</b> {full_name}", info_style),
         Paragraph(f"<b>Matricule :</b> {student.matricule}", info_style)],
        [Paragraph(f"<b>Classe :</b> {classe_name}", info_style),
         Paragraph(f"<b>Date :</b> {datetime.now().strftime('%d/%m/%Y')}", info_style)],
    ]
    
    if rank and class_size:
        suffix = "er" if rank == 1 else "eme"
        info_data.append([
            Paragraph(f"<b>Rang :</b> {rank}<sup>{suffix}</sup> sur {class_size} eleves", info_style),
            Paragraph(f"", info_style)
        ])
    info_table = Table(info_data, colWidths=[9 * cm, 9 * cm])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f1f5f9')),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
        ('RIGHTPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(info_table)
    elements.append(Spacer(1, 8 * mm))

    # ── Tableau des notes ──
    header = ['Matiere', 'Coeff', 'Interrogations', 'M. Int', 'Devoirs', 'M. Dev', 'Moy /20', 'Appreciation']
    table_data = [header]

    total_weighted = 0
    total_coeff = 0

    for entry in grades_by_subject:
        subject_name = entry['subject_name']
        coefficient = entry.get('coefficient', 1)
        
        ints = entry.get('interrogations', [])
        devs = entry.get('devoirs', [])
        moy_int = entry.get('moy_int')
        moy_dev = entry.get('moy_dev')
        marks = entry.get('marks', 0)

        total_weighted += marks * coefficient
        total_coeff += coefficient

        # Appreciation
        if marks >= 16:
            appreciation = "Tres bien"
        elif marks >= 14:
            appreciation = "Bien"
        elif marks >= 12:
            appreciation = "Assez bien"
        elif marks >= 10:
            appreciation = "Passable"
        elif marks >= 8:
            appreciation = "Insuffisant"
        else:
            appreciation = "Tres insuffisant"

        str_ints = ", ".join([f"{n:.2f}" for n in ints]) if ints else "-"
        str_devs = ", ".join([f"{n:.2f}" for n in devs]) if devs else "-"
        str_moy_int = f"{moy_int:.2f}" if moy_int is not None else "-"
        str_moy_dev = f"{moy_dev:.2f}" if moy_dev is not None else "-"

        table_data.append([
            subject_name,
            str(coefficient),
            str_ints,
            str_moy_int,
            str_devs,
            str_moy_dev,
            f"{marks:.2f}",
            appreciation,
        ])

    # Ligne de moyenne generale
    moyenne = round(total_weighted / total_coeff, 2) if total_coeff > 0 else 0
    table_data.append([
        'MOYENNE GENERALE', str(total_coeff), '', '', '', '', f"{moyenne:.2f}", ''
    ])

    col_widths = [4.5 * cm, 1 * cm, 3.5 * cm, 1.5 * cm, 2.5 * cm, 1.5 * cm, 1.5 * cm, 2 * cm]
    grades_table = Table(table_data, colWidths=col_widths)

    table_style = TableStyle([
        # En-tete
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#1e40af')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, 0), 'CENTER'),

        # Corps
        ('FONTNAME', (0, 1), (-1, -2), 'Helvetica'),
        ('FONTSIZE', (0, 1), (-1, -2), 9),
        ('ALIGN', (1, 1), (-1, -1), 'CENTER'),
        ('ALIGN', (0, 1), (0, -1), 'LEFT'),

        # Derniere ligne (moyenne)
        ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f0f9ff')),
        ('FONTNAME', (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, -1), (-1, -1), 10),
        ('TEXTCOLOR', (0, -1), (-1, -1), colors.HexColor('#1e40af')),

        # Bordures
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#1e40af')),
        ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cbd5e1')),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 6),
        ('RIGHTPADDING', (0, 0), (-1, -1), 6),
    ])

    # Alterner les couleurs des lignes
    for i in range(1, len(table_data) - 1):
        if i % 2 == 0:
            table_style.add('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f8fafc'))

    grades_table.setStyle(table_style)
    elements.append(grades_table)
    elements.append(Spacer(1, 10 * mm))

    # ── Decision du conseil ──
    if moyenne >= 14:
        decision = "Felicitations du conseil de classe"
    elif moyenne >= 12:
        decision = "Tableau d'honneur"
    elif moyenne >= 10:
        decision = "Encouragements"
    else:
        decision = "Avertissement de travail"

    decision_data = [
        [Paragraph(f"<b>Moyenne generale :</b> {moyenne:.2f} / 20", bold_info),
         Paragraph(f"<b>Decision :</b> {decision}", bold_info)],
    ]
    decision_table = Table(decision_data, colWidths=[9 * cm, 9 * cm])
    decision_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#ecfdf5') if moyenne >= 10 else colors.HexColor('#fef2f2')),
        ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#10b981') if moyenne >= 10 else colors.HexColor('#ef4444')),
        ('TOPPADDING', (0, 0), (-1, -1), 8),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    elements.append(decision_table)
    elements.append(Spacer(1, 10 * mm))

    # ── Assiduite / Absences ──
    assiduite_data = [
        [
            Paragraph("<b>DISCIPLINE & ASSIDUITE</b>", bold_info),
            Paragraph("<b>Absences non justifiees :</b> 0 h", info_style),
            Paragraph("<b>Retards :</b> 0", info_style),
            Paragraph("<b>Avertissements :</b> Aucun", info_style)
        ]
    ]
    assiduite_table = Table(assiduite_data, colWidths=[5*cm, 5*cm, 3*cm, 5*cm])
    assiduite_table.setStyle(TableStyle([
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#94a3b8')),
        ('BACKGROUND', (0, 0), (0, 0), colors.HexColor('#f1f5f9')),
        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('LEFTPADDING', (0, 0), (-1, -1), 8),
    ]))
    elements.append(assiduite_table)
    elements.append(Spacer(1, 15 * mm))

    # ── Zone de signature ──
    sig_data = [
        [Paragraph("<b>Signature du Directeur</b>", info_style),
         Paragraph("<b>Signature du Parent</b>", info_style)],
        ['', ''],
    ]
    sig_table = Table(sig_data, colWidths=[9 * cm, 9 * cm], rowHeights=[None, 2.5 * cm])
    sig_table.setStyle(TableStyle([
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('BOX', (0, 0), (-1, -1), 0.5, colors.HexColor('#e2e8f0')),
        ('INNERGRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#e2e8f0')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
    ]))
    elements.append(sig_table)

    # ── Pied de page ──
    elements.append(Spacer(1, 5 * mm))
    elements.append(Paragraph(
        f"Document genere le {datetime.now().strftime('%d/%m/%Y a %H:%M')} - {school_name}",
        ParagraphStyle('Footer', parent=styles['Normal'], fontSize=7,
                        textColor=colors.HexColor('#94a3b8'), alignment=TA_CENTER)
    ))

    doc.build(elements)
    buffer.seek(0)
    return buffer
