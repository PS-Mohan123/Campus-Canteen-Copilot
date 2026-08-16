import os
import sys
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, HRFlowable, KeepTogether
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY, TA_RIGHT
from reportlab.pdfgen import canvas


class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically compute total pages and render custom headers/footers.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        self.setFont("Helvetica", 9)
        self.setFillColor(colors.HexColor("#4A5568"))

        # Header (on page 2 and onwards)
        if self._pageNumber > 1:
            self.drawString(54, 750, "Campus Canteen Copilot — Executive Manager & Technical Report")
            self.setStrokeColor(colors.HexColor("#CBD5E0"))
            self.setLineWidth(0.5)
            self.line(54, 742, 558, 742)

        # Footer (all pages)
        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.5)
        self.line(54, 45, 558, 45)
        
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(558, 30, page_str)
        self.drawString(54, 30, "Confidential — Executive Briefing & Technical Workflow Document")
        self.restoreState()


def create_pdf(filename="Campus_Canteen_Copilot_Executive_Manager_Report.pdf"):
    """
    Generates a professional Executive Manager & Technical Architecture Report PDF.
    """
    doc = SimpleDocTemplate(
        filename,
        pagesize=letter,
        leftMargin=54,
        rightMargin=54,
        topMargin=54,
        bottomMargin=54
    )

    styles = getSampleStyleSheet()

    # Color Palette
    PRIMARY = colors.HexColor("#1E3A8A")   # Deep Navy Blue
    SECONDARY = colors.HexColor("#0D9488") # Teal
    DARK_TEXT = colors.HexColor("#1F2937") # Charcoal
    LIGHT_BG = colors.HexColor("#F8FAFC")  # Off-White
    BORDER_COLOR = colors.HexColor("#E2E8F0")

    # Typography Styles
    title_style = ParagraphStyle(
        'DocTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=22,
        leading=26,
        textColor=PRIMARY,
        spaceAfter=4
    )

    subtitle_style = ParagraphStyle(
        'DocSubTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=11,
        leading=15,
        textColor=SECONDARY,
        spaceAfter=12
    )

    h1_style = ParagraphStyle(
        'SectionH1',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=13,
        leading=17,
        textColor=PRIMARY,
        spaceBefore=12,
        spaceAfter=6,
        keepWithNext=True
    )

    h2_style = ParagraphStyle(
        'SectionH2',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=10,
        leading=14,
        textColor=SECONDARY,
        spaceBefore=8,
        spaceAfter=4,
        keepWithNext=True
    )

    body_style = ParagraphStyle(
        'BodyDark',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=9,
        leading=13,
        textColor=DARK_TEXT,
        spaceAfter=5
    )

    bullet_style = ParagraphStyle(
        'BulletText',
        parent=body_style,
        leftIndent=12,
        firstLineIndent=-8,
        spaceAfter=3
    )

    story = []

    # Title Banner
    story.append(Paragraph("Campus Canteen Copilot", title_style))
    story.append(Paragraph("Executive Manager Report: End-to-End System Workflow & Technical Architecture", subtitle_style))
    story.append(HRFlowable(width="100%", thickness=2, color=PRIMARY, spaceBefore=0, spaceAfter=10))

    # Executive Summary Card Table
    summary_data = [
        [
            Paragraph("<b>Target Audience:</b> Management / Leadership", body_style),
            Paragraph("<b>Deployment Model:</b> 100% On-Premise / Local", body_style)
        ],
        [
            Paragraph("<b>Core Capability:</b> Context-Aware Food Copilot", body_style),
            Paragraph("<b>API Operating Cost:</b> $0.00 / month", body_style)
        ],
        [
            Paragraph("<b>LLM Engine:</b> Google Gemma 3 1B (Ollama)", body_style),
            Paragraph("<b>Vector Store:</b> ChromaDB (Cosine Space)", body_style)
        ]
    ]
    meta_table = Table(summary_data, colWidths=[250, 250])
    meta_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), LIGHT_BG),
        ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 8),
        ('RIGHTPADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 8))

    # Section 1: Executive Value Proposition
    story.append(Paragraph("1. Executive Summary & Strategic Value Proposition", h1_style))
    story.append(Paragraph(
        "<b>Campus Canteen Copilot</b> transforms static canteen menus into an interactive, natural-language AI assistant. "
        "It enables students and campus personnel to make informed dining decisions tailored to budget limits, dietary preferences (veg/non-veg), nutritional targets (protein/calories), spice tolerance, and time constraints.",
        body_style
    ))

    # Key Managerial ROI Points
    story.append(Paragraph("<b>Key Strategic Advantages for Management:</b>", h2_style))
    roi_points = [
        "<b>$0.00 Operational API Fees:</b> Runs completely offline via local Ollama models. Eliminates monthly cloud API subscription fees (OpenAI/Anthropic).",
        "<b>100% Data Privacy & Security:</b> University menu data and student chat queries remain strictly on internal hardware without leaking to cloud endpoints.",
        "<b>Zero AI Hallucinations:</b> Uses a <b>Hybrid RAG Engine</b> that guarantees the LLM strictly recommends real canteen items at verified menu prices.",
        "<b>Sub-2-Second Response Latency:</b> Operates lightweight models (&lt; 1 GB VRAM/RAM) to deliver instant interactive recommendations."
    ]
    for pt in roi_points:
        story.append(Paragraph(f"• {pt}", bullet_style))

    story.append(Spacer(1, 6))

    # Section 2: Managerial System Workflow
    story.append(Paragraph("2. End-to-End Managerial Workflow & Data Pipeline", h1_style))
    story.append(Paragraph("The system operates in a streamlined 4-stage pipeline:", body_style))

    wf_steps = [
        "<b>Stage 1: Multi-Source Data Ingestion (ingest.py):</b> Reads <code>menu.json</code> and parses documents (PDFs, DOCX, TXT) from the <code>uploads/</code> directory into 800-character chunks with 100-character overlap.",
        "<b>Stage 2: Dense Vector Indexing (ChromaDB):</b> Converts chunks into 768-dimensional dense vector embeddings using Google's <code>embeddinggemma</code> model and persists vector indices locally in <code>./chroma_db</code>.",
        "<b>Stage 3: Hybrid Search & Rule Filtering (rag.py):</b> When a query arrives (e.g. <i>'Spicy veg snack under ₹50'</i>), candidate vectors are retrieved and passed through strict Python rules (regex budget limits & boolean diet checks).",
        "<b>Stage 4: Grounded AI Generation & Verification (app.py):</b> Passes verified context to <code>gemma3:1b</code> for recommendation text generation, displaying live similarity score badges on the Streamlit web UI."
    ]
    for pt in wf_steps:
        story.append(Paragraph(f"1. {pt}" if pt.startswith("<b>Stage 1") else f"2. {pt}" if pt.startswith("<b>Stage 2") else f"3. {pt}" if pt.startswith("<b>Stage 3") else f"4. {pt}", bullet_style))

    story.append(Spacer(1, 6))

    # Section 3: Technical Component Matrix
    story.append(Paragraph("3. Technical Stack Matrix & Selection Rationale", h1_style))

    comp_headers = ["Layer", "Selected Model / Tech", "Primary Architectural & Managerial Rationale"]
    comp_data = [
        [Paragraph(f"<b>{h}</b>", ParagraphStyle('TH', parent=body_style, fontName='Helvetica-Bold', textColor=PRIMARY)) for h in comp_headers],
        [
            Paragraph("<b>LLM Generator</b>", body_style),
            Paragraph("Google Gemma 3 1B", body_style),
            Paragraph("Requires &lt;1GB RAM, sub-second execution, 256K token vocabulary, strict negative prompt compliance.", body_style)
        ],
        [
            Paragraph("<b>Embedding Model</b>", body_style),
            Paragraph("EmbeddingGemma (768d)", body_style),
            Paragraph("Shared Gemma tokenizer architecture ensures high semantic alignment between search vectors and LLM reasoning.", body_style)
        ],
        [
            Paragraph("<b>Vector Store</b>", body_style),
            Paragraph("ChromaDB", body_style),
            Paragraph("In-process vector database saving embeddings locally to disk in <code>./chroma_db</code> with zero cloud hosting cost.", body_style)
        ],
        [
            Paragraph("<b>Filtering Engine</b>", body_style),
            Paragraph("Hybrid Rule Engine", body_style),
            Paragraph("Combines cosine similarity search with exact Python filtering to prevent mathematical budget errors.", body_style)
        ],
        [
            Paragraph("<b>User Interface</b>", body_style),
            Paragraph("Streamlit Framework", body_style),
            Paragraph("Single-language Python web UI with an integrated RAG Inspector displaying raw vector similarity percentages.", body_style)
        ]
    ]

    comp_table = Table(comp_data, colWidths=[100, 130, 270])
    comp_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), LIGHT_BG),
        ('BOX', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('INNERGRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 4),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('LEFTPADDING', (0,0), (-1,-1), 6),
        ('RIGHTPADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
    ]))
    story.append(comp_table)

    doc.build(story, canvasmaker=NumberedCanvas)
    print(f"Manager Report PDF generated successfully: {filename}")


if __name__ == "__main__":
    create_pdf()
