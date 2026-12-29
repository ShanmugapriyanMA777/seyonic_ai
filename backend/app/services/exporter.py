"""Approval package exporters (JSON, Markdown, and ReportLab PDF)."""

import io
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer
from app.models import ApprovalPackage
from app.security.redactor import redact_text


def render_package_pdf(pkg: ApprovalPackage) -> bytes:
    """Render a clean, secret-redacted PDF summary of an ApprovalPackage."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title=f"Seyonic AI Approval Package {pkg.id}")
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SeyonicTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=10,
    )
    meta_style = ParagraphStyle(
        "SeyonicMeta",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#475569"),
        spaceAfter=8,
    )
    body_style = ParagraphStyle(
        "SeyonicBody",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#0F172A"),
        spaceAfter=6,
    )

    story = [
        Paragraph(f"Seyonic AI — Approval Package {pkg.id}", title_style),
        Paragraph(
            f"<b>Status:</b> {pkg.status} &nbsp;&nbsp; | &nbsp;&nbsp; "
            f"<b>Incident ID:</b> {pkg.incident_id} &nbsp;&nbsp; | &nbsp;&nbsp; "
            f"<b>Execution Permitted:</b> FALSE &nbsp;&nbsp; | &nbsp;&nbsp; "
            f"<b>Synthetic Data:</b> {'YES' if pkg.is_synthetic else 'NO'}",
            meta_style,
        ),
        Paragraph(f"<i>{redact_text(pkg.disclaimer)}</i>", meta_style),
        Spacer(1, 10),
    ]

    for line in redact_text(pkg.package_markdown).splitlines():
        clean = line.strip()
        if not clean:
            story.append(Spacer(1, 6))
            continue
        safe_html = (
            clean.replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )
        if safe_html.startswith("# "):
            story.append(Paragraph(f"<b>{safe_html[2:]}</b>", styles["Heading2"]))
        elif safe_html.startswith("## "):
            story.append(Paragraph(f"<b>{safe_html[3:]}</b>", styles["Heading3"]))
        elif safe_html.startswith("### "):
            story.append(Paragraph(f"<b>{safe_html[4:]}</b>", styles["Heading4"]))
        else:
            story.append(Paragraph(safe_html, body_style))

    doc.build(story)
    return buffer.getvalue()
