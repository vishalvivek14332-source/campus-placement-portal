"""
Dynamic PDF Offer Letter Generator using ReportLab.
"""

import io
from datetime import datetime, timezone
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def generate_offer_letter_pdf(application, student, job, company, student_user=None) -> bytes:
    """
    Generate an official PDF Offer Letter for a candidate application in SELECTED status.
    Returns bytes of the generated PDF file.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    
    # Custom styles
    header_style = ParagraphStyle(
        "HeaderTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1E3A8A"), # Navy blue
        alignment=1, # Center
    )

    subtitle_style = ParagraphStyle(
        "HeaderSub",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#4B5563"),
        alignment=1,
    )

    doc_title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#111827"),
        spaceAfter=15,
        alignment=0,
    )

    body_style = ParagraphStyle(
        "OfferBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=10.5,
        leading=15,
        textColor=colors.HexColor("#374151"),
        spaceAfter=10,
    )

    bold_body_style = ParagraphStyle(
        "OfferBodyBold",
        parent=body_style,
        fontName="Helvetica-Bold",
    )

    story = []

    # 1. Official Header
    story.append(Paragraph("UNIVERSITY CAMPUS PLACEMENT CELL", header_style))
    story.append(Paragraph("Official Offer of Employment & Placement Confirmation", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=2, color=colors.HexColor("#2563EB"), spaceAfter=15))

    # 2. Reference & Date Metadata
    issue_date = datetime.now(timezone.utc).strftime("%B %d, %Y")
    app_id = getattr(application, "id", "N/A")
    student_name = str(f"{getattr(student_user, 'first_name', '') or ''} {getattr(student_user, 'last_name', '') or ''}".strip() or "Candidate")
    roll_number = str(getattr(student, "roll_number", "N/A") or "N/A")
    department = str(getattr(student, "department", "N/A") or "N/A")
    degree = str(getattr(student, "degree", "N/A") or "N/A")
    company_name = str(getattr(company, "name", "Company Partner") or "Company Partner")
    job_title = str(getattr(job, "title", "Position") or "Position")
    ctc = str(getattr(job, "package_ctc", None) or getattr(job, "salary", None) or "As per company policy")
    location = str(getattr(job, "location", None) or "As designated")

    meta_data = [
        [Paragraph("<b>Date:</b> " + issue_date, body_style), Paragraph(f"<b>Ref ID:</b> CPP-OFFER-{app_id:05d}", body_style)],
    ]
    meta_table = Table(meta_data, colWidths=[3.25 * inch, 3.25 * inch])
    meta_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(meta_table)
    story.append(Spacer(1, 15))

    # 3. Recipient Greeting
    story.append(Paragraph(f"<b>Dear {student_name},</b>", doc_title_style))
    story.append(
        Paragraph(
            f"We are pleased to formally confirm your selection for employment with <b>{company_name}</b> "
            f"through the University Campus Placement Drive. On behalf of <b>{company_name}</b> and the Campus "
            f"Placement Cell, congratulations on your achievement!",
            body_style,
        )
    )
    story.append(Spacer(1, 10))

    # 4. Key Offer Details Box Table
    details_data = [
        [Paragraph("Candidate Name:", bold_body_style), Paragraph(student_name, body_style)],
        [Paragraph("Roll Number:", bold_body_style), Paragraph(roll_number, body_style)],
        [Paragraph("Department & Degree:", bold_body_style), Paragraph(f"{department} ({degree})", body_style)],
        [Paragraph("Recruiting Organization:", bold_body_style), Paragraph(company_name, body_style)],
        [Paragraph("Designation / Role:", bold_body_style), Paragraph(job_title, body_style)],
        [Paragraph("Offered Compensation (CTC):", bold_body_style), Paragraph(str(ctc), body_style)],
        [Paragraph("Work Location:", bold_body_style), Paragraph(location, body_style)],
    ]

    details_table = Table(details_data, colWidths=[2.2 * inch, 4.3 * inch])
    details_table.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F9FAFB")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#E5E7EB")),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#F3F4F6")),
            ("PADDING", (0, 0), (-1, -1), 6),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ])
    )
    story.append(details_table)
    story.append(Spacer(1, 15))

    # 5. Terms & Next Steps
    story.append(Paragraph("<b>Terms & Onboarding Instructions:</b>", bold_body_style))
    story.append(
        Paragraph(
            "1. This offer is subject to maintaining academic eligibility criteria and successful verification of credentials.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            f"2. Formal joining documents, detailed salary breakdown, and onboarding instructions will be transmitted directly by the HR department of <b>{company_name}</b>.",
            body_style,
        )
    )
    story.append(
        Paragraph(
            "3. Please accept this offer confirmation within the Campus Placement Portal dashboard within 7 calendar days.",
            body_style,
        )
    )
    story.append(Spacer(1, 25))

    # 6. Signatures Block
    sig_data = [
        [
            Paragraph("____________________________<br/><b>Placement Officer</b><br/>Campus Placement Cell", body_style),
            Paragraph(f"____________________________<br/><b>Authorized HR Officer</b><br/>{company_name}", body_style),
        ]
    ]
    sig_table = Table(sig_data, colWidths=[3.25 * inch, 3.25 * inch])
    sig_table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story.append(sig_table)
    story.append(Spacer(1, 30))

    # 7. Verification Seal Footer
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#9CA3AF"), spaceAfter=8))
    footer_style = ParagraphStyle(
        "FooterNote",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#6B7280"),
        alignment=1,
    )
    story.append(
        Paragraph(
            "This is a digitally generated document issued by the Campus Placement Portal System. "
            "Verification Code: CPP-VERIFY-" + str(app_id) + "-CONFIRMED",
            footer_style,
        )
    )

    doc.build(story)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
