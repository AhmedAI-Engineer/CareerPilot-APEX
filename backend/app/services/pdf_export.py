from __future__ import annotations
import io
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer
from ..models import CandidateProfile, PDFTemplateStyle, TailoredCV


def _esc(text: str) -> str:
    return (text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def render_tailored_cv_pdf(
    profile: CandidateProfile,
    tailored: TailoredCV,
    template: PDFTemplateStyle = "modern",
) -> bytes:
    """
    Renders 100% Single-Column ATS-Compliant PDF Resume in 3 Recruiter-Approved Styles:
      - 'modern': Executive Indigo/Slate Modern (Default)
      - 'tech': Silicon Valley Clean Emerald/Mono-Accented Tech
      - 'harvard': Classic Harvard / Wall Street Serif Academic
    """
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=LETTER,
        leftMargin=0.60 * inch,
        rightMargin=0.60 * inch,
        topMargin=0.52 * inch,
        bottomMargin=0.52 * inch,
        title=f"{profile.full_name} - {tailored.job_title}",
    )
    styles = getSampleStyleSheet()

    if template == "harvard":
        font_main = "Times-Roman"
        font_bold = "Times-Bold"
        primary = colors.HexColor("#111827")
        accent = colors.HexColor("#111827")
        muted = colors.HexColor("#374151")
        rule_color = colors.HexColor("#111827")
        header_align = TA_CENTER
    elif template == "tech":
        font_main = "Helvetica"
        font_bold = "Helvetica-Bold"
        primary = colors.HexColor("#090D16")
        accent = colors.HexColor("#059669")
        muted = colors.HexColor("#475569")
        rule_color = colors.HexColor("#10B981")
        header_align = TA_LEFT
    else:
        font_main = "Helvetica"
        font_bold = "Helvetica-Bold"
        primary = colors.HexColor("#0F172A")
        accent = colors.HexColor("#4F46E5")
        muted = colors.HexColor("#475569")
        rule_color = colors.HexColor("#CBD5E1")
        header_align = TA_LEFT

    name_style = ParagraphStyle(
        "Name",
        parent=styles["Heading1"],
        fontName=font_bold,
        fontSize=19 if template != "harvard" else 18,
        textColor=primary,
        alignment=header_align,
        spaceAfter=3,
    )
    sub_style = ParagraphStyle(
        "Sub",
        parent=styles["Normal"],
        fontName=font_main,
        fontSize=9.5,
        textColor=muted,
        alignment=header_align,
        spaceAfter=5,
    )
    sec_style = ParagraphStyle(
        "Sec",
        parent=styles["Heading2"],
        fontName=font_bold,
        fontSize=10.5,
        textColor=accent,
        spaceBefore=9,
        spaceAfter=3,
    )
    role_style = ParagraphStyle(
        "Role",
        parent=styles["Normal"],
        fontName=font_bold,
        fontSize=10,
        textColor=primary,
        spaceBefore=4,
        spaceAfter=2,
    )
    body_style = ParagraphStyle(
        "Body",
        parent=styles["Normal"],
        fontName=font_main,
        fontSize=9.5,
        leading=13.4,
        textColor=primary,
        spaceAfter=3,
    )
    bullet_style = ParagraphStyle(
        "Bullet",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-8,
        spaceAfter=2.2,
    )

    story = [Paragraph(_esc(profile.full_name), name_style)]
    contact_bits = [b for b in [profile.headline or tailored.job_title, profile.location, profile.email, profile.phone] if b]
    story.append(Paragraph("  •  ".join(_esc(b) for b in contact_bits), sub_style))
    if profile.links:
        story.append(Paragraph("  |  ".join(_esc(l) for l in profile.links[:3]), sub_style))
    story.append(HRFlowable(width="100%", thickness=1.1 if template == "harvard" else 0.9, color=rule_color, spaceAfter=6))

    story.append(Paragraph("PROFESSIONAL SUMMARY", sec_style))
    story.append(Paragraph(_esc(tailored.summary), body_style))

    skills = tailored.highlighted_skills or profile.skills
    if skills:
        story.append(Paragraph("CORE COMPETENCIES & TECHNICAL SKILLS", sec_style))
        if template == "harvard":
            story.append(HRFlowable(width="100%", thickness=0.4, color=rule_color, spaceAfter=3))
        story.append(Paragraph(_esc(" • ".join(skills[:24])), body_style))

    exp_list = tailored.tailored_experience or profile.experience
    if exp_list:
        story.append(Paragraph("PROFESSIONAL EXPERIENCE", sec_style))
        if template == "harvard":
            story.append(HRFlowable(width="100%", thickness=0.4, color=rule_color, spaceAfter=3))
        for item in exp_list:
            header = f"{_esc(item.role)}"
            if item.company:
                header += f" — {_esc(item.company)}"
            if item.duration:
                header += f"  <font color='#64748B'>({_esc(item.duration)})</font>"
            story.append(Paragraph(header, role_style))
            for hl in item.highlights[:6]:
                story.append(Paragraph(f"• {_esc(hl)}", bullet_style))

    if profile.projects:
        story.append(Paragraph("KEY PROJECTS & ENGINEERING INITIATIVES", sec_style))
        for proj in profile.projects[:4]:
            story.append(Paragraph(f"• {_esc(proj)}", bullet_style))

    if profile.education:
        story.append(Paragraph("EDUCATION", sec_style))
        for edu in profile.education:
            line = " — ".join(x for x in [edu.degree, edu.institution, edu.year] if x)
            story.append(Paragraph(_esc(line), body_style))

    if profile.certifications:
        story.append(Paragraph("CERTIFICATIONS & LICENSES", sec_style))
        story.append(Paragraph(_esc(" • ".join(profile.certifications)), body_style))

    story.append(Spacer(1, 6))
    doc.build(story)
    return buf.getvalue()
