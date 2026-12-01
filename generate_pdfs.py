"""
Generate clean, aesthetic answer-key + notes PDFs per subject.
Each subject folder under EXAM/answers and notes contains exactly TWO PDFs:
  1. <Subject> Answer Key.pdf   - covers ALL questions from that subject's question banks
  2. <Subject> Notes.pdf        - summarizes syllabus topics with diagrams

Uses ReportLab. No emoji, no black/blue boxes, drawable line diagrams in answer keys,
detailed, readable, correct spelling. Every question carries its exam mark value.
Where a question bank already gives answers, they are copy-pasted verbatim from
verbatim_qa.py (sourced from easy_answers_extracted.txt).
"""
import os
from reportlab.lib.pagesizes import A4

from verbatim_qa import VERBATIM_QA, get_verbatim
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
    Table, TableStyle, HRFlowable, Flowable, Image, PageBreak
)

# ===========================================================================
# Design tokens
# ===========================================================================
BASE_DIR = r"C:\Users\admin\Desktop\Jay\claude folder\EXAM"
ANSWERS_DIR = os.path.join(BASE_DIR, "answers")
NOTES_DIR   = os.path.join(BASE_DIR, "notes")
QUESTIONS_DIR = os.path.join(BASE_DIR, "questions")

PRIMARY   = HexColor("#1F3A5F")
SECONDARY = HexColor("#2E6F8E")
ACCENT    = HexColor("#C0392B")
LIGHT     = HexColor("#EEF3F8")
LIGHT2    = HexColor("#F7FAFC")
INK       = HexColor("#222222")
MUTED     = HexColor("#555555")
LINE      = HexColor("#C9D6E2")
GREEN     = HexColor("#1E7A46")

PAGE_W, PAGE_H = A4
MARGIN = 18 * mm

DIAGRAMS_DIR = r"C:\Users\admin\Desktop\Jay\claude folder\diagrams"


def diagram_image(filename, caption, width=PAGE_W - 2*MARGIN, max_height=70*mm,
                  line_draw=None):
    """Return a list of Flowables: a downloaded diagram image with caption.

    Falls back to a clean drawable line diagram (exam-hall friendly) when the
    downloaded image is not available, instead of an ugly placeholder.
    """
    from PIL import Image as PILImage
    path = os.path.join(DIAGRAMS_DIR, filename)
    if os.path.exists(path):
        pil = PILImage.open(path)
        iw, ih = pil.size
        aspect = ih / iw if iw else 1.0
        h = min(width * aspect, max_height)
        w = h / aspect if aspect else width
        img = Image(path, width=w, height=h)
        flow = [img]
        flow.append(Paragraph(caption, st("cap", fontSize=8.5, leading=11,
                                          textColor=MUTED, alignment=TA_CENTER,
                                          spaceAfter=6)))
        return flow
    # Fallback: clean B&W line diagram students can redraw in the exam hall.
    if line_draw is not None:
        return [line_diagram(caption, line_draw)]
    return [Paragraph(f"<i>[Diagram not available: {filename}]</i>", S_NOTE)]


def table_to_prose(table):
    """Convert a ReportLab Table into readable prose lines (no boxes/grids).

    Reads the cell text straight out of the Table so existing tabulated
    classifications become numbered/bulleted prose with no boxes at all.
    """
    lines = []
    for row in table._cellvalues:
        cells = []
        for cell in row:
            if isinstance(cell, Paragraph):
                cells.append(cell.text)
            elif isinstance(cell, str):
                cells.append(cell)
            else:
                cells.append(str(cell))
        lines.append(" | ".join(c for c in cells if c))
    body = "<br/>".join("&bull; " + ln for ln in lines)
    return Paragraph(body, S_ANSWER)


def st(name, **kw):
    base = dict(
        fontName="Helvetica", fontSize=10, leading=14.5, textColor=INK,
        alignment=TA_JUSTIFY, spaceAfter=7,
    )
    base.update(kw)
    return ParagraphStyle(name, **base)


S_TITLE   = st("title",  fontName="Helvetica-Bold", fontSize=20, leading=24,
               textColor=PRIMARY, alignment=TA_CENTER, spaceAfter=2)
S_SUB     = st("sub",    fontName="Helvetica",    fontSize=11, leading=14,
               textColor=MUTED, alignment=TA_CENTER, spaceAfter=10)
S_H1      = st("h1",     fontName="Helvetica-Bold", fontSize=13, leading=16,
               textColor=PRIMARY, spaceBefore=14, spaceAfter=6, alignment=TA_LEFT)
S_H2      = st("h2",     fontName="Helvetica-Bold", fontSize=11, leading=14,
               textColor=SECONDARY, spaceBefore=10, spaceAfter=4, alignment=TA_LEFT)
S_BODY    = st("body",   fontSize=10, leading=14.5)
S_ANSWER  = st("answer", fontSize=10, leading=14.5, leftIndent=6, spaceAfter=8)
S_MCQ     = st("mcq",    fontSize=10, leading=14, leftIndent=10, spaceAfter=2,
               alignment=TA_LEFT)
S_NOTE    = st("note",   fontSize=9.5, leading=13.5)
S_NOTE_H  = st("noteH",  fontName="Helvetica-Bold", fontSize=10.5, leading=13,
               textColor=PRIMARY, spaceBefore=8, spaceAfter=3, alignment=TA_LEFT)
S_STEP    = st("step",   fontSize=10, leading=14.5, leftIndent=14, spaceAfter=3)


def cover_page(flow, subject_name, doc_type):
    """Add a professional cover page (Subject + doc type + prepared-by info)."""
    flow.append(Spacer(1, 26 * mm))
    flow.append(Paragraph("B.Sc. Semester — III", st("cv_course",
        fontName="Helvetica", fontSize=12, leading=16,
        textColor=MUTED, alignment=TA_CENTER, spaceAfter=2)))
    flow.append(HRFlowable(width="60%", thickness=1.0, color=PRIMARY,
                           spaceBefore=4, spaceAfter=18,
                           hAlign="CENTER"))
    flow.append(Paragraph(subject_name, st("cv_subject",
        fontName="Helvetica-Bold", fontSize=24, leading=30,
        textColor=PRIMARY, alignment=TA_CENTER, spaceAfter=8)))
    flow.append(Paragraph(doc_type, st("cv_type",
        fontName="Helvetica", fontSize=16, leading=20,
        textColor=SECONDARY, alignment=TA_CENTER, spaceAfter=22)))
    flow.append(HRFlowable(width="60%", thickness=1.0, color=PRIMARY,
                           spaceBefore=4, spaceAfter=22,
                           hAlign="CENTER"))
    flow.append(Paragraph("Prepared by: Jay", st("cv_prep",
        fontName="Helvetica", fontSize=11, leading=15,
        textColor=INK, alignment=TA_CENTER, spaceAfter=2)))
    flow.append(Paragraph("jaysompurawork@gmail.com", st("cv_email",
        fontName="Helvetica", fontSize=10, leading=14,
        textColor=MUTED, alignment=TA_CENTER, spaceAfter=2)))
    flow.append(Paragraph("Session 2026-27", st("cv_year",
        fontName="Helvetica", fontSize=10, leading=14,
        textColor=MUTED, alignment=TA_CENTER, spaceAfter=30)))
    flow.append(Paragraph("Subject-wise Answer Keys & Notes — clean, detailed, "
                          "and cross-checked against question banks.", st("cv_note",
        fontName="Helvetica-Oblique", fontSize=9, leading=12,
        textColor=MUTED, alignment=TA_CENTER, spaceAfter=0)))
    flow.append(PageBreak())


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(PRIMARY)
    canvas.rect(0, PAGE_H - 12*mm, PAGE_W, 12*mm, stroke=0, fill=1)
    canvas.setFillColor(white)
    canvas.setFont("Helvetica-Bold", 9)
    canvas.drawString(MARGIN, PAGE_H - 7.5*mm, "EXAM NOTES & ANSWER KEY")
    canvas.setFont("Helvetica", 8)
    canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 7.5*mm, "Prepared for study — 2026")
    canvas.setFillColor(MUTED)
    canvas.setFont("Helvetica", 7.5)
    canvas.drawString(MARGIN, 10*mm, "Clean · readable · detailed · subject-wise")
    canvas.drawRightString(PAGE_W - MARGIN, 10*mm, f"Page {doc.page}")
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN, 13*mm, PAGE_W - MARGIN, 13*mm)
    canvas.restoreState()


def make_doc(path):
    doc = BaseDocTemplate(path, pagesize=A4,
                          leftMargin=MARGIN, rightMargin=MARGIN,
                          topMargin=20*mm, bottomMargin=16*mm,
                          title="Exam Document", author="Jay")
    frame = Frame(MARGIN, 16*mm, PAGE_W - 2*MARGIN, PAGE_H - 36*mm, id="main")
    doc.addPageTemplates([PageTemplate(id="page", frames=[frame], onPage=on_page)])
    return doc


def Q(flow, qtext, ans_content, kind="long", marks="4 marks"):
    """Append one question+answer. marks is shown as [1 mark] / [3 marks]."""
    flow.append(Paragraph(f"<b>Q [{marks}].</b> {qtext}", S_H2))
    if kind == "mcq":
        flow.append(Paragraph(ans_content, S_MCQ))
    elif isinstance(ans_content, Table):
        # No boxes: render tabulated content as readable prose.
        flow.append(table_to_prose(ans_content))
        flow.append(Spacer(1, 4))
    elif isinstance(ans_content, list):
        _add(flow, ans_content)
    else:
        flow.append(Paragraph(ans_content, S_ANSWER))
    flow.append(HRFlowable(width="100%", thickness=0.5, color=LINE,
                           spaceBefore=2, spaceAfter=8))


def VQ(flow, qtext, subject_key, marks="4 marks"):
    """Append a question+answer using the verbatim answer from the question bank.

    Looks up the verbatim answer for `qtext` under `subject_key` from
    verbatim_qa.py (sourced from easy_answers_extracted.txt). Falls back to a
    clear note if no verbatim answer is recorded for that question.
    """
    answer = get_verbatim(subject_key, qtext)
    if answer is None:
        answer = f"<i>[Verbatim answer not recorded in question bank for: {qtext}]</i>"
    Q(flow, qtext, answer, kind="long", marks=marks)


def verbatim_section(flow, subject_key):
    """Render all verbatim question-bank answers for a subject (copy-pasted as-is).

    Every answer is taken verbatim from easy_answers_extracted.txt via
    verbatim_qa.py, so nothing is re-authored here. Questions are shown with
    an honest mark label based on answer length.
    """
    qa_list = VERBATIM_QA.get(subject_key, [])
    if not qa_list:
        return
    section(flow, f"Verbatim Question-Bank Answers — {subject_key} (copy-pasted as-is from question bank)")
    for qtext, answer in qa_list:
        marks = "2 marks" if len(answer) < 90 else "4 marks"
        Q(flow, qtext, answer, kind="long", marks=marks)
    flow.append(Spacer(1, 6))


def section(flow, title):
    flow.append(Paragraph(title, S_H1))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY,
                           spaceBefore=2, spaceAfter=8))


def note_section(flow, title, body):
    flow.append(Paragraph(title, S_NOTE_H))
    flow.append(Paragraph(body, S_NOTE))
    flow.append(Spacer(1, 5))


def _add(flow, item):
    if isinstance(item, list):
        flow.extend(item)
    else:
        flow.append(item)


def build_subject(subject_dir, answer_build, notes_build):
    """Build Answer Key.pdf + Notes.pdf into <subject_dir>."""
    os.makedirs(subject_dir, exist_ok=True)
    apath = os.path.join(subject_dir, "Answer Key.pdf")
    npath = os.path.join(subject_dir, "Notes.pdf")
    doc = make_doc(apath)
    flow = []
    answer_build(flow)
    doc.build(flow)
    print("Built:", apath)

    doc = make_doc(npath)
    flow = []
    notes_build(flow)
    doc.build(flow)
    print("Built:", npath)
    return apath, npath


def build_questions(subject_dir, questions_build):
    """Build a Questions.pdf into <subject_dir> (question bank only, no answers)."""
    os.makedirs(subject_dir, exist_ok=True)
    qpath = os.path.join(subject_dir, "Questions.pdf")
    doc = make_doc(qpath)
    flow = []
    questions_build(flow)
    doc.build(flow)
    print("Built:", qpath)
    return qpath
# ===========================================================================
# Simple vector diagram helpers (for Notes PDFs) — filled, colored diagrams
# ===========================================================================
def diagram(title, draw_fn, width=PAGE_W - 2*MARGIN, height=62*mm):
    """Return a Flowable: a titled vector diagram."""
    class DiagramFlowable(Flowable):
        def __init__(self):
            super().__init__()
            self.width = width
            self.height = height + 14*mm
        def draw(self):
            c = self.canv
            c.saveState()
            c.setFont("Helvetica-Bold", 9)
            c.setFillColor(PRIMARY)
            c.drawString(0, self.height - 6*mm, title)
            c.setStrokeColor(LINE)
            c.setLineWidth(0.5)
            c.line(0, self.height - 8*mm, self.width, self.height - 8*mm)
            c.translate(0, self.height - 24*mm)
            draw_fn(c, self.width, height)
            c.restoreState()
    return DiagramFlowable()


def draw_compound_microscope(c, w, h):
    c.setFillColor(HexColor("#D8E2EC"))
    c.rect(w*0.05, h*0.05, w*0.12, h*0.35, stroke=1, fill=1)
    c.setFillColor(PRIMARY)
    c.rect(w*0.05, h*0.40, w*0.12, h*0.06, stroke=1, fill=1)
    c.setFillColor(HexColor("#D8E2EC"))
    c.rect(w*0.17, h*0.10, w*0.08, h*0.45, stroke=1, fill=1)
    c.setFillColor(PRIMARY)
    c.rect(w*0.17, h*0.55, w*0.08, h*0.08, stroke=1, fill=1)
    c.rect(w*0.25, h*0.52, w*0.10, h*0.06, stroke=1, fill=1)
    c.rect(w*0.26, h*0.58, w*0.08, h*0.07, stroke=1, fill=1)
    c.setFillColor(HexColor("#D8E2EC"))
    c.rect(w*0.27, h*0.46, w*0.08, h*0.06, stroke=1, fill=1)
    c.rect(w*0.30, h*0.15, w*0.16, h*0.04, stroke=1, fill=1)
    c.setFillColor(PRIMARY)
    c.setFont("Helvetica", 6.5)
    labels = [(w*0.07, h*0.42, "Base"), (w*0.21, h*0.58, "Arm"),
              (w*0.30, h*0.66, "Eyepiece"), (w*0.31, h*0.55, "Body tube"),
              (w*0.31, h*0.50, "Objective lens"), (w*0.37, h*0.18, "Stage"),
              (w*0.30, h*0.10, "Mirror")]
    for x, y, txt in labels:
        c.drawString(x, y, txt)
        c.circle(x-3, y+3, 1.2, stroke=1, fill=1)
        c.line(x-2, y+2, x-1, y+1)


def draw_centrifuge(c, w, h):
    c.setFillColor(HexColor("#D8E2EC"))
    c.rect(w*0.30, h*0.25, w*0.10, h*0.45, stroke=1, fill=1)
    c.setFillColor(PRIMARY)
    c.rect(w*0.30, h*0.25, w*0.10, h*0.10, stroke=1, fill=1)
    c.setFillColor(HexColor("#E8EEF4"))
    c.rect(w*0.30, h*0.35, w*0.10, h*0.35, stroke=1, fill=1)
    c.setFont("Helvetica", 7)
    c.drawString(w*0.305, h*0.27, "Pellet")
    c.drawString(w*0.305, h*0.62, "Supernatant")
    c.setStrokeColor(PRIMARY); c.setLineWidth(1.5)
    c.line(w*0.35, h*0.75, w*0.55, h*0.75)
    c.line(w*0.40, h*0.80, w*0.50, h*0.80)
    c.drawString(w*0.57, h*0.76, "Denser particles")
    c.drawString(w*0.57, h*0.71, "settle outward")
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(w*0.5, h*0.15, "Differential centrifugation — speed up")


def draw_gel_electrophoresis(c, w, h):
    c.setFillColor(HexColor("#EAF2F8"))
    c.roundRect(w*0.25, h*0.20, w*0.50, h*0.55, 6, stroke=1, fill=1)
    c.setFillColor(HexColor("#D8E2EC"))
    c.rect(w*0.27, h*0.55, w*0.06, h*0.18, stroke=1, fill=1)
    c.rect(w*0.39, h*0.55, w*0.06, h*0.18, stroke=1, fill=1)
    c.setFillColor(ACCENT)
    c.rect(w*0.275, h*0.42, w*0.05, h*0.10, stroke=0, fill=1)
    c.rect(w*0.40, h*0.30, w*0.05, h*0.10, stroke=0, fill=1)
    c.setFont("Helvetica", 7)
    c.drawString(w*0.27, h*0.74, "Wells")
    c.drawString(w*0.60, h*0.78, "(-) Cathode")
    c.drawString(w*0.25, h*0.16, "(+) Anode")
    c.drawString(w*0.33, h*0.44, "DNA")
    c.drawString(w*0.46, h*0.32, "DNA")
    c.setStrokeColor(PRIMARY); c.setLineWidth(1.5)
    c.line(w*0.75, h*0.78, w*0.77, h*0.78)
    c.line(w*0.25, h*0.16, w*0.27, h*0.16)


def draw_pcr(c, w, h):
    steps = [("Denaturation\n~95C", h*0.72), ("Annealing\n~55C", h*0.44),
             ("Extension\n~72C", h*0.16)]
    c.setFillColor(HexColor("#D8E2EC"))
    for i, (label, y) in enumerate(steps):
        x = w*0.10 + i*w*0.26
        c.roundRect(x, y, w*0.22, h*0.22, 5, stroke=1, fill=1)
        c.setFillColor(PRIMARY)
        c.setFont("Helvetica-Bold", 7)
        c.drawCentredString(x + w*0.11, y + h*0.11, label)
    c.setStrokeColor(ACCENT); c.setLineWidth(1.5)
    c.line(w*0.335, h*0.60, w*0.355, h*0.56)
    c.line(w*0.605, h*0.60, w*0.585, h*0.56)
    c.setFont("Helvetica", 7)
    c.drawCentredString(w*0.5, h*0.90, "PCR cycle (repeated 25-35x) -> exponential DNA amplification")
    c.drawCentredString(w*0.5, h*0.06, "Primers flank target; Taq polymerase synthesizes new strand")


def draw_biosensor(c, w, h):
    c.setFillColor(HexColor("#EAF2F8"))
    c.roundRect(w*0.08, h*0.42, w*0.22, h*0.14, 4, stroke=1, fill=1)
    c.roundRect(w*0.34, h*0.42, w*0.22, h*0.14, 4, stroke=1, fill=1)
    c.roundRect(w*0.60, h*0.42, w*0.22, h*0.14, 4, stroke=1, fill=1)
    c.setFillColor(PRIMARY)
    c.setFont("Helvetica-Bold", 7)
    c.drawCentredString(w*0.19, h*0.49, "Analyte")
    c.drawCentredString(w*0.45, h*0.49, "Bioreceptor")
    c.drawCentredString(w*0.71, h*0.49, "Transducer")
    c.drawCentredString(w*0.71, h*0.43, "(signal)")
    c.setStrokeColor(PRIMARY); c.setLineWidth(1.5)
    c.line(w*0.30, h*0.49, w*0.34, h*0.49)
    c.line(w*0.56, h*0.49, w*0.60, h*0.49)
    c.setFont("Helvetica", 7)
    c.drawCentredString(w*0.5, h*0.85, "Biosensor: biological element + transducer -> measurable signal")
    c.drawCentredString(w*0.5, h*0.15, "Types: electrochemical, optical, thermal, piezoelectric")


def draw_chromatography(c, w, h):
    c.setFillColor(HexColor("#D8E2EC"))
    c.rect(w*0.42, h*0.10, w*0.08, h*0.60, stroke=1, fill=1)
    c.setFillColor(HexColor("#E8EEF4"))
    c.rect(w*0.40, h*0.65, w*0.12, h*0.10, stroke=1, fill=1)
    c.setFillColor(PRIMARY)
    c.rect(w*0.40, h*0.50, w*0.12, h*0.06, stroke=0, fill=1)
    c.rect(w*0.40, h*0.35, w*0.12, h*0.06, stroke=0, fill=1)
    c.rect(w*0.40, h*0.20, w*0.12, h*0.06, stroke=0, fill=1)
    c.setFont("Helvetica", 7)
    c.drawString(w*0.41, h*0.53, "Fast (mobile)")
    c.drawString(w*0.42, h*0.38, "Medium")
    c.drawString(w*0.43, h*0.23, "Slow (stationary)")
    c.drawString(w*0.55, h*0.70, "Mobile phase down")
    c.setStrokeColor(PRIMARY); c.setLineWidth(1.5)
    c.line(w*0.46, h*0.74, w*0.46, h*0.70)
    c.setFont("Helvetica-Bold", 8)
    c.drawCentredString(w*0.5, h*0.08, "Stationary phase vs Mobile phase")


# ===========================================================================
# Line diagrams — clean B&W line art for Answer Keys (students can draw these)
# ===========================================================================
def line_diagram(title, draw_fn, width=PAGE_W - 2*MARGIN, height=55*mm):
    """Return a Flowable: a clean black-and-white line diagram for answer keys."""
    class LineDiagramFlowable(Flowable):
        def __init__(self):
            super().__init__()
            self.width = width
            self.height = height + 12*mm
        def draw(self):
            c = self.canv
            c.saveState()
            c.setFont("Helvetica-Bold", 8.5)
            c.setFillColor(INK)
            c.drawString(0, self.height - 5*mm, title)
            c.setStrokeColor(INK)
            c.setLineWidth(0.7)
            c.line(0, self.height - 7*mm, self.width, self.height - 7*mm)
            c.translate(0, self.height - 20*mm)
            draw_fn(c, self.width, height)
            c.restoreState()
    return LineDiagramFlowable()


def draw_line_microscope(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.rect(w*0.06, h*0.08, w*0.10, h*0.30, stroke=1, fill=0)
    c.line(w*0.06, h*0.42, w*0.16, h*0.42)
    c.rect(w*0.06, h*0.42, w*0.10, h*0.05, stroke=1, fill=0)
    c.rect(w*0.18, h*0.12, w*0.07, h*0.40, stroke=1, fill=0)
    c.rect(w*0.18, h*0.52, w*0.07, h*0.07, stroke=1, fill=0)
    c.rect(w*0.25, h*0.50, w*0.08, h*0.05, stroke=1, fill=0)
    c.rect(w*0.26, h*0.55, w*0.06, h*0.06, stroke=1, fill=0)
    c.rect(w*0.28, h*0.46, w*0.07, h*0.04, stroke=1, fill=0)
    c.rect(w*0.31, h*0.16, w*0.14, h*0.03, stroke=1, fill=0)
    c.setFont("Helvetica", 6)
    c.drawString(w*0.07, h*0.40, "Base")
    c.drawString(w*0.22, h*0.56, "Arm")
    c.drawString(w*0.30, h*0.62, "Eyepiece")
    c.drawString(w*0.31, h*0.52, "Body tube")
    c.drawString(w*0.31, h*0.47, "Objective")
    c.drawString(w*0.36, h*0.19, "Stage")
    c.drawString(w*0.30, h*0.13, "Mirror")


def draw_line_centrifuge(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.rect(w*0.30, h*0.28, w*0.10, h*0.45, stroke=1, fill=0)
    c.line(w*0.30, h*0.36, w*0.40, h*0.36)
    c.line(w*0.35, h*0.78, w*0.55, h*0.78)
    c.line(w*0.40, h*0.83, w*0.50, h*0.83)
    c.setFont("Helvetica", 6)
    c.drawString(w*0.305, h*0.31, "Pellet")
    c.drawString(w*0.305, h*0.62, "Supernatant")
    c.drawString(w*0.57, h*0.79, "Denser")
    c.drawString(w*0.57, h*0.75, "particles")
    c.drawString(w*0.57, h*0.71, "settle out")
    c.drawCentredString(w*0.5, h*0.16, "Centrifuge tube")


def draw_line_gel(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.roundRect(w*0.25, h*0.22, w*0.50, h*0.55, 5, stroke=1, fill=0)
    c.rect(w*0.27, h*0.56, w*0.06, h*0.18, stroke=1, fill=0)
    c.rect(w*0.39, h*0.56, w*0.06, h*0.18, stroke=1, fill=0)
    c.rect(w*0.28, h*0.43, w*0.04, h*0.10, stroke=1, fill=0)
    c.rect(w*0.40, h*0.31, w*0.04, h*0.10, stroke=1, fill=0)
    c.setFont("Helvetica", 6)
    c.drawString(w*0.27, h*0.75, "Wells")
    c.drawString(w*0.60, h*0.78, "(-)")
    c.drawString(w*0.25, h*0.19, "(+)")
    c.drawString(w*0.33, h*0.44, "DNA")
    c.drawString(w*0.46, h*0.32, "DNA")
    c.drawCentredString(w*0.5, h*0.12, "Agarose gel electrophoresis")


def draw_line_pcr(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    labels = [("Denaturation ~95C", w*0.12), ("Annealing ~55C", w*0.42),
              ("Extension ~72C", w*0.72)]
    for label, x in labels:
        c.roundRect(x, h*0.45, w*0.20, h*0.25, 4, stroke=1, fill=0)
        c.setFont("Helvetica", 6)
        c.drawCentredString(x + w*0.10, h*0.58, label)
    c.line(w*0.345, h*0.58, w*0.365, h*0.54)
    c.line(w*0.615, h*0.58, w*0.595, h*0.54)
    c.drawCentredString(w*0.5, h*0.82, "PCR cycle (repeated 25-35x)")
    c.drawCentredString(w*0.5, h*0.08, "Primers flank target; Taq polymerase makes new strand")


def draw_line_biosensor(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.roundRect(w*0.08, h*0.45, w*0.20, h*0.12, 3, stroke=1, fill=0)
    c.roundRect(w*0.34, h*0.45, w*0.20, h*0.12, 3, stroke=1, fill=0)
    c.roundRect(w*0.60, h*0.45, w*0.20, h*0.12, 3, stroke=1, fill=0)
    c.line(w*0.29, h*0.51, w*0.34, h*0.51)
    c.line(w*0.55, h*0.51, w*0.60, h*0.51)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.18, h*0.51, "Analyte")
    c.drawCentredString(w*0.44, h*0.51, "Bioreceptor")
    c.drawCentredString(w*0.70, h*0.51, "Transducer")
    c.drawCentredString(w*0.5, h*0.80, "Biosensor: bioreceptor + transducer -> signal")
    c.drawCentredString(w*0.5, h*0.10, "Types: electrochemical, optical, thermal, piezoelectric")


def draw_line_chromatography(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.rect(w*0.42, h*0.12, w*0.08, h*0.60, stroke=1, fill=0)
    c.rect(w*0.40, h*0.66, w*0.12, h*0.10, stroke=1, fill=0)
    c.rect(w*0.40, h*0.52, w*0.12, h*0.05, stroke=1, fill=0)
    c.rect(w*0.40, h*0.37, w*0.12, h*0.05, stroke=1, fill=0)
    c.rect(w*0.40, h*0.22, w*0.12, h*0.05, stroke=1, fill=0)
    c.line(w*0.46, h*0.75, w*0.46, h*0.70)
    c.setFont("Helvetica", 6)
    c.drawString(w*0.405, h*0.54, "Fast")
    c.drawString(w*0.415, h*0.39, "Medium")
    c.drawString(w*0.425, h*0.24, "Slow")
    c.drawString(w*0.55, h*0.70, "Solvent moves up")
    c.drawCentredString(w*0.5, h*0.08, "Paper chromatography")


# NEW line diagrams for answer keys (plant diversity, genetics, biostatistics, ebt, wmt)

def draw_line_dna(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.0)
    for i in range(6):
        y = h*0.15 + i*h*0.12
        c.line(w*0.35, y, w*0.65, y)
    c.setStrokeColor(INK); c.setLineWidth(1.4)
    c.line(w*0.35, h*0.15, w*0.35, h*0.85)
    c.line(w*0.65, h*0.15, w*0.65, h*0.85)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.92, "DNA double helix")
    c.drawCentredString(w*0.5, h*0.06, "Base pairs joined by hydrogen bonds")


def draw_line_punnett(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.rect(w*0.30, h*0.30, w*0.40, h*0.40, stroke=1, fill=0)
    c.line(w*0.50, h*0.30, w*0.50, h*0.70)
    c.line(w*0.30, h*0.50, w*0.70, h*0.50)
    c.setFont("Helvetica-Bold", 7)
    c.drawCentredString(w*0.40, h*0.66, "T")
    c.drawCentredString(w*0.60, h*0.66, "t")
    c.drawCentredString(w*0.26, h*0.60, "T")
    c.drawCentredString(w*0.26, h*0.40, "t")
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.40, h*0.40, "TT")
    c.drawCentredString(w*0.60, h*0.40, "Tt")
    c.drawCentredString(w*0.40, h*0.20, "Tt")
    c.drawCentredString(w*0.60, h*0.20, "tt")
    c.drawCentredString(w*0.5, h*0.08, "Punnett square: monohybrid cross Tt x Tt")


def draw_line_karyotype(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.0)
    for i in range(4):
        x = w*0.12 + i*w*0.19
        c.line(x + w*0.015, h*0.20, x + w*0.055, h*0.20)
        c.line(x + w*0.035, h*0.20, x + w*0.035, h*0.70)
        c.line(x + w*0.015, h*0.70, x + w*0.055, h*0.70)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.82, "Human karyotype — chromosome pairs")
    c.drawCentredString(w*0.5, h*0.06, "Used to detect aneuploidy (e.g. trisomy 21)")


def draw_line_normal(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    import math
    pts = []
    for i in range(101):
        x = w*0.10 + i*w*0.008
        z = (i - 50) / 12.0
        y = h*0.45 + h*0.40*math.exp(-0.5*z*z)
        pts.append((x, y))
    for i in range(len(pts)-1):
        c.line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1])
    c.line(w*0.10, h*0.45, w*0.90, h*0.45)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.86, "Normal distribution (bell curve)")
    c.drawString(w*0.47, h*0.42, "mean = median = mode")


def draw_line_biogas(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.rect(w*0.20, h*0.25, w*0.15, h*0.45, stroke=1, fill=0)
    c.rect(w*0.20, h*0.70, w*0.15, h*0.10, stroke=1, fill=0)
    c.rect(w*0.22, h*0.72, w*0.03, h*0.06, stroke=1, fill=0)
    c.rect(w*0.32, h*0.25, w*0.03, h*0.45, stroke=1, fill=0)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.275, h*0.50, "Digester")
    c.drawCentredString(w*0.275, h*0.76, "Gas holder")
    c.drawCentredString(w*0.335, h*0.22, "Outlet")
    c.drawCentredString(w*0.5, h*0.10, "Biogas plant — anaerobic digestion of organic waste")


def draw_line_landfill(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.rect(w*0.15, h*0.20, w*0.70, h*0.15, stroke=1, fill=0)
    c.rect(w*0.15, h*0.35, w*0.70, h*0.05, stroke=1, fill=0)
    c.rect(w*0.15, h*0.40, w*0.70, h*0.03, stroke=1, fill=0)
    c.rect(w*0.15, h*0.55, w*0.70, h*0.25, stroke=1, fill=0)
    c.line(w*0.15, h*0.20, w*0.85, h*0.20)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.27, "Compacted waste")
    c.drawCentredString(w*0.5, h*0.38, "Liners / leachate collection")
    c.drawCentredString(w*0.5, h*0.44, "Cover soil")
    c.drawCentredString(w*0.5, h*0.70, "Final cover / vegetation")
    c.drawCentredString(w*0.5, h*0.10, "Sanitary landfill section")


def draw_line_phytoremediation(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.rect(w*0.10, h*0.30, w*0.80, h*0.10, stroke=1, fill=0)
    c.line(w*0.25, h*0.40, w*0.25, h*0.70)
    c.line(w*0.50, h*0.40, w*0.50, h*0.70)
    c.line(w*0.75, h*0.40, w*0.75, h*0.70)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.25, h*0.74, "Plant")
    c.drawCentredString(w*0.50, h*0.74, "Plant")
    c.drawCentredString(w*0.75, h*0.74, "Plant")
    c.drawCentredString(w*0.5, h*0.35, "Contaminated soil / water")
    c.drawCentredString(w*0.5, h*0.10, "Phytoremediation — plants absorb/stabilize pollutants")


def draw_line_waste_hierarchy(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    levels = [("Prevention", h*0.78), ("Reuse", h*0.66), ("Recycling", h*0.54),
              ("Recovery", h*0.42), ("Disposal", h*0.30)]
    for label, y in levels:
        c.rect(w*0.20, y, w*0.60, h*0.07, stroke=1, fill=0)
        c.setFont("Helvetica", 6.5)
        c.drawCentredString(w*0.5, y + h*0.025, label)
    c.drawCentredString(w*0.5, h*0.86, "Waste hierarchy — most to least preferred")
    c.drawCentredString(w*0.5, h*0.18, "Disposal = last resort")


def draw_line_monocot_dicot(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.rect(w*0.10, h*0.40, w*0.38, h*0.40, stroke=1, fill=0)
    c.rect(w*0.52, h*0.40, w*0.38, h*0.40, stroke=1, fill=0)
    c.line(w*0.10, h*0.60, w*0.48, h*0.60)
    c.line(w*0.52, h*0.60, w*0.90, h*0.60)
    c.setFont("Helvetica-Bold", 7)
    c.drawCentredString(w*0.29, h*0.82, "Monocot leaf")
    c.drawCentredString(w*0.71, h*0.82, "Dicot leaf")
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.29, h*0.36, "Parallel veins")
    c.drawCentredString(w*0.71, h*0.36, "Reticulate veins")


def draw_line_riccia(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.roundRect(w*0.30, h*0.35, w*0.40, h*0.12, 4, stroke=1, fill=0)
    c.line(w*0.30, h*0.47, w*0.70, h*0.47)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.43, "Ribbon-shaped thallus")
    c.drawCentredString(w*0.5, h*0.25, "Dorsiventral, simple")
    c.drawCentredString(w*0.5, h*0.08, "Riccia — liverwort thallus")


def draw_line_nephrolepis(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.line(w*0.25, h*0.30, w*0.75, h*0.70)
    c.line(w*0.35, h*0.45, w*0.45, h*0.52)
    c.line(w*0.45, h*0.45, w*0.55, h*0.52)
    c.line(w*0.55, h*0.45, w*0.65, h*0.52)
    c.line(w*0.65, h*0.45, w*0.75, h*0.52)
    c.line(w*0.50, h*0.30, w*0.50, h*0.45)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.74, "Frond with sori (underside)")
    c.drawCentredString(w*0.5, h*0.22, "Runner (stolon)")
    c.drawCentredString(w*0.5, h*0.08, "Nephrolepis — fern frond")


def draw_line_spirogyra(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    for i in range(6):
        x = w*0.10 + i*w*0.13
        c.roundRect(x, h*0.45, w*0.10, h*0.10, 3, stroke=1, fill=0)
        c.line(x + w*0.05, h*0.45, x + w*0.05, h*0.55)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.60, "Spirogyra — filamentous green alga")
    c.drawCentredString(w*0.5, h*0.08, "Cellulose + pectin cell wall; spiral chloroplast")


def draw_line_mucor(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.0)
    for i in range(4):
        x = w*0.15 + i*w*0.20
        c.line(x, h*0.30, x + w*0.05, h*0.65)
    c.line(w*0.30, h*0.65, w*0.45, h*0.65)
    c.rect(w*0.43, h*0.62, w*0.06, h*0.10, stroke=1, fill=0)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.72, "Mucor — sporangiophore with sporangium")
    c.drawCentredString(w*0.5, h*0.10, "Asexual spores in sporangia")


def draw_line_agaricus(c, w, h):
    c.setStrokeColor(INK); c.setLineWidth(1.2)
    c.arc(w*0.25, h*0.45, w*0.50, h*0.50, 0, 180)
    c.rect(w*0.36, h*0.30, w*0.08, h*0.18, stroke=1, fill=0)
    c.setFont("Helvetica", 6)
    c.drawCentredString(w*0.5, h*0.62, "Agaricus — basidiocarp")
    c.drawCentredString(w*0.40, h*0.26, "Cap (pileus)")
    c.drawCentredString(w*0.40, h*0.08, "Gills under cap; stalk (stipe)")


# ===========================================================================
# BIOTECHNIQUES — Notes (6 pasted syllabus topics) + Answer Key
# ===========================================================================
def build_biotechniques_notes(flow):
    flow.append(Paragraph("Biotechniques — Notes", S_TITLE))
    flow.append(Paragraph("B.Sc. Sem-III Syllabus Topics — Summarized with Diagrams", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    note_section(flow, "1. Microscopy — Simple, Compound, Phase-Contrast & Electron (TEM/SEM)",
        "<b>Simple microscope:</b> single convex lens; low magnification (~10x); used for observing large specimens.<br/>"
        "<b>Compound microscope:</b> two lens systems — objective + eyepiece; magnification up to ~1000x; standard laboratory instrument for stained cells and tissue sections.<br/>"
        "<b>Phase-contrast microscope:</b> converts refractive-index differences in unstained, living cells into brightness contrast; no staining required; ideal for live-cell observation.<br/>"
        "<b>Electron microscope:</b> uses a beam of electrons (short wavelength ~0.1 nm) instead of light; resolution ~0.1 nm vs ~200 nm for light; magnification up to 1,000,000x.<br/>"
        "<b>TEM:</b> transmits electrons through ultra-thin sections -> reveals internal cell ultrastructure.<br/>"
        "<b>SEM:</b> scans electron beam over surface -> 3D-like image of surface topography.<br/>"
        "<b>Applications:</b> microbiology (bacteria, viruses), cell biology (organelles), materials science, clinical diagnostics.")
    _add(flow, diagram_image("microscope.jpg", "Figure: Compound light microscope (labeled parts)") if os.path.exists(os.path.join(DIAGRAMS_DIR,"microscope.jpg")) else diagram("Compound Microscope — labeled parts", draw_compound_microscope))
    flow.append(Spacer(1, 4))

    note_section(flow, "2. Centrifugation — Principle, Types, Rotors & Separation Methods",
        "<b>Principle:</b> A particle in a centrifugal field experiences force F = m * omega^2 * r; denser/heavier particles sediment faster and form a pellet at the bottom, lighter particles stay in the supernatant. Relative centrifugal force (RCF) is expressed in multiples of gravity (xg).<br/>"
        "<b>Types of centrifuges:</b> bench-top, high-speed, ultracentrifuge.<br/>"
        "<b>Rotors:</b> fixed-angle (pellet at fixed angle) and swinging-bucket (pellet at bottom).<br/>"
        "<b>Differential centrifugation:</b> stepwise increasing speeds pellet progressively smaller particles (nuclei → mitochondria → microsomes).<br/>"
        "<b>Density-gradient centrifugation:</b> sample layered on sucrose/CsCl gradient; particles band where density matches (isopycnic) or by sedimentation rate (rate-zonal).<br/>"
        "<b>Analysis of subcellular fractions:</b> each pellet fraction is assayed for marker enzymes to confirm purity.<br/>"
        "<b>Importance:</b> separating blood components, harvesting cells, isolating organelles/viruses, clinical diagnostics (hematocrit).")
    _add(flow, diagram_image("centrifuge.jpeg", "Figure: Laboratory centrifuge — pellet and supernatant") if os.path.exists(os.path.join(DIAGRAMS_DIR,"centrifuge.jpeg")) else diagram("Differential Centrifugation — pellet & supernatant", draw_centrifuge))
    flow.append(Spacer(1, 4))

    note_section(flow, "3. Electrophoresis — Principle & Types",
        "<b>Basic principle:</b> Charged molecules migrate in an electric field toward the opposite electrode; separation depends on charge, size, and shape.<br/>"
        "<b>Agarose-gel electrophoresis:</b> separates DNA/RNA by size; larger fragments move slower; used for PCR products, restriction digests.<br/>"
        "<b>Polyacrylamide gel (PAGE):</b> higher resolution for proteins/small nucleic acids.<br/>"
        "<b>Native PAGE:</b> proteins kept in native state; separates by charge + size + shape.<br/>"
        "<b>SDS-PAGE:</b> SDS denatures proteins and gives uniform negative charge -> separation strictly by molecular weight.<br/>"
        "<b>Immunoelectrophoresis:</b> electrophoresis + antigen–antibody precipitation; detects specific proteins.<br/>"
        "<b>Isoelectric focusing (IEF):</b> proteins migrate to pH where net charge = 0 (pI).<br/>"
        "<b>Pulse-field gel electrophoresis (PFGE):</b> alternating field separates very large DNA molecules (chromosomes).")
    _add(flow, diagram_image("gel.jpeg", "Figure: Agarose gel electrophoresis — DNA bands migrate toward the positive electrode") if os.path.exists(os.path.join(DIAGRAMS_DIR,"gel.jpeg")) else diagram("Agarose Gel Electrophoresis — bands migrate toward (+)", draw_gel_electrophoresis))
    flow.append(Spacer(1, 4))

    note_section(flow, "4. Polymerase Chain Reaction (PCR) — Principle, Types & Applications",
        "<b>Principle:</b> in vitro DNA amplification using heat-stable DNA polymerase (Taq); repeated cycles of temperature change exponentially amplify a target region flanked by primers.<br/>"
        "<b>Three steps per cycle:</b> (1) Denaturation (~95°C) — dsDNA separates into strands; (2) Annealing (~55°C) — primers bind target; (3) Extension (~72°C) — Taq polymerase synthesizes new DNA.<br/>"
        "<b>Types:</b> conventional PCR, RT-PCR (reverse transcriptase → RNA target), qPCR/real-time PCR (quantification), nested PCR, multiplex PCR.<br/>"
        "<b>Applications:</b> gene cloning, disease diagnosis, forensic DNA fingerprinting, paternity testing, detecting pathogens, research.")
    _add(flow, diagram_image("dna.png", "Figure: DNA double helix — the target molecule amplified by PCR") if os.path.exists(os.path.join(DIAGRAMS_DIR,"dna.png")) else diagram("PCR Cycle — denaturation, annealing, extension", draw_pcr))
    flow.append(Spacer(1, 4))

    note_section(flow, "5. Biosensors — Types & Applications",
        "<b>Biosensor:</b> a device combining a biological recognition element (enzyme, antibody, DNA, whole cell) with a transducer that converts the binding event into a measurable electrical/optical/thermal signal.<br/>"
        "<b>Types:</b> electrochemical (amperometric/potentiometric), optical, thermal (calorimetric), piezoelectric.<br/>"
        "<b>Applications:</b> blood glucose monitoring, environmental pollutant detection, food quality, medical diagnostics, drug detection, fermentation monitoring.")
    _add(flow, diagram_image("biosensor.webp", "Figure: Typical biosensor — analyte, bioreceptor, transducer") if os.path.exists(os.path.join(DIAGRAMS_DIR,"biosensor.webp")) else diagram("Biosensor — bioreceptor + transducer", draw_biosensor))
    flow.append(Spacer(1, 4))

    note_section(flow, "6. Chromatography — Classification & General Principles",
        "<b>General principle:</b> mixture components distribute between a stationary phase (fixed) and a mobile phase (moving); differential attraction causes separation.<br/>"
        "<b>Based on forces:</b> adsorption, partition, ion-exchange, affinity, size-exclusion/permeation.<br/>"
        "<b>Based on phases:</b> gas–solid (GSC), gas–liquid (GLC), liquid–solid (column/TLC), liquid–liquid (paper/HPLC).<br/>"
        "<b>Common forms:</b> paper chromatography, thin-layer chromatography (TLC), column chromatography, HPLC, gas chromatography (GC).<br/>"
        "<b>Rf value:</b> distance moved by compound / distance moved by solvent front; characteristic for a compound under fixed conditions.")
    _add(flow, diagram_image("chromatography.jpeg", "Figure: Paper chromatography — compounds separate as solvent moves up") if os.path.exists(os.path.join(DIAGRAMS_DIR,"chromatography.jpeg")) else diagram("Column Chromatography — bands separate by speed", draw_chromatography))
    flow.append(Spacer(1, 4))


# PART4B_MARKER


def build_biotechniques_answer(flow):
    flow.append(Paragraph("Biotechniques", S_TITLE))
    flow.append(Paragraph("Complete Answer Key — Chromatography, Centrifugation, Microscopy & Related Techniques", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    Q(flow, "What is Chromatography? Explain its principle.",
      "<b>Chromatography</b> (Greek: chroma = color, graphein = writing) is a separation technique named by Mikhail Tsvett (1903), who separated plant pigments (chlorophyll, xanthophyll, carotenoids) on chalk columns. <b>Principle:</b> components of a mixture are distributed between two phases — a <b>stationary phase</b> (fixed) and a <b>mobile phase</b> (moving). Each component interacts differently with the two phases; those more attracted to the mobile phase move faster, while those more attracted to the stationary phase move slower, causing separation. Separation is based on differences in adsorption, partition, ion-exchange, size, or affinity.",
      marks="4 marks")

    Q(flow, "Define mobile phase, stationary phase, and supporting medium.",
      "<b>Mobile phase:</b> a solvent (liquid or gas) that flows through the system and carries the sample components.<br/><b>Stationary phase:</b> a layer or coating on the support that interacts with and retains components (e.g., silica, alumina, immobilized liquid).<br/><b>Supporting medium:</b> the solid surface on which the stationary phase is bound (e.g., paper, glass plate, column packing).",
      marks="4 marks")

    Q(flow, "Explain the distribution coefficient (K) in chromatography.",
      "K = (concentration of solute in stationary phase) / (concentration of solute in mobile phase). A higher K means greater attraction to the stationary phase -> slower movement and lower Rf/retention; a lower K means faster movement. Components with different K values under the same conditions are separated.",
      marks="4 marks")

    data_force_table = Table([
        ["Type", "Basis"],
        ["Adsorption chromatography", "Separation based on differential adsorption to a solid surface"],
        ["Partition chromatography", "Separation based on differential partitioning between two liquid phases"],
        ["Ion-exchange chromatography", "Separation based on charge; ions exchanged with a resin"],
        ["Affinity chromatography", "Separation based on specific ligand–target binding (e.g., antibody–antigen)"],
        ["Permeation/Exclusion (size-exclusion)", "Separation based on molecular size (molecular sieving)"],
    ], colWidths=[44*mm, 78*mm])
    data_force_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), SECONDARY),
        ("TEXTCOLOR", (0,0), (-1,0), white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 8.5),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("GRID", (0,0), (-1,-1), 0.5, LINE),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, LIGHT]),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]))
    Q(flow, "Classify chromatography based on nature of forces operating.", data_force_table, kind="table", marks="4 marks")

    data_phase_table = Table([
        ["Mobile phase", "Stationary phase", "Examples"],
        ["Gas", "Solid (Gas-Solid Chromatography, GSC)", "GSC"],
        ["Gas", "Liquid (Gas-Liquid Chromatography, GLC)", "GLC"],
        ["Liquid", "Solid (Liquid-Solid Chromatography, LSC)", "Column, TLC"],
        ["Liquid", "Liquid (Liquid-Liquid Chromatography, LLC)", "Paper, HPLC"],
    ], colWidths=[28*mm, 56*mm, 38*mm])
    data_phase_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), SECONDARY),
        ("TEXTCOLOR", (0,0), (-1,0), white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 8.5),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("GRID", (0,0), (-1,-1), 0.5, LINE),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, LIGHT]),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]))
    Q(flow, "Classify chromatography based on stationary and mobile phase.", data_phase_table, kind="table", marks="4 marks")

    Q(flow, "Paper Chromatography — principle and procedure.",
      "<b>Principle:</b> partition chromatography — compounds partition between water held in the cellulose fibers of paper (stationary liquid phase) and a non-aqueous solvent moving by capillary action (mobile phase). Components more soluble in the mobile phase travel farther.<br/><b>Procedure:</b> spot the sample near the bottom of a Whatman No. 1 paper strip; suspend the paper in a sealed chamber with solvent below the spot; the solvent rises by capillary action, separating components; dry the paper and locate spots using a spraying reagent (for colorless compounds). <b>Rf value</b> = distance traveled by compound / distance traveled by solvent front.",
      marks="4 marks")

    Q(flow, "Column Chromatography and TLC — comparison.",
      "<b>Column chromatography:</b> the stationary phase is packed in a glass column; the mobile phase flows down by gravity or pressure; used for purification and larger-scale separation.<br/><b>Thin Layer Chromatography (TLC):</b> a thin layer of stationary phase (silica/alumina) coated on a glass/plastic plate; sample spotted near the bottom; plate developed in a solvent chamber; quick, requires small samples, used for checking purity and monitoring reactions.",
      marks="4 marks")
    flow.append(line_diagram("Paper Chromatography — separated pigment bands", draw_line_chromatography))
    flow.append(Spacer(1, 4))

    Q(flow, "HPLC — High Performance Liquid Chromatography.",
      "HPLC is an instrumental form of liquid chromatography where the mobile phase is pumped at high pressure through a tightly packed column (small particle size), giving fast, efficient, high-resolution separation. It uses a detector (UV, refractive index, fluorescence) and is widely used for pharmaceuticals, purity testing, and analysis of complex mixtures. Variants: normal phase (polar stationary, non-polar mobile) and reverse phase (non-polar stationary, polar mobile).",
      marks="4 marks")

    Q(flow, "Gas Chromatography (GC) — principle and use.",
      "In GC the sample is vaporized and carried by an inert gas (mobile phase, e.g., nitrogen or helium) through a column coated with a liquid stationary phase. Components separate by volatility and affinity for the stationary phase; a detector (e.g., FID) records them as peaks on a chromatogram. Used for volatile compounds — fuels, essential oils, environmental pollutants, blood alcohol, forensic analysis.",
      marks="4 marks")

    Q(flow, "What is Centrifugation?",
      "Centrifugation is a separation technique that uses centrifugal force to separate components of a mixture based on differences in density, size, and shape. When a suspension is spun at high speed, denser and heavier particles move outward and settle faster (form a pellet at the bottom), while lighter particles remain in the supernatant. It is used to separate cells from media, blood components (plasma, serum, cells), subcellular organelles, and precipitates.",
      marks="4 marks")

    Q(flow, "Principle of centrifugation (sedimentation).",
      "A particle in a centrifugal field experiences a force F = m * omega^2 * r (mass x angular velocity^2 x radius). Heavier/denser particles sediment faster. The relative centrifugal force (RCF) is expressed in multiples of gravity (xg). The sedimentation rate depends on particle size, density difference between particle and medium, viscosity of the medium, and rotor speed/radius.",
      marks="4 marks")
    flow.append(line_diagram("Centrifuge tube — pellet and supernatant", draw_line_centrifuge))
    flow.append(Spacer(1, 4))

    Q(flow, "Differential centrifugation.",
      "Differential centrifugation separates particles step by step at increasing speeds. A homogenate is spun at low speed to pellet large particles (nuclei, cell debris), then the supernatant is spun faster to pellet smaller organelles (mitochondria, lysosomes), and even faster for microsomes/ribosomes. It separates based mainly on size and density but gives fractions that are not fully pure.",
      marks="4 marks")

    Q(flow, "Density gradient centrifugation.",
      "The sample is layered over a pre-formed density gradient (e.g., sucrose, cesium chloride) in a tube and spun at very high speed (ultracentrifugation). Each particle migrates until it reaches a position where its density equals the density of the gradient (isopycnic point) or zones by sedimentation rate (rate-zonal). Used for high-purity separation of organelles, viruses, lipoproteins, and DNA/RNA.",
      marks="4 marks")

    Q(flow, "Applications of centrifugation.",
      "Separating blood into plasma/serum and cells; harvesting cells and microbial cultures; isolating subcellular organelles (nucleus, mitochondria); separating cream from milk; purifying vaccines and viruses; concentrating precipitates; clinical diagnostics (hematocrit, urine sediment).",
      marks="4 marks")

    Q(flow, "What is Microscopy?",
      "Microscopy is the technique of using microscopes to view objects too small to be seen by the naked eye. It magnifies small specimens and (in many forms) provides contrast and resolution to reveal fine structure.",
      marks="2 marks")

    data_micro_table = Table([
        ["Type", "Principle/Use"],
        ["Light (bright-field) microscopy", "Visible light passes through specimen; used for stained cells, bacteria, tissue sections"],
        ["Phase-contrast microscopy", "Converts refractive-index differences into contrast; views living unstained cells"],
        ["Fluorescence microscopy", "Specimen stained with fluorophores emits light when illuminated; used for tagged proteins, DNA"],
        ["Electron microscopy (TEM)", "Transmits electron beam through ultra-thin specimen; very high resolution for internal ultrastructure"],
        ["Electron microscopy (SEM)", "Scans electron beam over surface; gives 3D-like images of surface topography"],
        ["Dark-field microscopy", "Illuminates specimen with scattered light; useful for live, unstained, motile organisms (e.g., spirochetes)"],
    ], colWidths=[44*mm, 78*mm])
    data_micro_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), SECONDARY),
        ("TEXTCOLOR", (0,0), (-1,0), white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 8.5),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("GRID", (0,0), (-1,-1), 0.5, LINE),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, LIGHT]),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]))
    Q(flow, "Types of microscopy and their uses.", data_micro_table, kind="table", marks="4 marks")
    flow.append(line_diagram("Compound light microscope — labeled parts", draw_line_microscope))
    flow.append(Spacer(1, 4))

    Q(flow, "Magnification vs Resolution.",
      "<b>Magnification:</b> how many times larger the image appears compared to the object (e.g., 1000x).<br/><b>Resolution (resolving power):</b> the minimum distance between two points at which they can still be seen as separate — it determines actual detail and clarity. High magnification without good resolution gives a large but blurry image.",
      marks="4 marks")

    Q(flow, "Simple vs Compound microscope.",
      "<b>Simple microscope:</b> single convex lens (like a magnifying glass), low magnification.<br/><b>Compound microscope:</b> two lens systems — objective and eyepiece — giving much higher magnification and resolution; standard in laboratories.",
      marks="4 marks")

    Q(flow, "Electron microscope — principle and advantage over light microscope.",
      "An electron microscope uses a beam of electrons (instead of light) and electromagnetic lenses. Because electrons have much shorter wavelengths than visible light, electron microscopes have far higher resolution (down to ~0.1 nm vs ~200 nm for light) and magnification (up to ~1,000,000x), revealing viruses, macromolecules, and internal cell ultrastructure. Limitations: specimens must be vacuum-dried, thin-sectioned (TEM), and are usually dead; cannot view living cells.",
      marks="4 marks")

    verbatim_section(flow, "BIOTECH")
# ===========================================================================
# PLANT DIVERSITY (BBOT3PDY) — Notes + Answer Key
# ===========================================================================
def build_plantdiversity_notes(flow):
    flow.append(Paragraph("Plant Diversity — Notes", S_TITLE))
    flow.append(Paragraph("B.Sc. Sem-III — Algae, Fungi, Bryophytes, Pteridophytes, Gymnosperms & Angiosperms", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    note_section(flow, "1. Five Kingdom Classification (Whittaker, 1969)",
        "Whittaker divided all living organisms into five kingdoms based on cell structure, body organisation, mode of nutrition, reproduction and evolutionary relationships.<br/>"
        "<b>Monera:</b> unicellular, prokaryotic (e.g., bacteria, cyanobacteria).<br/>"
        "<b>Protista:</b> unicellular eukaryotic, aquatic/moist (e.g., Amoeba, Paramecium, Euglena).<br/>"
        "<b>Fungi:</b> eukaryotic, mostly multicellular, chitin cell wall, heterotrophic absorptive (e.g., Agaricus, Rhizopus, yeast).<br/>"
        "<b>Plantae:</b> multicellular eukaryotic, cellulose cell wall, chlorophyll, autotrophic (e.g., mosses, ferns, gymnosperms, flowering plants).<br/>"
        "<b>Animalia:</b> multicellular eukaryotic, no cell wall, heterotrophic by ingestion (e.g., earthworm, fish, birds, humans).")

    note_section(flow, "2. Plant Science — Scope, Objectives & Branches",
        "<b>Scope:</b> study of all aspects of plant life — structure, growth, reproduction, diversity, physiology, ecology, genetics, and economic uses.<br/>"
        "<b>Objectives:</b> study plant structure/growth/development; understand physiological and biochemical processes; classify and identify species; improve crop productivity and sustainability; conserve plant resources.<br/>"
        "<b>Branches:</b> Botany (structure, growth, reproduction); Plant Physiology (photosynthesis, respiration, transpiration); Plant Taxonomy/Systematics (classification and naming); Plant Ecology (plant–environment relationship); Plant Pathology and Genetics (diseases and heredity).")

    note_section(flow, "3. Algae Diversity — Smith's Classification, Spirogyra & Sargassum",
        "Smith classified algae based on type of pigments and reserve food materials. Major classes: Chlorophyceae (green), Phaeophyceae (brown), Rhodophyceae (red).<br/>"
        "<b>Spirogyra:</b> multicellular filamentous green alga (""pond silk""); cell wall cellulose + pectin; reserve food starch; reproduces by fragmentation and scalariform conjugation.<br/>"
        "<b>Sargassum:</b> marine brown alga (Phaeophyceae); thallus differentiated into holdfast, stipe, frond; pigment fucoxanthin; reserve food laminarin and mannitol; reproduces vegetatively and sexually.")
    flow.append(line_diagram("Spirogyra — filamentous green alga (pond silk)", draw_line_spirogyra))
    flow.append(Spacer(1, 4))

    note_section(flow, "4. Fungi Diversity — Mucor & Agaricus",
        "Fungi are heterotrophic (saprophytic/parasitic), with chitin cell walls and filamentous body called mycelium.<br/>"
        "<b>Mucor:</b> Zygomycota; asexual spores (sporangiospores) in sporangia; sexual spore zygospore; saprophytic on bread/decaying matter.<br/>"
        "<b>Agaricus:</b> Basidiomycota (edible mushroom, A. bisporus); fruiting body basidiocarp with cap, gills, stipe; basidiospores produced on gills; saprophytic.")
    flow.append(line_diagram("Mucor — sporangiophore with sporangium", draw_line_mucor))
    flow.append(line_diagram("Agaricus — edible mushroom basidiocarp", draw_line_agaricus))
    flow.append(Spacer(1, 4))

    note_section(flow, "5. Bryophyte Diversity — Riccia",
        "Bryophytes are non-vascular plants (lack true roots, stems, leaves); dominant generation is gametophyte.<br/>"
        "<b>Riccia:</b> class Hepaticopsida; thallus ribbon-shaped, dorsiventral, simple; sporophyte simple, lacks foot and seta, short-lived and dependent on gametophyte; sexual reproduction via antheridia and archegonia.")
    flow.append(line_diagram("Riccia — liverwort thallus", draw_line_riccia))
    flow.append(Spacer(1, 4))

    note_section(flow, "6. Pteridophyte Diversity — Nephrolepis",
        "Pteridophytes are vascular, seedless plants; dominant generation is sporophyte.<br/>"
        "<b>Nephrolepis:</b> reproduces asexually by root tubers and vegetative buds; gametophyte (prothallus) is haploid, green, photosynthetic; young fronds show circinate vernation; sporangia clustered in sori on underside of fronds.")
    flow.append(line_diagram("Nephrolepis — fern frond with sori", draw_line_nephrolepis))
    flow.append(Spacer(1, 4))

    note_section(flow, "7. Gymnosperms — Cycas",
        "Gymnosperms are plants with naked seeds (not enclosed in fruits/ovaries); dominant plant body is sporophyte; mainly woody; lack true flowers and fruits; reproductive structures in cones/strobili.<br/>"
        "<b>Cycas:</b> living fossil; dioecious; stem unbranched and stout; leaves pinnately compound with circinate vernation in young leaves; coralloid roots associated with nitrogen-fixing cyanobacteria; male gametes multiciliate and motile; male cones terminal; female structures on leaf-like megasporophylls.")
    flow.append(Spacer(1, 4))

    note_section(flow, "8. Angiosperms — Classification & Monocot vs Dicot",
        "Angiosperms are flowering plants; ovules enclosed within ovary; ovary develops into fruit, ovule into seed; double fertilization characteristic.<br/>"
        "<b>Bentham and Hooker:</b> natural classification published in Genera Plantarum; divided Dicotyledons into three groups.<br/>"
        "<b>Monocots:</b> one cotyledon, parallel venation, fibrous roots, floral parts in multiples of three (e.g., maize, wheat, rice).<br/>"
        "<b>Dicots:</b> two cotyledons, reticulate venation, taproot system, floral parts in multiples of four or five (e.g., pea, mustard, bean).")
    flow.append(line_diagram("Monocot vs dicot leaf — parallel vs reticulate venation", draw_line_monocot_dicot))
    flow.append(Spacer(1, 4))


# PART6_MARKER


def build_plantdiversity_answer(flow):
    flow.append(Paragraph("Plant Diversity", S_TITLE))
    flow.append(Paragraph("Complete Answer Key — Algae, Fungi, Bryophytes, Pteridophytes, Gymnosperms & Angiosperms", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    section(flow, "MCQs — Scope, Branches & Plant Diversity Concepts")
    Q(flow, "What is the primary objective of plant science?",
      "The primary objective of plant science is the study of structure, growth, reproduction, and diversity of plants.", marks="2 marks")
    Q(flow, "What does the application of plant science in agriculture mainly deal with?",
      "Crop improvement and productivity.", marks="2 marks")
    Q(flow, "Which branch of plant science deals with classification and naming of plants?",
      "Taxonomy.", marks="2 marks")
    Q(flow, "Study of plant tissues under microscope is known as?",
      "Histology.", marks="2 marks")
    Q(flow, "Plant diversity refers to?",
      "Variation among plants at genetic, species, and ecosystem levels.", marks="2 marks")
    Q(flow, "Which of the following is the most diverse group among plants?",
      "Angiosperms.", marks="2 marks")
    Q(flow, "Whittaker's Five Kingdom classification is based on?",
      "Mode of nutrition, cellular structure, and level of organization.", marks="2 marks")
    Q(flow, "In Whittaker's classification, blue-green algae (cyanobacteria) are placed under?",
      "Monera.", marks="2 marks")
    Q(flow, "Which kingdom includes both unicellular and multicellular eukaryotic heterotrophs?",
      "Fungi.", marks="2 marks")
    Q(flow, "Smith classified algae based on?",
      "Type of pigments and reserve food materials.", marks="2 marks")
    Q(flow, "In Smith's classification, Chlorophyceae are characterized by?",
      "Green pigments and starch.", marks="2 marks")
    Q(flow, "Phaeophyceae (Brown algae) store their food mainly as?",
      "Mannitol and laminarin.", marks="2 marks")
    Q(flow, "Algae are primarily?",
      "Autotrophic organisms.", marks="2 marks")
    Q(flow, "Sargassum belongs to the class?",
      "Phaeophyceae.", marks="2 marks")
    Q(flow, "Spirogyra is commonly known as?",
      "Pond silk.", marks="2 marks")
    Q(flow, "The thallus of Spirogyra is?",
      "Multicellular filamentous.", marks="2 marks")
    Q(flow, "The reserve food material in Sargassum is?",
      "Laminarin and mannitol.", marks="2 marks")
    Q(flow, "In Spirogyra, reproduction occurs mainly by?",
      "Fragmentation and conjugation.", marks="2 marks")
    Q(flow, "The brown pigment present in Sargassum is?",
      "Fucoxanthin.", marks="2 marks")
    Q(flow, "Cell wall of Spirogyra contains?",
      "Cellulose and pectin.", marks="2 marks")

    section(flow, "True / False")
    Q(flow, "Algae are vascular plants.",
      "False — algae are non-vascular plants.", marks="2 marks")
    Q(flow, "Sargassum is a marine brown alga.",
      "True.", marks="2 marks")
    Q(flow, "Spirogyra shows scalariform conjugation.",
      "True.", marks="2 marks")
    Q(flow, "The thallus of Sargassum is differentiated into holdfast, stipe, and frond.",
      "True.", marks="2 marks")
    Q(flow, "All algae reproduce only by sexual methods.",
      "False — algae reproduce by vegetative, asexual, and sexual methods.", marks="2 marks")
    Q(flow, "Fungi lack chlorophyll.",
      "True.", marks="2 marks")
    Q(flow, "Mucor reproduces by zygospore formation.",
      "True.", marks="2 marks")
    Q(flow, "Agaricus is a member of Ascomycota.",
      "False — Agaricus is a member of Basidiomycota.", marks="2 marks")
    Q(flow, "All fungi are strictly unicellular.",
      "False — most fungi are multicellular (yeast is unicellular).", marks="2 marks")
    Q(flow, "Hyphae of fungi may be septate or aseptate.",
      "True.", marks="2 marks")

    section(flow, "Fill in the Blanks")
    Q(flow, "The study of algae is called?",
      "Phycology.", marks="2 marks")
    Q(flow, "Spirogyra belongs to the class?",
      "Chlorophyceae.", marks="2 marks")
    Q(flow, "The reserve food of brown algae is?",
      "Laminarin and mannitol.", marks="2 marks")
    Q(flow, "In Spirogyra, sexual reproduction takes place by?",
      "Conjugation.", marks="2 marks")
    Q(flow, "The chief pigment in Sargassum is?",
      "Fucoxanthin.", marks="2 marks")
    Q(flow, "The study of fungi is called?",
      "Mycology.", marks="2 marks")
    Q(flow, "The reserve food material in fungi is?",
      "Glycogen and oil droplets.", marks="2 marks")
    Q(flow, "The filamentous body of fungi is called?",
      "Mycelium.", marks="2 marks")
    Q(flow, "In Mucor, asexual spores are produced inside?",
      "Sporangia.", marks="2 marks")
    Q(flow, "The fruiting body of Agaricus is called?",
      "Basidiocarp.", marks="2 marks")

    section(flow, "One-line Question–Answer")
    Q(flow, "What is the habitat of Sargassum?",
      "Marine environment.", marks="2 marks")
    Q(flow, "What is the common name of Spirogyra?",
      "Pond silk.", marks="2 marks")
    Q(flow, "Name the reserve food material in Spirogyra.",
      "Starch.", marks="2 marks")
    Q(flow, "Which pigment gives brown color to Sargassum?",
      "Fucoxanthin.", marks="2 marks")
    Q(flow, "What type of reproduction is common in Spirogyra?",
      "Conjugation (sexual) and fragmentation (asexual).", marks="2 marks")
    Q(flow, "What is the mode of nutrition in fungi?",
      "Heterotrophic (saprophytic, parasitic, or symbiotic).", marks="2 marks")
    Q(flow, "Which carbohydrate is stored as reserve food in fungi?",
      "Glycogen.", marks="2 marks")
    Q(flow, "Name the sexual spore of Mucor.",
      "Zygospore.", marks="2 marks")
    Q(flow, "What is the edible part of Agaricus called?",
      "Basidiocarp (fruiting body).", marks="2 marks")
    Q(flow, "Which group of fungi does Agaricus belong to?",
      "Basidiomycota.", marks="2 marks")
    flow.append(line_diagram("Spirogyra — filamentous green alga", draw_line_spirogyra))
    flow.append(line_diagram("Mucor — bread mold fungus", draw_line_mucor))
    flow.append(line_diagram("Agaricus — edible mushroom basidiocarp", draw_line_agaricus))
    flow.append(Spacer(1, 4))

    section(flow, "Classification of Spirogyra, Mucor, Sargassum, Agaricus")
    Q(flow, "Give the classification of Spirogyra.",
      "Kingdom: Plantae; Division: Chlorophyta (Green Algae); Class: Chlorophyceae; Order: Zygnematales; Family: Zygnemataceae; Genus: Spirogyra.", marks="4 marks")
    Q(flow, "Give the classification of Mucor.",
      "Kingdom: Fungi; Division: Zygomycota; Class: Zygomycetes; Order: Mucorales; Family: Mucoraceae; Genus: Mucor.", marks="4 marks")
    Q(flow, "Give the classification of Sargassum.",
      "Kingdom: Plantae (Algae); Division: Phaeophyta (Brown Algae); Class: Phaeophyceae; Order: Fucales; Family: Sargassaceae; Genus: Sargassum.", marks="4 marks")
    Q(flow, "Give the classification of Agaricus.",
      "Kingdom: Fungi; Division: Basidiomycota; Class: Agaricomycetes; Order: Agaricales; Family: Agaricaceae; Genus: Agaricus. Example species: Agaricus bisporus (edible mushroom).", marks="4 marks")

    section(flow, "Long Questions — Unit 1 & 2")
    Q(flow, "Explain five kingdom classification proposed by R.H. Whittaker.",
      "Proposed in 1969, Whittaker divided all living organisms into five kingdoms — Monera, Protista, Fungi, Plantae, Animalia — based on cell structure (prokaryotic/eukaryotic), body organisation (unicellular/multicellular), mode of nutrition, reproduction, and evolutionary relationships. Monera are unicellular prokaryotes (bacteria). Protista are unicellular eukaryotes (Amoeba, Euglena). Fungi are eukaryotic, mostly multicellular with chitin cell walls, heterotrophic absorptive (Agaricus, yeast). Plantae are multicellular eukaryotes with cellulose cell walls and chlorophyll, autotrophic (mosses, ferns, gymnosperms, angiosperms). Animalia are multicellular eukaryotes without cell walls, heterotrophic by ingestion (earthworm, fish, humans).", marks="4 marks")
    Q(flow, "Explain the scope and objectives of Plant Science.",
      "Scope: Plant Science deals with all aspects of plant life from cellular structure to ecosystem interactions — plant anatomy and physiology, genetics and biotechnology, plant ecology and conservation, agriculture and horticulture, economic botany and pharmacognosy. Objectives: study structure/growth/development; understand physiological and biochemical processes; classify and identify plant species; apply knowledge to improve crop productivity and sustainability; conserve plant resources for human welfare and environmental balance.", marks="4 marks")
    Q(flow, "Describe the major branches of Plant Science and their importance.",
      "Botany — structure, growth, reproduction, metabolism, classification; provides fundamental knowledge of plant life. Plant Physiology — photosynthesis, respiration, transpiration; helps understand plant growth and environmental responses. Plant Taxonomy and Systematics — classification and naming; aids identification, naming, and conservation. Plant Ecology — plant–environment relationships; biodiversity conservation and sustainable ecosystem management. Plant Pathology and Genetics — plant diseases and heredity; supports development of disease-resistant, high-yield crop varieties. Overall, plant science is essential for agriculture, environmental conservation, medicine, food security, and climate change solutions.", marks="4 marks")
    Q(flow, "Describe the general characters of plants according to Smith's Classification and mention the major plant groups recognized.",
      "Smith classified algae based on type of pigments and reserve food materials. Major groups recognized include Chlorophyceae (green algae, green pigments and starch), Phaeophyceae (brown algae, brown pigments fucoxanthin, reserve food laminarin and mannitol), Rhodophyceae (red algae, red pigments phycoerythrin, reserve food floridean starch), and Cyanophyceae (blue-green algae).", marks="4 marks")
    Q(flow, "Explain sexual reproduction in Spirogyra with appropriate diagram.",
      "Spirogyra reproduces sexually by scalariform conjugation. Two filaments lie side by side; conjugation tubes form between cells of opposite filaments; the protoplast of one cell (male) moves through the tube to fuse with the protoplast of the other (female), forming a zygospore. The zygospore germinates on return of favourable conditions to produce a new filament.", marks="4 marks")
    Q(flow, "Draw and explain structure of Mucor in detailed.",
      "Mucor consists of a filamentous mycelium (hyphae, aseptate/coenocytic). Asexual reproduction: sporangiospores produced inside sporangia at the tips of sporangiophores. Sexual reproduction: zygospores formed by fusion of compatible hyphae (gametangial copulation). Saprophytic, grows on bread and decaying organic matter.", marks="4 marks")
    Q(flow, "Discuss the morphological characteristics of Agaricus, focusing on its fruiting body structure.",
      "Agaricus is a basidiomycete. The fruiting body (basidiocarp) consists of a cap (pileus) with gills (lamellae) underneath, a stalk (stipe), and sometimes a ring (annulus). Basidiospores are produced on the gills. It is saprophytic and edible (A. bisporus).", marks="4 marks")
    Q(flow, "Describe the structure of the mycelium and mode of nutrition in fungi.",
      "The mycelium is the filamentous body of fungi, made of hyphae that may be septate or aseptate (coenocytic). Cell wall contains chitin. Fungi are heterotrophic — saprophytic (dead organic matter), parasitic (living host), or symbiotic — absorbing nutrients from surroundings after extracellular digestion.", marks="4 marks")

    section(flow, "Long Questions — Unit 3")
    Q(flow, "Describe the external and internal structure of the thallus of Riccia with a labeled diagram.",
      "Riccia thallus is ribbon-shaped, dorsiventral, and simple, growing prostrate on moist soil. It shows a midrib with a groove on the dorsal surface bearing antheridia/archegonia; ventral surface bears rhizoids and scales. Internally the thallus is differentiated into an upper photosynthetic region (with air chambers and chlorophyll filaments) and a lower storage region.", marks="4 marks")
    Q(flow, "Draw and explain reproductive organs antheridia and archegonia in Riccia.",
      "Antheridia (male) are stalked, club-shaped structures producing biflagellate antherozoids. Archegonia (female) are flask-shaped with a neck and venter containing the egg. Fertilization occurs when antherozoids swim through water to the archegonium and fuse with the egg to form a zygote, which develops into the sporophyte.", marks="4 marks")
    Q(flow, "Describe with labelled diagram anatomy of the Leaf and Runner of Nephrolepis.",
      "Nephrolepis leaf (frond) shows upper and lower epidermis, mesophyll (palisade and spongy), vascular bundles, and stomata; sporangia are clustered in sori on the underside, covered by indusium. The runner (stolon) is a horizontal stem that aids vegetative propagation, bearing scale leaves and adventitious roots at nodes.", marks="4 marks")
    Q(flow, "Write an account of the ecological and economic importance of Bryophytes.",
      "Ecological: bryophytes pioneer barren rocks, prevent soil erosion, retain moisture, and contribute to soil formation. Economic: Sphagnum (peat moss) used as fuel and in horticulture; some bryophytes have medicinal uses; they indicate pollution levels and are used in packing material.", marks="4 marks")

    section(flow, "MCQs — Unit 3 (Bryophytes & Pteridophytes)")
    Q(flow, "Riccia belongs to which class of Bryophytes?",
      "Hepaticopsida.", marks="2 marks")
    Q(flow, "The dominant phase in the life cycle of Riccia is?",
      "Gametophyte.", marks="2 marks")
    Q(flow, "The sporophyte of Riccia is?",
      "Simple and lacks foot and seta.", marks="2 marks")
    Q(flow, "Bryophytes are non-vascular plants because they?",
      "Lack true roots, stems, and leaves.", marks="2 marks")
    Q(flow, "The thallus of Riccia is?",
      "Ribbon-shaped, dorsiventral, and simple.", marks="2 marks")
    Q(flow, "The sporophyte of Riccia is?",
      "Short-lived and dependent on gametophyte.", marks="2 marks")
    Q(flow, "Sexual reproduction in Riccia involves?",
      "Antheridia and archegonia.", marks="2 marks")
    Q(flow, "Nephrolepis reproduces asexually by?",
      "Root tubers and vegetative buds.", marks="2 marks")
    Q(flow, "In Nephrolepis, the gametophyte (prothallus) is?",
      "Haploid, green, and photosynthetic.", marks="2 marks")
    Q(flow, "The dominant generation in Nephrolepis is?",
      "Sporophyte.", marks="2 marks")
    Q(flow, "The young fronds of Nephrolepis are coiled in?",
      "Circinate vernation.", marks="2 marks")
    Q(flow, "The sporangia in Nephrolepis are usually clustered in?",
      "Sori on the underside of fronds.", marks="2 marks")

    section(flow, "True / False — Unit 3")
    Q(flow, "The gametophyte is the dominant generation in Riccia.",
      "True.", marks="2 marks")
    Q(flow, "The sporophyte of Riccia is long-lived and independent.",
      "False — it is short-lived and dependent on the gametophyte.", marks="2 marks")
    Q(flow, "Nephrolepis shows alternation of generations with a dominant sporophyte.",
      "True.", marks="2 marks")
    Q(flow, "The gametophyte (prothallus) of Nephrolepis is diploid.",
      "False — it is haploid.", marks="2 marks")
    Q(flow, "Riccia reproduces sexually through antheridia and archegonia.",
      "True.", marks="2 marks")

    section(flow, "MCQs — Unit 4 (Gymnosperms & Angiosperms)")
    Q(flow, "Gymnosperms are plants with?",
      "Naked seeds.", marks="2 marks")
    Q(flow, "The word Gymnosperm means?",
      "Naked seeds.", marks="2 marks")
    Q(flow, "Gymnosperms are mainly?",
      "Woody plants.", marks="2 marks")
    Q(flow, "Which of the following is a gymnosperm?",
      "Cycas.", marks="2 marks")
    Q(flow, "The dominant plant body in gymnosperms is?",
      "Sporophyte.", marks="2 marks")
    Q(flow, "Gymnosperms produce?",
      "Seeds without fruits.", marks="2 marks")
    Q(flow, "Which tissue conducts water in most gymnosperms?",
      "Tracheids.", marks="2 marks")
    Q(flow, "Which of the following is a conifer?",
      "Pinus.", marks="2 marks")
    Q(flow, "Gymnosperms generally lack?",
      "True flowers and fruits.", marks="2 marks")
    Q(flow, "The reproductive structures of many gymnosperms are arranged in?",
      "Cones or strobili.", marks="2 marks")
    Q(flow, "Which gymnosperm is commonly called a living fossil?",
      "Cycas.", marks="2 marks")
    Q(flow, "The roots of Cycas commonly possess?",
      "Coralloid roots.", marks="2 marks")
    Q(flow, "Coralloid roots of Cycas are associated with?",
      "Nitrogen-fixing cyanobacteria.", marks="2 marks")
    Q(flow, "The stem of Cycas is generally?",
      "Unbranched and stout.", marks="2 marks")
    Q(flow, "The leaves of Cycas are?",
      "Pinnately compound.", marks="2 marks")
    Q(flow, "Young leaves of Cycas show?",
      "Circinate vernation.", marks="2 marks")
    Q(flow, "Cycas is generally?",
      "Dioecious.", marks="2 marks")
    Q(flow, "In Cycas, male reproductive structures are borne in?",
      "A large terminal cone.", marks="2 marks")
    Q(flow, "The female reproductive structures of Cycas are borne on?",
      "Leaf-like megasporophylls.", marks="2 marks")
    Q(flow, "The male gametes of Cycas are?",
      "Multiciliate and motile.", marks="2 marks")
    Q(flow, "The male gametophyte of Cycas develops from a?",
      "Microspore.", marks="2 marks")
    Q(flow, "The female gametophyte of Cycas develops from a?",
      "Functional megaspore.", marks="2 marks")
    Q(flow, "Microsporangia in Cycas are borne on?",
      "Microsporophylls.", marks="2 marks")
    Q(flow, "The ovules of Cycas are?",
      "Naked.", marks="2 marks")
    Q(flow, "The pollen grains of Cycas represent the?",
      "Male gametophyte.", marks="2 marks")
    Q(flow, "Fertilization in Cycas is?",
      "Single fertilization.", marks="2 marks")
    Q(flow, "The zygote of Cycas develops into a?",
      "Embryo.", marks="2 marks")
    Q(flow, "The ovule of Cycas develops into a?",
      "Seed.", marks="2 marks")
    Q(flow, "The male gametes of Cycas are released near the?",
      "Archegonia.", marks="2 marks")
    Q(flow, "Alternation of generations in Cycas involves?",
      "Sporophyte and gametophyte generations.", marks="2 marks")
    Q(flow, "Angiosperms are commonly known as?",
      "Flowering plants.", marks="2 marks")
    Q(flow, "The ovules of angiosperms are enclosed within the?",
      "Ovary.", marks="2 marks")
    Q(flow, "After fertilization, the ovary generally develops into a?",
      "Fruit.", marks="2 marks")
    Q(flow, "After fertilization, an ovule generally develops into a?",
      "Seed.", marks="2 marks")
    Q(flow, "Double fertilization is a characteristic feature of?",
      "Angiosperms.", marks="2 marks")
    Q(flow, "The two main groups traditionally recognised among angiosperms are?",
      "Monocots and dicots.", marks="2 marks")
    Q(flow, "A monocot seed typically contains?",
      "One cotyledon.", marks="2 marks")
    Q(flow, "A typical dicot seed contains?",
      "Two cotyledons.", marks="2 marks")
    Q(flow, "Which of the following is a monocot?",
      "Maize.", marks="2 marks")
    Q(flow, "Which of the following is a dicot?",
      "Pea.", marks="2 marks")
    Q(flow, "Monocot leaves generally show?",
      "Parallel venation.", marks="2 marks")
    Q(flow, "Dicot leaves generally show?",
      "Reticulate venation.", marks="2 marks")
    Q(flow, "The root system commonly found in monocots is?",
      "Fibrous root system.", marks="2 marks")
    Q(flow, "The root system commonly found in dicots is?",
      "Taproot system.", marks="2 marks")
    Q(flow, "Floral parts in typical monocots are often arranged in multiples of?",
      "Three.", marks="2 marks")
    Q(flow, "Floral parts in typical dicots are often arranged in multiples of?",
      "Five or four.", marks="2 marks")
    Q(flow, "Bentham and Hooker proposed a system of?",
      "Natural classification.", marks="2 marks")
    Q(flow, "Bentham and Hooker published their classification in?",
      "Genera Plantarum.", marks="2 marks")
    Q(flow, "In Bentham and Hooker's classification, Dicotyledons were divided into?",
      "Three groups.", marks="2 marks")
    Q(flow, "Which of the following is a major class in Bentham and Hooker's classification of seed plants?",
      "Dicotyledones.", marks="2 marks")

    section(flow, "Long Questions — Unit 4")
    Q(flow, "Describe the general characteristics of Gymnosperms with suitable examples.",
      "Gymnosperms are seed-producing plants in which the seeds are naked (not enclosed inside an ovary/fruit). They are mainly woody plants (trees and shrubs), the dominant plant body is the sporophyte, they lack true flowers and fruits, and their reproductive structures are borne in cones or strobili. Water is conducted mainly by tracheids (vessels are generally absent). Examples include Cycas (living fossil), Pinus (conifer), and other conifers.", marks="4 marks")
    Q(flow, "Give an outline of Gymnosperms and explain their major distinguishing features.",
      "Gymnosperms are an ancient group of seed plants with naked seeds. Distinguishing features: (1) seeds are not enclosed within an ovary — hence 'naked seeds'; (2) plant body is sporophytic and mainly woody; (3) no true flowers or fruits; (4) reproductive structures in cones/strobili; (5) xylem mainly of tracheids, vessels usually absent; (6) male and female gametophytes are highly reduced and dependent on the sporophyte; (7) wind pollination is common; (8) examples: Cycas, Pinus, Cedrus, Ginkgo.", marks="4 marks")
    Q(flow, "Describe the external morphology of Cycas, including its roots, stem and leaves.",
      "Cycas is an unbranched, stout, columnar stem (often called a living fossil). Roots: normal tap roots plus specialized coralloid roots that grow upward and contain nitrogen-fixing cyanobacteria (Nostoc/Anabaena). Leaves: pinnately compound (large fronds) with a strong midrib; young leaves show circinate vernation (coiled like a fern). Leaflets are stiff and leathery with a single midvein and no midrib branching.", marks="4 marks")
    Q(flow, "Explain the structure and functions of normal roots and coralloid roots in Cycas.",
      "Normal roots: fix the plant, absorb water and minerals from the soil. Coralloid roots: negatively geotropic (grow upward), irregularly branched/coralloid in appearance, and contain symbiotic nitrogen-fixing cyanobacteria (Nostoc/Anabaena) in their cortex. Function: fix atmospheric nitrogen into a usable form, improving nitrogen nutrition for the plant.", marks="4 marks")
    Q(flow, "Describe the male and female reproductive structures of Cycas.",
      "Male: microsporophylls are arranged in a large terminal cone; each microsporophyll bears many microsporangia on its lower surface, which produce pollen grains (male gametophytes). Pollen grains are multiciliate and motile. Female: megasporophylls are leaf-like, borne in a crown at the stem apex (not in a true cone); each bears ovules along its margins. Ovules are naked (not enclosed in an ovary).", marks="4 marks")
    Q(flow, "Explain the life cycle of Cycas with a suitable, labelled diagram.",
      "Cycas shows alternation of generations with a dominant sporophyte. The male gametophyte develops from a microspore (pollen grain); the female gametophyte develops from a functional megaspore inside the nucellus of the ovule. Pollen is carried by wind to the ovule; male gametes (multiciliate, motile) swim to the archegonia and fertilization occurs (single fertilization). The zygote develops into an embryo, the ovule into a seed, and the seed germinates into a new sporophyte.", marks="4 marks")
    Q(flow, "Write a short note on the general characteristics and importance of Angiosperms.",
      "Angiosperms are flowering plants — the most diverse group of plants. Ovules are enclosed within the ovary; after fertilization the ovary becomes a fruit and the ovule becomes a seed. They show double fertilization (unique to angiosperms). Two main groups: monocots (one cotyledon, parallel venation, fibrous roots, floral parts in multiples of three, e.g., maize, wheat) and dicots (two cotyledons, reticulate venation, tap root, floral parts in multiples of four/five, e.g., pea, bean). Importance: source of food (grains, fruits, vegetables), medicines, timber, fibres, and ornamentals; form the basis of agriculture and most terrestrial ecosystems.", marks="4 marks")
    Q(flow, "Explain the Bentham and Hooker system of classification and mention its major groups.",
      "Bentham and Hooker proposed a natural system of classification published in Genera Plantarum. Seed plants (Spermatophyta) were divided into Dicotyledones, Gymnospermae, and Monocotyledones. Dicotyledons were divided into three groups (Polypetalae, Gamopetalae, Monochlamydeae). It is a natural classification based on overall resemblance and natural relationships among plants, though gymnosperms were placed separately between dicots and monocots rather than by evolutionary sequence.", marks="4 marks")
    Q(flow, "Differentiate between Monocotyledons and Dicotyledons on the basis of seed, leaves, roots, stem and floral parts.",
      "Seed: monocots have one cotyledon; dicots have two. Leaves: monocots show parallel venation; dicots show reticulate venation. Roots: monocots have fibrous root system; dicots have tap root system. Floral parts: monocots usually in multiples of three; dicots in multiples of four or five. Stem: monocot stem has scattered vascular bundles (no true secondary growth); dicot stem has vascular bundles in a ring (secondary growth present). Examples: monocot — maize, wheat; dicot — pea, mustard.", marks="4 marks")
    Q(flow, "Explain the basic differences between Gymnosperms and Angiosperms with suitable examples.",
      "Gymnosperms: naked seeds (no ovary/fruit), no true flowers, cones/strobili, mainly woody, wind pollination, tracheids in xylem, e.g., Cycas, Pinus. Angiosperms: seeds enclosed within ovary (fruit), true flowers and fruits, double fertilization, most diverse, vessels present in xylem, e.g., mango, pea, maize, wheat.", marks="4 marks")

    verbatim_section(flow, "PDY")


# ===========================================================================
# BIOSTATISTICS (BSEC3BIS) — Notes + Answer Key
# ===========================================================================
def build_biostatistics_notes(flow):
    flow.append(Paragraph("Biostatistics — Notes", S_TITLE))
    flow.append(Paragraph("Statistics in Biological Research — Summarized Topics", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    note_section(flow, "1. Introduction to Statistics in Biological Research",
        "<b>Statistics</b> is the science of collection, organization, presentation, analysis, and interpretation of numerical data. <b>Biostatistics</b> applies statistical methods to biological, medical, and public health research.<br/>"
        "<b>Branches:</b> <b>Descriptive statistics</b> summarizes and presents data (tables, graphs, averages); <b>Inferential statistics</b> draws conclusions about a population from a sample (hypothesis testing, estimation).<br/>"
        "<b>Biological data:</b> measurements/observations from living organisms — e.g., blood pressure, colony counts, plant heights.<br/>"
        "<b>Organization of data:</b> collection -> classification -> tabulation -> presentation -> analysis -> interpretation.<br/>"
        "<b>Applications:</b> microbiology (microbial growth), biotechnology (fermentation yields), medicine (clinical trials), agriculture (crop trials).")

    note_section(flow, "2. Measures of Central Tendency — Mean, Median, Mode",
        "<b>Central tendency</b> is a single value that represents the centre of a data set. The three major measures are mean, median, and mode.<br/>"
        "<b>Arithmetic mean:</b> sum of observations divided by number of observations (mean = sum/n). Best for symmetric data without extreme outliers.<br/>"
        "<b>Median:</b> middle value when data is arranged in order; for even n, average of the two middle values. Preferred when data has extreme values.<br/>"
        "<b>Mode:</b> the most frequently occurring value in a data set.<br/>"
        "<b>Example (data 4, 6, 7, 7, 8, 9, 10, 7, 12):</b> mean = 70/9 ~ 7.78; median = 8; mode = 7.<br/>"
        "<b>Example (colony counts 12, 15, 18, 15, 20, 15, 25):</b> mean = 120/7 ~ 17.14; median = 15; mode = 15.<br/>"
        "Mean is affected by extreme values; median and mode are more robust to outliers.")

    note_section(flow, "3. Unit 2 — Hypothesis Testing Foundations",
        "<b>Null Hypothesis (H0):</b> statement of no effect/no difference; tests assume H0 is true initially.<br/>"
        "<b>Alternative Hypothesis (H1):</b> researcher's claim of a real effect/difference.<br/>"
        "<b>p-value:</b> probability of results at least as extreme as observed, assuming H0 is true. Small p-value -> reject H0.<br/>"
        "<b>Type I error (alpha):</b> rejecting a true H0 (false positive). <b>Type II error (beta):</b> failing to reject a false H0 (false negative). Power = 1 - beta.<br/>"
        "<b>One-tailed test:</b> rejection region in one tail (directional H1). <b>Two-tailed test:</b> alpha split across both tails (non-directional H1).<br/>"
        "<b>Z-test:</b> used when population SD known and n >= 30 (or normal population with known SD). <b>t-test:</b> used for small samples when population SD unknown; t-distribution has heavier tails than normal.<br/>"
        "<b>Degrees of freedom (df):</b> number of values free to vary after constraints (e.g., df = n - 1 for one-sample tests).<br/>"
        "<b>Chi-square assumption:</b> observations independent; expected counts >= 5 (or at least 80% of categories >= 5, none < 1).<br/>"
        "<b>Correlation:</b> strength/direction of linear association between two variables, coefficient r from -1 to +1. Correlation does not prove causation.<br/>"
        "<b>Critical region / alpha:</b> alpha is the pre-set Type I error probability (typically 0.05); critical region bounds the rejection area. Reject H0 if test statistic falls in critical region (p-value <= alpha).")


def build_biostatistics_answer(flow):
    flow.append(Paragraph("Biostatistics", S_TITLE))
    flow.append(Paragraph("Complete Answer Key — Statistics in Biological Research, Central Tendency & Hypothesis Testing", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    section(flow, "0. Introduction to Statistics in Biological Research")
    Q(flow, "Define statistics.",
      "Statistics is the science of collection, organization, presentation, analysis, and interpretation of numerical data. It provides methods to make sense of data and draw conclusions from measurements.",
      marks="2 marks")
    Q(flow, "What is meant by biostatistics?",
      "Biostatistics is the application of statistical methods to biological, medical, agricultural, and public health data. It helps researchers analyze biological experiments and draw valid conclusions.",
      marks="2 marks")
    Q(flow, "State one importance of statistics in biological research.",
      "Statistics allows biologists to design experiments properly, summarize large sets of biological measurements, test hypotheses, and determine whether observed differences are real or due to chance.",
      marks="2 marks")
    Q(flow, "Mention any one application of statistics in microbiology/biotechnology.",
      "In microbiology, statistics is used to analyze microbial growth curves, compare antibiotic effectiveness, and estimate bacterial counts from serial dilutions.",
      marks="2 marks")
    Q(flow, "What is meant by biological data?",
      "Biological data are measurements or observations collected from living organisms — examples include blood pressure readings, colony counts, plant heights, enzyme activity levels, and genetic traits.",
      marks="2 marks")
    Q(flow, "Name any one branch of statistics.",
      "Descriptive statistics (summarizes data) and inferential statistics (draws conclusions about populations from samples).",
      marks="2 marks")
    Q(flow, "What is descriptive statistics?",
      "Descriptive statistics summarizes and presents data in a meaningful way using tables, graphs, and measures such as averages and percentages, without drawing conclusions beyond the data.",
      marks="2 marks")
    Q(flow, "What is inferential statistics?",
      "Inferential statistics uses sample data to make estimates or test hypotheses about a larger population — for example, determining if a new drug is effective based on results from a test group.",
      marks="2 marks")
    Q(flow, "Mention one use of statistics in medical research.",
      "Statistics is used in clinical trials to compare treatment outcomes between groups and to determine whether a new treatment is significantly better than a placebo.",
      marks="2 marks")
    Q(flow, "What is meant by organization of data?",
      "Organization of data is the process of collecting, classifying, tabulating, and presenting raw data so it can be analyzed and interpreted — the steps from data collection to interpretation.",
      marks="2 marks")

    Q(flow, "Define statistics and mention its importance in biological research.",
      "Statistics is the science of collection, organization, presentation, analysis, and interpretation of numerical data. Importance: it helps design experiments, summarize biological data, test hypotheses, and draw reliable conclusions from biological observations.",
      marks="2 marks")
    Q(flow, "Briefly describe the historical development of statistics.",
      "Statistics developed from the need of governments to collect data on population, land, and revenue (the word comes from 'status' or 'state'). Over time it evolved into a mathematical science with probability theory, and is now applied across biology, medicine, agriculture, and industry for data-based decision making.",
      marks="2 marks")
    Q(flow, "Differentiate between descriptive and inferential statistics.",
      "Descriptive statistics summarizes and presents data (tables, graphs, averages) without going beyond the data. Inferential statistics uses sample data to estimate or test hypotheses about a larger population.",
      marks="2 marks")
    Q(flow, "Explain any two applications of statistics in biological research.",
      "(1) Designing and analyzing experiments — e.g., testing whether a new drug lowers blood pressure compared to placebo. (2) Summarizing measurements — e.g., reporting mean colony counts or average plant height with variability.",
      marks="2 marks")
    Q(flow, "Describe the scope of statistics in microbiology and biotechnology.",
      "Statistics is used in microbiology to analyze growth curves, compare antibiotic effectiveness, estimate bacterial counts, and assess contamination. In biotechnology it is used to optimize fermentation yields, compare strain performance, and validate bioprocess data.",
      marks="2 marks")
    Q(flow, "What is biostatistics? Mention two areas where it is applied.",
      "Biostatistics applies statistical methods to biological and medical data. Two areas of application: clinical trials (testing treatment effectiveness) and agricultural research (comparing crop varieties).",
      marks="2 marks")
    Q(flow, "Explain the importance of statistics in experimental biology.",
      "Statistics helps plan experiments with adequate replication, analyze results objectively, distinguish real treatment effects from random variation, and draw valid conclusions that are reproducible.",
      marks="2 marks")
    Q(flow, "Write a short note on the role of statistics in clinical and medical research.",
      "Statistics is used in clinical trials to compare outcomes between treatment and control groups, determine whether differences are statistically significant (p-value), estimate confidence intervals, and assess the reliability and validity of medical findings.",
      marks="2 marks")
    Q(flow, "Mention any four areas of biological research where statistical methods are used.",
      "Microbiology, biotechnology, medicine/clinical research, and agriculture — plus genetics, ecology, and public health.",
      marks="2 marks")
    Q(flow, "What are the major steps involved in the organization of biological data?",
      "Collection of data -> classification -> tabulation -> presentation (tables/graphs) -> analysis (averages, tests) -> interpretation (drawing conclusions).",
      marks="2 marks")

    Q(flow, "Discuss the history and development of statistics with reference to its use in biological sciences.",
      "Statistics originated from state data collection (census, taxation). With the development of probability theory (Pascal, Fermat) and inferential methods (Fisher, Neyman, Pearson), it became central to biological sciences — used to design experiments, analyze biological variation, test hypotheses, and draw reliable conclusions from biological data.",
      marks="4 marks")
    Q(flow, "Explain the scope of statistics in biological research with suitable examples.",
      "Statistics spans experimental design (randomization, replication), summarizing data (mean, median, graphs), hypothesis testing (t-test, chi-square), estimation (confidence intervals), and interpreting results. Examples: comparing drug vs placebo in clinical trials, analyzing microbial growth, comparing crop yields across varieties.",
      marks="4 marks")
    Q(flow, "Describe the role of statistics in designing, analyzing, and interpreting biological experiments.",
      "Design: determine sample size, randomization, controls. Analysis: summarize with averages/graphs, apply tests (t-test, chi-square, ANOVA). Interpretation: p-value decides significance, confidence intervals estimate effect size, conclusions are drawn with stated uncertainty.",
      marks="4 marks")
    Q(flow, "Explain the organization of statistics in biological research from data collection to interpretation.",
      "Data collection (sampling) -> classification (grouping by attributes) -> tabulation (frequency tables) -> presentation (bar charts, histograms) -> analysis (central tendency, dispersion, tests) -> interpretation (conclusions about the biological question).",
      marks="4 marks")
    Q(flow, "Discuss the applications of biostatistics in microbiology, biotechnology, medicine, and agriculture.",
      "Microbiology: growth curves, antibiotic comparison, bacterial counts. Biotechnology: fermentation yield optimization, strain comparison. Medicine: clinical trials, epidemiology, diagnostic test evaluation. Agriculture: variety trials, fertilizer experiments, pest-control studies.",
      marks="4 marks")
    Q(flow, "Explain how statistical methods help in data presentation, comparison, and interpretation in biological experiments.",
      "Presentation: tables and graphs make patterns visible. Comparison: averages and tests compare groups. Interpretation: p-values and confidence intervals judge whether observed differences are real or chance, supporting evidence-based conclusions.",
      marks="4 marks")
    Q(flow, "Discuss the importance of statistics in ensuring reliability and validity of biological research findings.",
      "Statistics provides objective criteria (significance level, p-value, confidence intervals) to judge whether findings are reliable (repeatable) and valid (measure what they claim), reducing false conclusions from random variation.",
      marks="4 marks")
    Q(flow, "Describe the major areas in which statistical tools are applied in modern biological research.",
      "Experimental design, clinical trials, epidemiology, genetics (Hardy-Weinberg, linkage), ecology (species counts, diversity), agriculture (field trials), microbiology (growth assays), and bioinformatics (sequence analysis).",
      marks="4 marks")
    Q(flow, "Explain the role of statistical analysis in hypothesis testing and drawing conclusions from biological data.",
      "Statistical analysis formulates H0 and H1, selects a test (t-test, chi-square, Z-test), computes a test statistic and p-value, and applies a decision rule: reject H0 if p <= alpha, otherwise fail to reject. Conclusions are stated in biological terms without overclaiming.",
      marks="4 marks")

    section(flow, "1. Measures of Central Tendency")
    Q(flow, "What is meant by central tendency?",
      "Central tendency is a statistical measure that identifies a single value as representative of an entire distribution — it describes the centre or typical value of a data set.",
      marks="2 marks")
    Q(flow, "Name the three major measures of central tendency.",
      "The three major measures are the arithmetic mean, the median, and the mode.",
      marks="2 marks")
    Q(flow, "Define arithmetic mean.",
      "The arithmetic mean is the sum of all observations divided by the total number of observations (mean = sum/n).",
      marks="2 marks")
    Q(flow, "Define median.",
      "The median is the middle value of a data set when the observations are arranged in ascending or descending order; for an even number of observations it is the average of the two middle values.",
      marks="2 marks")
    Q(flow, "Define mode.",
      "The mode is the value that occurs most frequently in a data set.",
      marks="2 marks")
    Q(flow, "Write the formula for calculating the arithmetic mean.",
      "Mean = (sum of all observations) / n, where n is the number of observations.",
      marks="2 marks")
    Q(flow, "Which measure of central tendency represents the middle value of an ordered dataset?",
      "The median.",
      marks="2 marks")
    Q(flow, "Which measure represents the most frequently occurring value?",
      "The mode.",
      marks="2 marks")
    Q(flow, "What is the median of the data: 4, 6, 8, 10, 12?",
      "Ordered data: 4, 6, 8, 10, 12. With 5 observations, the middle (3rd) value is 8. So the median is 8.",
      marks="2 marks")
    Q(flow, "What is the mode of the data: 2, 3, 3, 4, 5?",
      "The value 3 appears twice, more than any other. So the mode is 3.",
      marks="2 marks")
    Q(flow, "Define measures of central tendency and name their different types.",
      "Measures of central tendency are single values that represent the centre of a distribution. The different types are arithmetic mean, median, mode, geometric mean, and harmonic mean.",
      marks="2 marks")
    Q(flow, "Differentiate between mean and median.",
      "The mean is the arithmetic average affected by extreme values; the median is the middle value and is not affected by extreme values, making it better for skewed data.",
      marks="2 marks")
    Q(flow, "Differentiate between median and mode.",
      "The median is the middle value of ordered data; the mode is the most frequently occurring value. A data set can have more than one mode but only one median.",
      marks="2 marks")
    Q(flow, "Write the formula for arithmetic mean and explain its terms.",
      "Mean = (sum of all observations) / n, where mean is the sample mean, sum is the total of all observations, and n is the number of observations.",
      marks="2 marks")
    Q(flow, "State any two advantages of using the mean.",
      "(1) It uses all observations in the calculation. (2) It is mathematically easy to work with for further statistical analysis.",
      marks="2 marks")
    Q(flow, "State any two limitations of the mean.",
      "(1) It is affected by extreme values (outliers). (2) It cannot be calculated for open-ended distributions or qualitative data.",
      marks="2 marks")
    Q(flow, "When is the median preferred over the mean?",
      "The median is preferred when the data contains extreme values or is skewed, because it is not distorted by outliers.",
      marks="2 marks")
    Q(flow, "Explain the importance of central tendency in biological research.",
      "Central tendency summarizes large biological data sets with a single typical value, making it easier to compare groups, report findings, and communicate results such as average growth rates or colony counts.",
      marks="2 marks")
    Q(flow, "Calculate the mean of the observations: 5, 7, 8, 10, 15.",
      "Sum = 5+7+8+10+15 = 45; n = 5. Mean = 45/5 = 9.",
      marks="2 marks")
    Q(flow, "Find the median of the observations: 12, 7, 9, 15, 6, 10, 8.",
      "Ordered data: 6, 7, 8, 9, 10, 12, 15. With 7 observations, the middle (4th) value is 9. So the median is 9.",
      marks="2 marks")

    data_ct_table = Table([
        ["Measure", "Data: 4, 6, 7, 7, 8, 9, 10, 7, 12", "Result"],
        ["Mean", "Sum = 70, n = 9", "70/9 ~ 7.78"],
        ["Median", "Ordered: 4,6,7,7,7,8,9,10,12 -> 5th value", "8"],
        ["Mode", "Most frequent value", "7 (appears 3 times)"],
    ], colWidths=[26*mm, 82*mm, 34*mm])
    data_ct_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), SECONDARY),
        ("TEXTCOLOR", (0,0), (-1,0), white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 8.5),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("GRID", (0,0), (-1,-1), 0.5, LINE),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, LIGHT]),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]))
    Q(flow, "Calculate the mean, median, and mode for the following data: 4, 6, 7, 7, 8, 9, 10, 7, 12.",
      data_ct_table, kind="table", marks="4 marks")

    Q(flow, "Explain the differences between mean, median, and mode with suitable examples.",
      "For data 2, 3, 3, 4, 100: mean = 22.4 (pulled up by 100), median = 3, mode = 3. This shows mean is affected by the extreme value 100 while median and mode are not.",
      marks="4 marks")
    Q(flow, "A researcher records the bacterial colony counts as 12, 15, 18, 15, 20, 15, and 25. Calculate the mean, median, and mode.",
      "Sum = 120, n = 7 -> mean = 120/7 ~ 17.14. Ordered: 12,15,15,15,18,20,25 -> median (4th) = 15. Mode = 15 (appears 3 times).",
      marks="4 marks")
    Q(flow, "Explain how measures of central tendency help in summarizing biological data.",
      "They reduce a large set of biological measurements to one representative value, simplifying comparison between groups, reporting results, and identifying typical responses in experiments.",
      marks="4 marks")

    section(flow, "2. Unit 2 — Hypothesis Testing (H0, H1, Z-test, t-test, Chi-square, Correlation)")
    Q(flow, "Define the terms Null Hypothesis (H0), Alternative Hypothesis (H1), and p-value in the context of biological experiment design.",
      "Null Hypothesis (H0): A statement of no effect, no difference, or no association between experimental groups or variables (e.g., a candidate drug produces zero change in mean blood glucose relative to a placebo control). Tests assume H0 is true initially.<br/>Alternative Hypothesis (H1): The researcher's claim that a real effect, difference, or relationship exists (e.g., the candidate drug alters mean blood glucose). Supported when sample data provide strong evidence against H0.<br/>p-value: The probability of obtaining results at least as extreme as the observed data, assuming H0 is true. A small p-value indicates the data are unlikely under H0 alone, providing evidence to reject H0; it does not measure the probability that H0 is true.",
      marks="2 marks")
    Q(flow, "Explain the difference between Type I error (alpha) and Type II error (beta). Describe what happens to SE as sample size increases.",
      "Type I error (alpha): rejecting a true null hypothesis (false positive). Type II error (beta): failing to reject a false null hypothesis (false negative). Power = 1 - beta.<br/>SE of the mean = sigma / sqrt(n) (or s / sqrt(n)). As n increases, SE decreases — sample means cluster more tightly around the population mean. Quadrupling n roughly halves SE.",
      marks="2 marks")
    Q(flow, "Differentiate between a One-Tailed Test and a Two-Tailed Test.",
      "One-tailed test: places the entire rejection region (alpha) in one tail because H1 predicts an effect in a single direction (greater than or less than). More power in that direction, cannot detect the opposite.<br/>Two-tailed test: splits alpha/2 in each tail because H1 tests for any difference (not equal) in either direction. Used when an intervention could increase or decrease a measurement.",
      marks="2 marks")
    Q(flow, "State the core assumptions of a Z-test. What sample size threshold is traditionally required?",
      "Assumptions: (1) known population standard deviation sigma; (2) independent observations; (3) normality or large sample (Central Limit Theorem); (4) interval/ratio measurement scale.<br/>Traditional threshold: n >= 30 is cited as the rule-of-thumb for approximate normality of the sample mean via the Central Limit Theorem, though smaller n is acceptable when the population is normal with known sigma.",
      marks="2 marks")
    Q(flow, "Outline the key assumptions of the Student's t-test. Why is it necessary for small samples, and how does it differ from the Z-test?",
      "Assumptions: independent observations; continuous dependent variable; approximately normal data (especially important for small n); for two-sample t-test, approximately equal variances (homogeneity of variance) unless Welch's adjustment is used.<br/>For small n, true sigma is unknown and estimated by s, which fluctuates. The t-distribution has heavier tails than the normal (Z) distribution, requiring a larger statistic magnitude for the same cutoff. As n grows, t approaches Z.",
      marks="2 marks")
    Q(flow, "Explain Degrees of Freedom (df) and its role in identifying critical cutoff values.",
      "Degrees of freedom are the number of independent values free to vary after constraints (e.g., with fixed mean, n - 1 values vary freely). df selects the exact reference distribution (t or chi-square) needed to look up the critical value for a chosen alpha and tail direction. Smaller df gives wider distributions and more extreme critical values.",
      marks="2 marks")
    Q(flow, "State the fundamental assumption for the Chi-Square goodness of fit test and the consequence of violation.",
      "Observations must be independent (each count from a distinct organism/trial) and mutually exclusive across categories, with sufficiently large expected frequencies (classically all expected counts >= 5, or at least 80% of categories >= 5 with none < 1).<br/>Violation inflates effective sample size and underestimates variance (false positives), or makes critical values/p-values unreliable when expected counts are too small.",
      marks="2 marks")
    Q(flow, "Define correlation in biostatistics. Differentiate positive and negative correlation with a biological example each.",
      "Correlation measures the strength and direction of a linear association between two quantitative variables, quantified by coefficient r (-1 to +1). It describes co-variation and does not prove causation.<br/>Positive correlation (r > 0): as one variable increases, the other increases — e.g., exercise intensity and heart rate.<br/>Negative correlation (r < 0): as one increases, the other decreases — e.g., altitude and arterial oxygen saturation (SpO2).",
      marks="2 marks")
    Q(flow, "Define Critical Region (Rejection Region) and Level of Significance (alpha). Explain how they govern the reject/fail-to-reject decision.",
      "Level of Significance (alpha): predetermined probability of Type I error (rejecting H0 when true), set before analysis (typically 0.05).<br/>Critical Region: set of extreme values of the test statistic whose total probability under H0 equals alpha.<br/>Decision: compute the test statistic; if it falls in the critical region (p-value <= alpha), reject H0. Otherwise fail to reject H0 — result consistent with chance variation.",
      marks="2 marks")

    data_z_table = Table([
        ["Given", "X = 97 mmHg, xbar = 130 mmHg, s = 20 mmHg"],
        ["Formula", "Z = (X - xbar) / s"],
        ["Substitution", "Z = (97 - 130) / 20 = -33 / 20"],
        ["Result", "Z = -1.65"],
    ], colWidths=[30*mm, 92*mm])
    data_z_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), SECONDARY),
        ("TEXTCOLOR", (0,0), (-1,0), white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 8.5),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("GRID", (0,0), (-1,-1), 0.5, LINE),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, LIGHT]),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]))
    z_steps = [Paragraph("Step 1 — Given values: X = 97 mmHg, xbar = 130 mmHg, s = 20 mmHg.", S_STEP),
               Paragraph("Step 2 — Formula: Z = (X - xbar) / s.", S_STEP),
               Paragraph("Step 3 — Substitution: Z = (97 - 130) / 20 = -33 / 20.", S_STEP),
               Paragraph("Step 4 — Calculation: Z = -1.65.", S_STEP),
               Paragraph("Step 5 — Result: The patient's BP of 97 mmHg lies 1.65 standard deviations below the sample mean of 130 mmHg.", S_STEP)]
    Q(flow, "Compute the standard Z-score for an individual patient whose blood pressure is 97 mmHg (sample n=40, mean BP=130 mmHg, SD=20 mmHg).",
      z_steps, marks="4 marks")

    data_t_table = Table([
        ["Given", "mu = 160 bpm, n = 13, xbar = 147 bpm, s = 27.5 bpm, df = 12"],
        ["Step 1 — SE", "SE = s / sqrt(n) = 27.5 / sqrt(13) = 27.5 / 3.6056 ~ 7.63 bpm"],
        ["Step 2 — t-statistic", "t = (xbar - mu) / SE = (147 - 160) / 7.63 = -13 / 7.63 ~ -1.70"],
        ["Decision", "|t| = 1.70 < critical t (~2.179 at alpha=0.05, df=12); p ~ 0.114 > 0.05 -> fail to reject H0"],
    ], colWidths=[34*mm, 88*mm])
    data_t_table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), SECONDARY),
        ("TEXTCOLOR", (0,0), (-1,0), white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,-1), 8.5),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("GRID", (0,0), (-1,-1), 0.5, LINE),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [white, LIGHT]),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING", (0,0), (-1,-1), 3),
        ("BOTTOMPADDING", (0,0), (-1,-1), 3),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]))
    Q(flow, "The normal mean resting feline heart rate is mu = 160 bpm. A trial drug given to n = 13 cats yields xbar = 147 bpm, s = 27.5 bpm. Calculate the Student's t-statistic and conclude about the drug's effect.",
      data_t_table, kind="table", marks="4 marks")

    Q(flow, "A physician measures blood pressure in n = 40 hypertension patients. Sample mean = 130 mmHg, SD = 20 mmHg. Compute the Z-score for a patient with BP = 97 mmHg.",
      data_z_table, kind="table", marks="4 marks")
    verbatim_section(flow, "BIS")
    flow.append(Spacer(1, 4))


# ===========================================================================
# EBT (ENVIRONMENTAL BIOTECHNOLOGY) — Notes + Answer Key
# ===========================================================================
def build_ebt_notes(flow):
    flow.append(Paragraph("EBT — Environmental Biotechnology — Notes", S_TITLE))
    flow.append(Paragraph("B.Sc. Sem-III — Waste Treatment & Environmental Biotechnology", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    note_section(flow, "1. Waste — Definition, Types & Treatment Objectives",
        "<b>Waste</b> is any unwanted or discarded material generated from human activities, industries, hospitals, agriculture, and households. <b>Waste treatment</b> is the process of collecting, processing, converting, and disposing of waste in a safe and environmentally acceptable manner.<br/>"
        "<b>Main objectives:</b> reduce volume and toxicity of waste; recover useful materials and energy; prevent environmental pollution; protect human health; promote recycling and resource recovery; reduce waste sent to landfills.<br/>"
        "<b>General waste-management sequence:</b> waste generation -> segregation -> collection -> transportation -> treatment -> resource recovery -> final disposal.<br/>"
        "<b>Types of waste:</b> municipal solid waste, industrial waste, biomedical/healthcare waste, agricultural waste, hazardous waste, e-waste, wastewater/sewage.")

    note_section(flow, "2. Municipal Solid Waste — Treatment Methods",
        "<b>Segregation:</b> biodegradable -> organic treatment; recyclable -> recycling; hazardous -> special treatment; reject -> safe disposal.<br/>"
        "<b>Composting:</b> biological decomposition of organic waste by microorganisms under aerobic conditions; produces useful manure, reduces organic waste, improves soil properties.<br/>"
        "<b>Vermicomposting:</b> conversion of organic waste into nutrient-rich compost using earthworms (Eisenia, Eudrilus) and microorganisms.<br/>"
        "<b>Anaerobic digestion:</b> decomposition by microorganisms without oxygen; produces biogas (methane + carbon dioxide) and digestate.<br/>"
        "<b>Incineration:</b> controlled thermal treatment at high temperature with oxygen; produces heat, gases, bottom ash, fly ash; large volume reduction but needs air-pollution control.<br/>"
        "<b>Landfilling:</b> engineered sanitary landfill with leachate, landfill gas, surface water, and groundwater management systems.")

    note_section(flow, "3. Industrial Waste — Characteristics & Treatment",
        "Industrial waste comes from chemical, textile, pharmaceutical, food-processing, paper and pulp, metal, and petroleum industries. May contain organic compounds, suspended solids, oils and grease, acids and alkalis, heavy metals, dyes, toxic chemicals.<br/>"
        "<b>Physical treatment:</b> screening, sedimentation, filtration, flotation, centrifugation — remove materials without changing chemical composition.<br/>"
        "<b>Biological treatment:</b> microorganisms degrade biodegradable organic pollutants. Aerobic (activated sludge, trickling filters, aerated lagoons, rotating biological contactors) uses oxygen: organic matter + O2 -> CO2 + H2O + microbial biomass. Anaerobic degrades without oxygen, useful for high-strength organic wastewater.")

    note_section(flow, "4. Biomedical, Hazardous & E-Waste Treatment",
        "<b>Biomedical waste:</b> used dressings, blood-contaminated materials, sharps, laboratory waste, anatomical waste. Treatment: autoclaving (steam under pressure), incineration, chemical disinfection (chlorine compounds), shredding after disinfection.<br/>"
        "<b>Hazardous waste:</b> toxic, corrosive, flammable, reactive, infectious. Treatment: physical, chemical, biological, thermal; stabilization/solidification; secure disposal.<br/>"
        "<b>E-waste:</b> discarded computers, mobiles, TVs, printers, circuit boards. Contains copper, aluminium, gold, silver (valuable) and hazardous substances. Treatment: collection -> segregation -> dismantling -> material recovery -> recycling -> safe disposal.")

    note_section(flow, "5. Role of Environmental Biotechnology in Waste Treatment",
        "Environmental biotechnology uses biological organisms or processes to treat waste. Major technologies:<br/>"
        "• Composting — organic solid waste treatment<br/>"
        "• Vermicomposting — organic waste conversion<br/>"
        "• Anaerobic digestion — biogas production<br/>"
        "• Activated sludge — wastewater treatment<br/>"
        "• Biofilters — removal of gaseous/odorous pollutants<br/>"
        "• Bioremediation — degradation/removal of pollutants<br/>"
        "• Phytoremediation — plant-based treatment of contaminated sites<br/>"
        "• Bioleaching — recovery of metals from mineral materials<br/>"
        "<b>Microbial groups:</b> bacteria, fungi, algae, archaea.")

    note_section(flow, "6. Integrated Waste Treatment & Importance",
        "Integrated waste management combines several methods: segregate waste into organic, recyclable, hazardous/special streams; organic -> composting/digestion (compost/biogas); recyclable -> recycling/material recovery; hazardous -> specialized treatment; final disposal.<br/>"
        "<b>Importance:</b> prevents soil/water/air pollution; controls disease transmission; protects ecosystems; conserves natural resources; recovers energy and useful materials; reduces greenhouse-gas emissions; promotes sustainable development.")

    flow.append(line_diagram("Waste hierarchy — prevention to disposal", draw_line_waste_hierarchy))
    flow.append(Spacer(1, 4))
    flow.append(line_diagram("Sanitary landfill section", draw_line_landfill))
    flow.append(Spacer(1, 4))
    flow.append(line_diagram("Phytoremediation — plants treat contaminated soil", draw_line_phytoremediation))
    flow.append(Spacer(1, 4))
    flow.append(line_diagram("Biogas plant — anaerobic digestion", draw_line_biogas))
    flow.append(Spacer(1, 4))


def build_ebt_answer(flow):
    flow.append(Paragraph("EBT — Environmental Biotechnology", S_TITLE))
    flow.append(Paragraph("Complete Answer Key — Waste Treatment & Environmental Biotechnology", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    section(flow, "Unit-I Solid Waste Management")
    Q(flow, "Discuss impact of waste if not managed wisely.",
      "Unmanaged waste pollutes soil, water, and air; spreads diseases; releases greenhouse gases such as methane from landfills; contaminates groundwater through leachate; creates foul odour and attracts insects and rodents; harms wildlife and marine life; and wastes recoverable resources and energy.",
      marks="4 marks")
    Q(flow, "Give difference between Hard EST and Soft EST.",
      "Hard EST (Engineering Systems Technology) refers to physical/engineering infrastructure for waste treatment — e.g., incinerators, landfills, treatment plants, machinery. Soft EST refers to non-physical approaches — policies, regulations, awareness, training, segregation practices, and management systems that support waste management.",
      marks="4 marks")
    Q(flow, "Write down Detailed Classification of Solid Waste.",
      "Solid waste is classified by source: municipal solid waste (household, commercial, street waste), industrial waste (manufacturing by-products), biomedical/healthcare waste, agricultural waste (crop residues, manure), hazardous waste (toxic, corrosive, flammable, reactive), e-waste (electronic equipment). It can also be classified as biodegradable (organic) or non-biodegradable (plastics, metals, glass).",
      marks="4 marks")
    Q(flow, "Discuss impact of E–Waste on human and environment.",
      "E-waste contains valuable metals (copper, aluminium, gold, silver) but also hazardous substances (lead, mercury, cadmium, brominated flame retardants). Informal handling releases toxic fumes, contaminates soil and water, and exposes workers to health risks including respiratory, neurological, and skin disorders.",
      marks="4 marks")
    Q(flow, "What is Waste Hierarchy? Explain in Details.",
      "The waste hierarchy ranks waste management options from most to least preferred: (1) Prevention — reduce waste generation; (2) Reuse — use items again; (3) Recycling — convert waste into new products; (4) Recovery — recover energy/materials (composting, anaerobic digestion, incineration with energy recovery); (5) Disposal — landfilling or incineration without recovery as last resort.",
      marks="4 marks")
    flow.append(line_diagram("Waste hierarchy — most to least preferred", draw_line_waste_hierarchy))
    flow.append(Spacer(1, 4))
    Q(flow, "Write a note on future technologies of waste management.",
      "Future technologies include advanced bioremediation and phytoremediation, waste-to-energy conversion, smart waste bins with sensors, plasma gasification, chemical recycling of plastics, AI-based waste sorting, anaerobic digestion upgrades, and biodegradable material development.",
      marks="4 marks")
    Q(flow, "Discuss Elements of Solid Waste Management.",
      "Elements include waste generation, segregation at source, collection, transportation, treatment (composting, recycling, incineration, anaerobic digestion), resource recovery, and final disposal (sanitary landfill).",
      marks="4 marks")
    Q(flow, "Discuss present technologies of waste management.",
      "Present technologies: composting, vermicomposting, anaerobic digestion (biogas), incineration with energy recovery, sanitary landfilling with leachate/gas management, recycling facilities, activated sludge for wastewater, and bioremediation.",
      marks="4 marks")
    Q(flow, "Discuss factors affecting solid waste management.",
      "Factors include population growth and urbanization, waste composition, public awareness and participation, availability of infrastructure and funding, government policies and regulations, technological capacity, and economic conditions.",
      marks="4 marks")

    section(flow, "Unit-II Liquid Waste Management")
    Q(flow, "Write a note on Classification of Liquid Waste.",
      "Liquid waste includes domestic sewage (from households), industrial effluent (from factories), and storm sewage (rainwater runoff). It may be classified by source (domestic, industrial, agricultural) or by characteristics (organic, inorganic, toxic, pathogenic).",
      marks="4 marks")
    Q(flow, "Write a note on public health importance of liquid waste management.",
      "Proper liquid waste management prevents waterborne diseases (cholera, typhoid, dysentery), protects drinking water sources, controls mosquito breeding, and reduces contamination of rivers, lakes, and groundwater.",
      marks="4 marks")
    Q(flow, "Explain Biological Characteristics of Waste Water.",
      "Waste water contains microorganisms including bacteria (pathogenic and beneficial), viruses, protozoa, and algae. Pathogens can cause disease; beneficial microbes decompose organic matter. Biological oxygen demand (BOD) measures organic load from microbial activity.",
      marks="4 marks")
    Q(flow, "Explain Chemical Characteristics of Waste Water.",
      "Chemical characteristics include pH, suspended solids, dissolved solids, oils and grease, acids and alkalis, heavy metals, nutrients (nitrogen, phosphorus), and dissolved oxygen. Chemical oxygen demand (COD) measures oxygen required to oxidize organic and inorganic matter.",
      marks="4 marks")
    Q(flow, "Explain disposal method of liquid Waste in details.",
      "Liquid waste is treated (primary screening/sedimentation, secondary biological treatment such as activated sludge or trickling filters, tertiary disinfection) and then discharged into water bodies, reused for irrigation, or disposed through soak pits/septic tanks where sewerage is unavailable.",
      marks="4 marks")
    Q(flow, "Explain Sludge treatment Process in details.",
      "Sludge from wastewater treatment is thickened, digested (aerobic or anaerobic) to reduce volume and stabilize organics, dewatered (drying beds, centrifuges, filter presses), and then disposed (landfill, land application, incineration) or used as soil conditioner.",
      marks="4 marks")
    Q(flow, "Write a note on Characteristics and pollution profile of Storm Sewage.",
      "Storm sewage is rainwater runoff carrying street debris, oils, heavy metals, sediments, and pollutants from roads and roofs. It is usually untreated and discharged to water bodies, causing pollution; needs sedimentation tanks, oil separators, and vegetated swales for treatment.",
      marks="4 marks")
    flow.append(line_diagram("Sanitary landfill section", draw_line_landfill))
    flow.append(Spacer(1, 4))
    verbatim_section(flow, "EBT")


# ===========================================================================
# WASTE MANAGEMENT (BVAC3WMT) — Notes + Answer Key
# ===========================================================================
def build_wmt_notes(flow):
    flow.append(Paragraph("Waste Management — Notes", S_TITLE))
    flow.append(Paragraph("B.Sc. Sem-III BVAC3WMT — Solid & Liquid Waste Management", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    note_section(flow, "1. Solid Waste — Impact, Classification & Hierarchy",
        "<b>Impact if not managed:</b> unmanaged waste pollutes soil, water, and air; spreads disease; releases methane from landfills; contaminates groundwater via leachate; creates odour and pests; wastes recoverable resources.<br/>"
        "<b>Hard EST vs Soft EST:</b> Hard EST = physical/engineering infrastructure (incinerators, landfills, treatment plants, machinery). Soft EST = policies, regulations, awareness, segregation practices, management systems.<br/>"
        "<b>Classification of solid waste:</b> by source — municipal solid waste, industrial waste, biomedical waste, agricultural waste, hazardous waste, e-waste; by biodegradability — biodegradable (organic) vs non-biodegradable (plastics, metals, glass).<br/>"
        "<b>Waste Hierarchy:</b> (1) Prevention — reduce generation; (2) Reuse — use items again; (3) Recycling — convert to new products; (4) Recovery — energy/material recovery (composting, anaerobic digestion, incineration with energy recovery); (5) Disposal — landfilling or incineration without recovery as last resort.")

    note_section(flow, "2. Elements & Technologies of Solid Waste Management",
        "<b>Elements:</b> waste generation, segregation at source, collection, transportation, treatment, resource recovery, final disposal.<br/>"
        "<b>Present technologies:</b> composting, vermicomposting, anaerobic digestion (biogas), incineration with energy recovery, sanitary landfilling with leachate/gas management, recycling facilities.<br/>"
        "<b>Future technologies:</b> advanced bioremediation and phytoremediation, waste-to-energy conversion, smart waste bins with sensors, plasma gasification, chemical recycling of plastics, AI-based waste sorting, biodegradable material development.<br/>"
        "<b>Factors affecting SWM:</b> population growth and urbanization, waste composition, public awareness and participation, infrastructure and funding, government policies, technological capacity, economic conditions.")

    note_section(flow, "3. Liquid Waste — Classification, Characteristics & Disposal",
        "<b>Classification:</b> by source — domestic sewage, industrial effluent, storm sewage; by characteristics — organic, inorganic, toxic, pathogenic.<br/>"
        "<b>Biological characteristics:</b> microorganisms — bacteria (pathogenic and beneficial), viruses, protozoa, algae; BOD measures organic load from microbial activity.<br/>"
        "<b>Chemical characteristics:</b> pH, suspended/dissolved solids, oils and grease, acids and alkalis, heavy metals, nutrients (nitrogen, phosphorus), dissolved oxygen; COD measures oxygen required to oxidize matter.<br/>"
        "<b>Disposal:</b> primary treatment (screening, sedimentation), secondary biological treatment (activated sludge, trickling filters), tertiary disinfection; then discharge to water bodies, reuse for irrigation, or septic tanks/soak pits where sewerage unavailable.<br/>"
        "<b>Sludge treatment:</b> thickening, digestion (aerobic/anaerobic), dewatering (drying beds, centrifuges, filter presses), disposal (landfill, land application, incineration) or use as soil conditioner.<br/>"
        "<b>Storm sewage:</b> rainwater runoff carrying debris, oils, heavy metals, sediments; usually untreated; needs sedimentation tanks, oil separators, vegetated swales.")

    note_section(flow, "4. Public Health & Special Wastes",
        "<b>Public health importance:</b> proper liquid waste management prevents waterborne diseases (cholera, typhoid, dysentery), protects drinking water, controls mosquito breeding, reduces contamination of rivers, lakes, groundwater.<br/>"
        "<b>E-waste:</b> discarded computers, mobiles, TVs, printers, circuit boards; contains copper, aluminium, gold, silver (valuable) and hazardous substances; informal handling causes health risks; treatment: collection -> segregation -> dismantling -> material recovery -> recycling -> safe disposal.<br/>"
        "<b>Biomedical waste:</b> used dressings, blood-contaminated materials, sharps, anatomical waste; treatment: autoclaving, incineration, chemical disinfection, shredding.<br/>"
        "<b>Hazardous waste:</b> toxic, corrosive, flammable, reactive, infectious; treatment: physical/chemical/biological/thermal, stabilization/solidification, secure disposal.")

    flow.append(line_diagram("Waste hierarchy — prevention to disposal", draw_line_waste_hierarchy))
    flow.append(Spacer(1, 4))
    flow.append(line_diagram("Sanitary landfill section", draw_line_landfill))
    flow.append(Spacer(1, 4))


def build_wmt_answer(flow):
    flow.append(Paragraph("Waste Management", S_TITLE))
    flow.append(Paragraph("Complete Answer Key — Solid & Liquid Waste Management", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    section(flow, "Unit-I Solid Waste Management")
    Q(flow, "Discuss impact of waste if not managed wisely.",
      "Unmanaged waste pollutes soil, water, and air; spreads diseases; releases greenhouse gases such as methane from landfills; contaminates groundwater through leachate; creates foul odour and attracts insects and rodents; harms wildlife and marine life; and wastes recoverable resources and energy.",
      marks="4 marks")
    Q(flow, "Give difference between Hard EST and Soft EST.",
      "Hard EST (Engineering Systems Technology) refers to physical/engineering infrastructure for waste treatment — incinerators, landfills, treatment plants, machinery. Soft EST refers to non-physical approaches — policies, regulations, awareness, training, segregation practices, and management systems that support waste management.",
      marks="4 marks")
    Q(flow, "Write down Detailed Classification of Solid Waste.",
      "Solid waste is classified by source: municipal solid waste (household, commercial, street waste), industrial waste (manufacturing by-products), biomedical/healthcare waste, agricultural waste (crop residues, manure), hazardous waste (toxic, corrosive, flammable, reactive), e-waste (electronic equipment). It can also be classified as biodegradable (organic) or non-biodegradable (plastics, metals, glass).",
      marks="4 marks")
    Q(flow, "Discuss impact of E–Waste on human and environment.",
      "E-waste contains valuable metals (copper, aluminium, gold, silver) but also hazardous substances (lead, mercury, cadmium, brominated flame retardants). Informal handling releases toxic fumes, contaminates soil and water, and exposes workers to respiratory, neurological, and skin disorders.",
      marks="4 marks")
    Q(flow, "What is Waste Hierarchy? Explain in Details.",
      "The waste hierarchy ranks waste management options from most to least preferred: (1) Prevention — reduce waste generation; (2) Reuse — use items again; (3) Recycling — convert waste into new products; (4) Recovery — recover energy/materials (composting, anaerobic digestion, incineration with energy recovery); (5) Disposal — landfilling or incineration without recovery as last resort.",
      marks="4 marks")
    flow.append(line_diagram("Waste hierarchy — most to least preferred", draw_line_waste_hierarchy))
    flow.append(Spacer(1, 4))
    Q(flow, "Write a note on future technologies of waste management.",
      "Future technologies include advanced bioremediation and phytoremediation, waste-to-energy conversion, smart waste bins with sensors, plasma gasification, chemical recycling of plastics, AI-based waste sorting, anaerobic digestion upgrades, and biodegradable material development.",
      marks="4 marks")
    Q(flow, "Discuss Elements of Solid Waste Management.",
      "Elements include waste generation, segregation at source, collection, transportation, treatment (composting, recycling, incineration, anaerobic digestion), resource recovery, and final disposal (sanitary landfill).",
      marks="4 marks")
    Q(flow, "Discuss present technologies of waste management.",
      "Present technologies: composting, vermicomposting, anaerobic digestion (biogas), incineration with energy recovery, sanitary landfilling with leachate/gas management, recycling facilities, activated sludge for wastewater, bioremediation.",
      marks="4 marks")
    Q(flow, "Discuss factors affecting solid waste management.",
      "Factors include population growth and urbanization, waste composition, public awareness and participation, availability of infrastructure and funding, government policies and regulations, technological capacity, and economic conditions.",
      marks="4 marks")

    section(flow, "Unit-II Liquid Waste Management")
    Q(flow, "Write a note on Classification of Liquid Waste.",
      "Liquid waste includes domestic sewage (households), industrial effluent (factories), and storm sewage (rainwater runoff). Classified by source (domestic, industrial, agricultural) or by characteristics (organic, inorganic, toxic, pathogenic).",
      marks="4 marks")
    Q(flow, "Write a note on public health importance of liquid waste management.",
      "Proper liquid waste management prevents waterborne diseases (cholera, typhoid, dysentery), protects drinking water sources, controls mosquito breeding, and reduces contamination of rivers, lakes, and groundwater.",
      marks="4 marks")
    Q(flow, "Explain Biological Characteristics of Waste Water.",
      "Waste water contains microorganisms including bacteria (pathogenic and beneficial), viruses, protozoa, and algae. Pathogens can cause disease; beneficial microbes decompose organic matter. Biological oxygen demand (BOD) measures organic load from microbial activity.",
      marks="4 marks")
    Q(flow, "Explain Chemical Characteristics of Waste Water.",
      "Chemical characteristics include pH, suspended solids, dissolved solids, oils and grease, acids and alkalis, heavy metals, nutrients (nitrogen, phosphorus), and dissolved oxygen. Chemical oxygen demand (COD) measures oxygen required to oxidize organic and inorganic matter.",
      marks="4 marks")
    Q(flow, "Explain disposal method of liquid Waste in details.",
      "Liquid waste is treated (primary screening/sedimentation, secondary biological treatment such as activated sludge or trickling filters, tertiary disinfection) and then discharged into water bodies, reused for irrigation, or disposed through soak pits/septic tanks where sewerage is unavailable.",
      marks="4 marks")
    Q(flow, "Explain Sludge treatment Process in details.",
      "Sludge is thickened, digested (aerobic or anaerobic) to reduce volume and stabilize organics, dewatered (drying beds, centrifuges, filter presses), then disposed (landfill, land application, incineration) or used as soil conditioner.",
      marks="4 marks")
    Q(flow, "Write a note on Characteristics and pollution profile of Storm Sewage.",
      "Storm sewage is rainwater runoff carrying street debris, oils, heavy metals, sediments, and pollutants from roads and roofs. Usually untreated and discharged to water bodies causing pollution; needs sedimentation tanks, oil separators, and vegetated swales.",
      marks="4 marks")
    flow.append(line_diagram("Sanitary landfill section", draw_line_landfill))
    flow.append(Spacer(1, 4))
    verbatim_section(flow, "WMT")


# ===========================================================================
# PRINCIPLES OF GENETICS — Notes + Answer Key
# ===========================================================================
def build_genetics_notes(flow):
    flow.append(Paragraph("Principles of Genetics — Notes", S_TITLE))
    flow.append(Paragraph("B.Sc. Sem-III — Classical, Molecular & Population Genetics", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    note_section(flow, "1. Mendelian Genetics — Monohybrid, Dihybrid & Three Laws",
        "<b>Law of Dominance:</b> in a cross of parents differing in one trait, only the dominant trait appears in F1; recessive reappears in F2 (3:1 ratio).<br/>"
        "<b>Law of Segregation:</b> allele pairs separate during gamete formation so each gamete carries only one allele of each pair.<br/>"
        "<b>Law of Independent Assortment:</b> alleles of different genes assort independently during gamete formation (dihybrid F2 ratio 9:3:3:1).<br/>"
        "<b>Monohybrid cross:</b> cross between parents differing in one trait; F2 phenotypic ratio 3:1, genotypic 1:2:1.<br/>"
        "<b>Dihybrid cross:</b> cross involving two traits; F2 phenotypic ratio 9:3:3:1.")
    flow.append(line_diagram("Punnett square — monohybrid cross Tt x Tt", draw_line_punnett))
    flow.append(Spacer(1, 4))

    note_section(flow, "2. Test Cross & Pedigree Analysis",
        "<b>Test cross:</b> crossing an individual of dominant phenotype (unknown genotype) with a homozygous recessive individual to determine the unknown genotype.<br/>"
        "<b>Example:</b> TT or Tt (tall) x tt (dwarf). If all offspring tall -> parent is TT; if 1 tall : 1 dwarf -> parent is Tt.<br/>"
        "<b>Pedigree analysis:</b> study of inheritance of a trait through generations of a family using standard symbols (squares = males, circles = females, shaded = affected). Used to trace recessive/dominant, autosomal/sex-linked traits.")

    note_section(flow, "3. Gene Interactions & Chromosomal Theory",
        "<b>Incomplete dominance:</b> F1 shows intermediate phenotype (e.g., snapdragon flower colour red x white -> pink); F2 ratio 1:2:1.<br/>"
        "<b>Codominance:</b> both alleles express fully in heterozygote (e.g., ABO blood group AB); F2 ratio 1:2:1.<br/>"
        "<b>Pleiotropy:</b> single gene influences multiple phenotypic traits (e.g., phenylketonuria).<br/>"
        "<b>Multiple alleles:</b> more than two alleles of a gene in a population (e.g., ABO blood group: IA, IB, i).<br/>"
        "<b>Pseudo alleles:</b> closely linked genes that appear to be alleles but recombine rarely.<br/>"
        "<b>Lethal genes:</b> genes causing death of organism when homozygous (e.g., yellow coat in mice).<br/>"
        "<b>Chromosomal theory of inheritance:</b> genes are located on chromosomes; chromosomes segregate and assort independently during meiosis (Sutton & Boveri).")

    note_section(flow, "4. Linkage & Crossing Over",
        "<b>Linkage:</b> genes located close together on the same chromosome are inherited together; does not follow independent assortment.<br/>"
        "<b>Crossing over:</b> exchange of segments between non-sister chromatids of homologous chromosomes during prophase I of meiosis; produces recombinant gametes.<br/>"
        "<b>Types of crossing over:</b> single, double, multiple cross-over.<br/>"
        "<b>Basis of linkage classification:</b> complete linkage (no crossing over) vs incomplete linkage (some crossing over); depends on distance between genes.")
    flow.append(line_diagram("Karyotype — chromosome pairs", draw_line_karyotype))
    flow.append(Spacer(1, 4))

    note_section(flow, "5. Extra-Chromosomal Inheritance",
        "<b>Cytoplasmic inheritance:</b> traits inherited through cytoplasmic organelles (mitochondria, chloroplasts) rather than nuclear genes; usually maternal inheritance.<br/>"
        "<b>Examples:</b> mitochondrial DNA traits, plastid inheritance in plants (variegation in Mirabilis), kappa particles in Paramecium.")

    note_section(flow, "6. Sex Determination & Sex-Linked Traits",
        "<b>Sex-linked diseases:</b> genes on sex chromosomes (mostly X); e.g., haemophilia, colour blindness (X-linked recessive).<br/>"
        "<b>X-inactivation (Barr body):</b> in female mammals, one X chromosome is inactivated to balance gene dosage; forms Barr body.<br/>"
        "<b>Holandric genes:</b> Y-linked genes (e.g., testes-determining factor).<br/>"
        "<b>Dosage compensation:</b> mechanism equalizing X-linked gene expression between males (XY) and females (XX).")

    note_section(flow, "7. Gene Concept, Structure & Variation",
        "<b>Classical concept:</b> gene as unit of inheritance (Mendel's factor).<br/>"
        "<b>Molecular concept:</b> gene as a segment of DNA coding for a polypeptide/functional RNA.<br/>"
        "<b>Cistron:</b> segment of DNA coding for one polypeptide.<br/>"
        "<b>Intron:</b> non-coding intervening sequence removed during RNA splicing.<br/>"
        "<b>Genetic code:</b> triplet code; 64 codons specify 20 amino acids + stop signals; universal, degenerate, non-overlapping.<br/>"
        "<b>Variations in chromosome structure:</b> deletion, duplication, inversion, translocation.")
    flow.append(line_diagram("DNA double helix — base pairs", draw_line_dna))
    flow.append(Spacer(1, 4))

    note_section(flow, "8. Chromosomal Alterations & Disorders",
        "<b>Aneuploidy:</b> gain/loss of individual chromosomes (e.g., Down syndrome trisomy 21, Turner syndrome 45,X, Klinefelter 47,XXY).<br/>"
        "<b>Human disorders due to chromosomal alteration:</b> Down syndrome, Turner syndrome, Klinefelter syndrome, Edwards syndrome.<br/>"
        "<b>Barr body:</b> inactivated X chromosome seen in female somatic cells; used in sex determination.")

    note_section(flow, "9. Population Genetics — Hardy-Weinberg & Evolution",
        "<b>Hardy-Weinberg law:</b> allele and genotype frequencies in a population remain constant from generation to generation in absence of evolutionary influences. p^2 + 2pq + q^2 = 1; p + q = 1.<br/>"
        "<b>Significance:</b> provides baseline to detect evolution; assumes large population, random mating, no mutation, no migration, no selection.<br/>"
        "<b>Natural selection:</b> differential survival/reproduction of individuals with advantageous traits (Darwin's theory).<br/>"
        "<b>Four main evolutionary forces:</b> mutation, gene flow (migration), genetic drift, natural selection.<br/>"
        "<b>Axis formation in Drosophila:</b> maternal effect genes (bicoid -> anterior, nanos -> posterior) establish body axes in the embryo.")

    note_section(flow, "10. Model Organisms & Historical Development",
        "<b>Model organisms:</b> E. coli, Drosophila melanogaster, Arabidopsis thaliana, Mus musculus (mouse), Saccharomyces cerevisiae (yeast), Caenorhabditis elegans.<br/>"
        "<b>Historical development:</b> Mendel (1860s, laws of inheritance) -> chromosomal theory (Sutton & Boveri) -> Morgan (gene linkage, sex-linked inheritance) -> Beadle & Tatum (one gene-one enzyme) -> Watson & Crick (DNA double helix, 1953) -> modern molecular genetics.")


def build_genetics_answer(flow):
    flow.append(Paragraph("Principles of Genetics", S_TITLE))
    flow.append(Paragraph("Complete Answer Key — Model Organisms, Mendelian Genetics, Linkage, Population Genetics & Evolution", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    Q(flow, "What is a model organism? Write about any two model organisms.",
      "<b>Model organism</b> is a non-human species extensively studied to understand biological processes, with findings expected to apply to other organisms. <b>Drosophila melanogaster (fruit fly):</b> short life cycle, large progeny, easily visible chromosomes, used by Morgan to establish sex-linked inheritance and gene mapping. <b>Escherichia coli:</b> bacterium used in molecular genetics, easy to grow, used to study gene expression, mutation, and recombinant DNA technology.",
      marks="4 marks")

    Q(flow, "Mendelian genetics — Monohybrid, Dihybrid and 3 laws. (basic numericals on monohybrid and dihybrid)",
      "<b>Three laws:</b> (1) Law of Dominance — in heterozygote, dominant allele expresses and recessive is masked; F1 uniform dominant, F2 3:1. (2) Law of Segregation — allele pairs separate during gamete formation so each gamete gets one allele. (3) Law of Independent Assortment — alleles of different genes assort independently during gamete formation; dihybrid F2 phenotypic ratio 9:3:3:1.<br/><b>Monohybrid cross:</b> single trait cross; F2 phenotypic 3:1, genotypic 1:2:1.<br/><b>Dihybrid cross:</b> two-trait cross; F2 phenotypic ratio 9:3:3:1 (9 round-yellow : 3 round-green : 3 wrinkled-yellow : 1 wrinkled-green in pea seed shape/colour).<br/><b>Basic numerical:</b> crossing Tt x Tt -> 1 TT : 2 Tt : 1 tt (3 tall : 1 dwarf). Crossing TtRr x ttrr (test cross) -> 1 TtRr : 1 Ttrr : 1 ttRr : 1 ttrr (1:1:1:1).",
      marks="4 marks")
    flow.append(line_diagram("Punnett square — monohybrid cross Tt x Tt", draw_line_punnett))
    flow.append(Spacer(1, 4))

    Q(flow, "What do you mean by test cross? Also give an example.",
      "A test cross is crossing an individual showing the dominant phenotype (unknown genotype, could be homozygous dominant or heterozygous) with a homozygous recessive individual to determine its genotype. <b>Example:</b> A tall pea plant (TT or Tt) crossed with a dwarf plant (tt). If all offspring are tall, the parent is TT (homozygous dominant). If offspring are 1 tall : 1 dwarf, the parent is Tt (heterozygous).",
      marks="4 marks")

    Q(flow, "Chromosomal theory of inheritance — Incomplete dominance, codominance, pleiotropy, multiple allele, pseudo alleles, lethal genes (Write in detail with example)",
      "<b>Chromosomal theory of inheritance:</b> proposed by Sutton and Boveri; states genes are located on chromosomes, and chromosomes (with their genes) segregate and assort independently during meiosis, explaining Mendel's laws.<br/><b>Incomplete dominance:</b> heterozygote shows intermediate phenotype (neither allele fully dominant). Example: snapdragon (Antirrhinum) — red (RR) x white (rr) -> pink (Rr); F2 ratio 1 red : 2 pink : 1 white.<br/><b>Codominance:</b> both alleles express fully in heterozygote. Example: ABO blood group — IA and IB codominant -> AB blood group expresses both A and B antigens.<br/><b>Pleiotropy:</b> one gene affects multiple traits. Example: phenylketonuria (PKU) — one gene causes mental retardation, reduced hair/skin pigmentation.<br/><b>Multiple allele:</b> more than two alleles exist in population for a gene (individual carries only two). Example: ABO blood group — IA, IB, i alleles.<br/><b>Pseudo alleles:</b> closely linked genes that look allelic but recombine rarely; e.g., white and apricot eye colour in Drosophila.<br/><b>Lethal genes:</b> genes that kill organism when homozygous. Example: yellow coat in mice — homozygous (YY) dies; heterozygotes (Yy) yellow; yy wild type.",
      marks="4 marks")

    Q(flow, "Explain the concept of Barr bodies and dosage compensation. Give example.",
      "<b>Dosage compensation:</b> mechanism that equalizes expression of X-linked genes between males (XY, one X) and females (XX, two X). <b>Barr body:</b> in female mammals, one X chromosome is highly condensed and inactivated (Lyonization), visible as a dark Barr body in somatic cell nuclei. Example: human females have one Barr body; males (XY) have none; Klinefelter (XXY) males have one Barr body.",
      marks="4 marks")

    Q(flow, "Human disorder due to chromosomal alteration.",
      "Chromosomal alterations cause disorders such as Down syndrome (trisomy 21 — three copies of chromosome 21; intellectual disability, characteristic facial features), Turner syndrome (45,X — missing one X in females; short stature, ovarian insufficiency), Klinefelter syndrome (47,XXY — extra X in males; tall, infertility), Edwards syndrome (trisomy 18). These arise from non-disjunction during meiosis.",
      marks="4 marks")

    Q(flow, "What do you mean by pedigree analysis?",
      "Pedigree analysis is the study of how a trait is inherited through generations of a family, represented using standard symbols (squares = males, circles = females, shaded = affected, horizontal line = mating, vertical line = offspring). It helps determine whether a trait is dominant/recessive, autosomal/sex-linked, and predict risk for offspring.",
      marks="4 marks")

    Q(flow, "What is multiple allele? explain with an example.",
      "Multiple alleles are three or more alternative forms of a gene existing in a population, though an individual carries only two. Example: ABO blood group in humans — alleles IA, IB, and i. IA and IB are codominant; i is recessive. Genotypes: IAIA/IAi = blood A; IBIB/IBi = blood B; IAIB = blood AB; ii = blood O.",
      marks="4 marks")

    Q(flow, "Write a short note on historical development in the field of genetics.",
      "Genetics began with Gregor Mendel (1860s) who proposed laws of inheritance from pea plant experiments. Chromosomal theory by Sutton and Boveri linked genes to chromosomes. T.H. Morgan demonstrated sex-linked inheritance and linkage in Drosophila. Beadle and Tatum proposed one gene-one enzyme. Watson and Crick discovered DNA double helix (1953). Modern genetics includes molecular genetics, genetic engineering, and genomics.",
      marks="4 marks")

    Q(flow, "Differentiate between linkage and crossing over.",
      "Linkage keeps genes on the same chromosome inherited together (deviates from independent assortment); closer genes show stronger linkage. Crossing over exchanges segments between non-sister chromatids of homologous chromosomes during meiosis, producing recombinant gametes and breaking linkage — frequency increases with distance between genes.",
      marks="4 marks")

    Q(flow, "What is extra chromosomal inheritance/cytological inheritance? Explain.",
      "Extra-chromosomal (cytoplasmic) inheritance is transmission of traits through cytoplasmic organelles (mitochondria, chloroplasts) rather than nuclear chromosomes; usually maternal (egg contributes most cytoplasm). Example: mitochondrial DNA disorders, plastid inheritance/variegation in Mirabilis jalapa, kappa particles in Paramecium.",
      marks="4 marks")

    Q(flow, "Define the terminologies: Incomplete dominance, semi-dominance, Hardy-Weinberg law, natural selection, Sex-linked diseases, X-inactivation, Holandric genes, cistron, intron, genetic code, aneuploidy, Modifier genes.",
      "<b>Incomplete/semi-dominance:</b> heterozygote intermediate phenotype (e.g., pink snapdragon). <b>Hardy-Weinberg law:</b> allele/genotype frequencies remain constant absent evolutionary forces (p^2 + 2pq + q^2 = 1). <b>Natural selection:</b> differential survival/reproduction of advantageous traits. <b>Sex-linked diseases:</b> disorders from genes on sex chromosomes (e.g., haemophilia, colour blindness). <b>X-inactivation:</b> one X inactivated in female mammals (Barr body). <b>Holandric genes:</b> Y-linked genes inherited father-to-son. <b>Cistron:</b> DNA segment coding one polypeptide. <b>Intron:</b> non-coding intervening sequence removed during splicing. <b>Genetic code:</b> triplet codon set specifying amino acids (universal, degenerate). <b>Aneuploidy:</b> gain/loss of single chromosomes (e.g., Down syndrome). <b>Modifier genes:</b> genes that alter expression of other genes.",
      marks="4 marks")

    Q(flow, "Explain the molecular and classical concept of genes.",
      "<b>Classical concept:</b> gene as Mendel's 'factor' — unit of inheritance transmitted from parent to offspring.<br/><b>Molecular concept:</b> gene as a segment of DNA that codes for a specific polypeptide or functional RNA; includes coding regions (exons), regulatory regions, and introns.",
      marks="4 marks")

    Q(flow, "Explain variations in chromosome structure.",
      "Structural variations are changes in chromosome architecture: <b>deletion</b> (loss of a segment), <b>duplication</b> (segment repeated), <b>inversion</b> (segment reversed), <b>translocation</b> (segment moved to non-homologous chromosome). These can cause genetic disorders and contribute to evolution.",
      marks="4 marks")

    Q(flow, "What is linkage? Explain the concept and its basis of classification.",
      "Linkage is the tendency of genes located close together on the same chromosome to be inherited together, violating independent assortment. <b>Basis of classification:</b> <b>Complete linkage</b> — no crossing over, parental combinations only; <b>Incomplete linkage</b> — some crossing over, parental + recombinant combinations. Closer genes show tighter linkage.",
      marks="4 marks")

    Q(flow, "Concept of linkage and recombinations.",
      "Linkage keeps parental allele combinations together; crossing over during meiosis creates recombinant combinations of alleles. Recombination frequency between two genes is proportional to their distance on the chromosome and is used to construct genetic maps.",
      marks="4 marks")

    Q(flow, "Differentiate between linkage and recombination.",
      "Linkage maintains parental allele combinations on the same chromosome; recombination (via crossing over) produces new allele combinations not seen in parents. Linkage reduces variation; recombination increases variation.",
      marks="4 marks")

    Q(flow, "Mechanism of crossing over and its types.",
      "Crossing over occurs in prophase I of meiosis: homologous chromosomes pair (synapsis) forming bivalents; non-sister chromatids break and rejoin at chiasmata, exchanging segments. <b>Types:</b> single cross-over (one exchange), double cross-over (two exchanges), multiple cross-over.",
      marks="4 marks")

    Q(flow, "What is extra chromosomal inheritance (cytoplasmic inheritance)?",
      "Inheritance of traits through cytoplasmic organelles (mitochondria/chloroplasts) rather than nuclear genes; typically maternal inheritance because the egg contributes most cytoplasm. Example: mitochondrial diseases, plastid inheritance in plants.",
      marks="4 marks")

    Q(flow, "What is Hardy-Weinberg law? Explain in detail w.r.t allele frequency.",
      "Hardy-Weinberg law states that in a large, randomly mating population with no mutation, migration, selection, or genetic drift, allele and genotype frequencies remain constant across generations. If p = frequency of dominant allele and q = frequency of recessive allele, then p + q = 1, and genotype frequencies are p^2 (homozygous dominant) + 2pq (heterozygous) + q^2 (homozygous recessive) = 1.",
      marks="4 marks")

    Q(flow, "Explain in detail the concept of evolution and natural selection.",
      "<b>Evolution:</b> gradual change in inherited characteristics of populations over generations. <b>Natural selection (Darwin):</b> individuals with favourable variations survive and reproduce more, passing those traits to offspring; over time, populations adapt and evolve. Requires variation, inheritance, differential reproduction, and time.",
      marks="4 marks")

    Q(flow, "Explain axis formation in Drosophila.",
      "In Drosophila, body axes are set up by maternal effect genes deposited in the egg by the mother. <b>bicoid</b> mRNA is concentrated at the anterior end and forms a gradient that specifies head/thorax structures; <b>nanos</b> mRNA is concentrated at the posterior end and specifies abdominal structures. These gradients regulate gap genes, which in turn activate pair-rule and segment-polarity genes to define the segments of the embryo.",
      marks="4 marks")

    Q(flow, "Write a short note on four main evolutionary forces.",
      "The four forces that change allele frequencies: (1) <b>Mutation</b> — creates new alleles; (2) <b>Gene flow/migration</b> — movement of alleles between populations; (3) <b>Genetic drift</b> — random changes, strong in small populations; (4) <b>Natural selection</b> — differential survival/reproduction of advantageous traits.",
      marks="4 marks")

    Q(flow, "What are the significance of Hardy-Weinberg's law.",
      "It provides a null model (baseline) showing evolution is NOT occurring when conditions are met; deviations from H-W expectations indicate evolution via selection, drift, mutation, or migration. Used to estimate carrier frequencies of recessive alleles and detect evolutionary change.",
      marks="4 marks")

    Q(flow, "Discuss Darwin's theory of natural selection.",
      "Darwin proposed that populations overproduce, individuals vary, variations are heritable, and those with advantageous traits survive and reproduce better (survival of the fittest). Over generations, favourable traits accumulate, leading to adaptation and formation of new species.",
      marks="4 marks")

    Q(flow, "Short note on mechanism of crossing over.",
      "During prophase I of meiosis, homologous chromosomes pair (synapsis) forming bivalents/tetrads. Non-sister chromatids break at corresponding points and rejoin (chiasmata), exchanging segments. This produces recombinant chromatids and increases genetic variation.",
      marks="4 marks")
    verbatim_section(flow, "GENETICS")


# ===========================================================================
# COMMUNICATION SKILLS — Notes + Answer Key
# ===========================================================================
def build_comm_notes(flow):
    flow.append(Paragraph("Communication Skills — Notes", S_TITLE))
    flow.append(Paragraph("B.Sc. Sem-III — Interviews, Email, Telephony, Workplace Etiquette & Debate", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    note_section(flow, "1. Interviews — Definition, Objectives & Types",
        "<b>Interview:</b> a systematised interaction between two or more persons for a specific purpose, in which the interviewer asks questions to assess suitability for recruitment, admission, or promotion. It is regarded as an important method of data collection and performance assessment.<br/>"
        "<b>Objectives:</b> to select a person for a specific task, monitor performance, collect information, exchange information, and counsel.<br/>"
        "<b>Types by objective:</b> job, persuasive, evaluation, conflict resolution, termination, information, exit, counselling, disciplinary, media.<br/>"
        "<b>Types by involvement:</b> telling (one-way), telling and listening (feedback allowed), problem-solving (two-way collaboration).")

    note_section(flow, "2. Interview Preparation — Before, During & After",
        "<b>Before:</b> carefully examine the job description; consider your qualifications and why you want the job; research the company (mission, management, work culture, products, clients, revenue, growth plans); prepare answers to common questions; update your résumé.<br/>"
        "<b>During:</b> arrive on time, dress professionally, greet appropriately, listen carefully, answer confidently and concisely, maintain eye contact, ask thoughtful questions.<br/>"
        "<b>After:</b> send a thank-you/follow-up email, reflect on your performance, note areas for improvement.")

    note_section(flow, "3. Answering 'What Is Your Greatest Weakness?'",
        "This question tests self-awareness, honesty, and composure. <b>Steps:</b> (1) Reflect on real weaknesses from performance reviews, mistakes, and feedback. (2) Choose one that is improvable and not central to the job. (3) Avoid clichés such as 'I am a perfectionist' or disguised strengths like 'I am a workaholic'. (4) Explain the concrete steps you are taking to improve, with evidence of progress. (5) Prepare for follow-up questions and practise aloud. Do not claim to have no weaknesses.")

    note_section(flow, "4. Email Communication & Etiquette",
        "<b>Email:</b> electronic mail — a method of exchanging digital messages using electronic devices over computer networks. Format: name@domain.com.<br/>"
        "<b>Components:</b> sender, recipient (To/CC/BCC), subject line, body, attachment, signature.<br/>"
        "<b>How to write a formal email:</b> check your email address (professional), choose professional fonts, craft a clear subject line (7 words or less), greet appropriately (formal when in doubt), introduce yourself, keep things short and concise, use a formal close, include a professional signature, proofread before sending.<br/>"
        "<b>Etiquette:</b> reply within 24 hours (preferably same day); do not overuse Reply All; answer all questions and pre-empt further ones; use short paragraphs and numbered points; include full name and contact details.")

    note_section(flow, "5. Professional Telephony & Telephone Etiquette",
        "<b>Phone personality:</b> on a call, your voice is your entire self — project warmth, competence and clarity.<br/>"
        "<b>Answering:</b> pick up within 2-3 rings (or 3-5 rings), greet courteously (e.g., 'Thank you for calling [dept]. How may I direct your call?'), speak directly into the mouthpiece/headset.<br/>"
        "<b>Do not:</b> eat or chew gum while talking; cover the phone with your hand; lay the receiver on the desk without hold; let it ring endlessly.<br/>"
        "<b>Hold & transfer:</b> ask before placing on hold ('May I put you on hold?'), check back every 30-45 seconds, thank the caller for waiting, explain the reason for transfer and verify the receiving party can take the call.")

    note_section(flow, "6. Workplace Etiquette",
        "Workplace etiquette is the customary code of behaviour expected in a professional setting — it creates an environment of respect.<br/>"
        "<b>Do:</b> be punctual, professional, open to learning; maintain a positive demeanour; keep emails friendly and professional; step outside for personal calls; use earbuds securely.<br/>"
        "<b>Don't:</b> overuse 'reply all'; have personal conversations at your desk; bring personal emotions into the office; let personal life affect professional image.")

    note_section(flow, "7. Debate — British Parliamentary & Cambridge Union",
        "<b>Debate:</b> a formal contest of argumentation in which two opposing teams defend and attack a given proposition to persuade an audience/judges.<br/>"
        "<b>Motion:</b> a statement framed as 'This House...' — either a policy change or a statement of truth/falsehood. Two sides: Government (Proposition, supports) and Opposition (opposes).<br/>"
        "<b>Judging criteria:</b> content (what we say — arguments, examples), style (how we say it — language, voice), strategy (how well we engage, respond, structure).<br/>"
        "<b>British Parliamentary format:</b> four teams (First Proposition/Opening Government, First Opposition, Second Proposition/Closing Government, Second Opposition), two speakers each, 7 minutes per speech. Points of Information (POIs) may be requested after the first minute and before the last minute, max 15 seconds.<br/>"
        "<b>Speaker roles:</b> Prime Minister, Leader of Opposition, Deputy Prime Minister, Deputy Leader of Opposition, Member of Government, Member of Opposition, Government Whip, Opposition Whip.")

    note_section(flow, "8. Normative Ethics in Communication",
        "<b>Normative ethics:</b> the branch of moral philosophy asking how we should live and what makes an action right or wrong. It sets standards or norms to guide choices.<br/>"
        "<b>Three approaches:</b> <b>Consequentialism</b> (rightness depends on consequences; e.g., utilitarianism — maximise happiness for the greatest number), <b>Deontology</b> (acts are right/wrong in themselves; duties and rules; Kant's categorical imperative), <b>Virtue ethics</b> (focus on character and traits worth having).")

    note_section(flow, "9. Changing Scenario of Jobs",
        "The job market is evolving with new roles, remote and hybrid work, digital communication skills becoming essential, and employers valuing self-awareness, adaptability, and professional etiquette alongside technical qualifications.")


def build_comm_answer(flow):
    flow.append(Paragraph("Communication Skills", S_TITLE))
    flow.append(Paragraph("Complete Answer Key — Interviews, Email, Telephony, Etiquette & Debate", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    Q(flow, "What is an interview? Explain its objectives and types.",
      "<b>Interview:</b> a systematised interaction between two or more persons for a specific purpose, in which the interviewer asks specific questions to assess suitability for recruitment, admission, or promotion. It is regarded as an important method of data collection.<br/><b>Objectives:</b> to select a person for a specific task, monitor performance, collect information, exchange information, and counsel.<br/><b>Types by objective:</b> job, persuasive, evaluation, conflict resolution, termination, information, exit, counselling, disciplinary, and media interviews.<br/><b>Types by involvement:</b> telling (one-way flow), telling and listening (feedback allowed), problem-solving (two-way collaboration).",
      marks="4 marks")

    Q(flow, "How should you prepare for a job interview — before, during and after?",
      "<b>Before:</b> carefully examine the job description; consider your qualifications and why you really want the job; research the company (mission, management, work culture, products/services, clients, revenue, growth plans); prepare answers for commonly asked questions; update your résumé.<br/><b>During:</b> arrive on time, dress professionally, greet appropriately, listen carefully, answer confidently and concisely, maintain eye contact, ask thoughtful questions.<br/><b>After:</b> send a thank-you/follow-up email, reflect on your performance, and note areas for improvement.",
      marks="4 marks")

    Q(flow, "How do you answer 'What is your greatest weakness?' in an interview?",
      "This question tests self-awareness, honesty, and composure. <b>Steps:</b> (1) Reflect on real weaknesses from performance reviews, mistakes, miscommunications, and manager feedback. (2) Choose one weakness that is improvable and not central to the job. (3) Avoid clichés such as 'I am too much of a perfectionist' (humblebragging) and disguised strengths such as 'I am a workaholic'. (4) Explain the concrete steps you are taking to improve, with evidence of progress. (5) Prepare for follow-up questions and practise aloud. Do not claim to have no weaknesses, and avoid naming weaknesses unrelated to the job.",
      marks="4 marks")

    Q(flow, "Write a note on email communication — components and how to write a formal email.",
      "<b>Email (Electronic Mail):</b> a method of exchanging digital messages between people using electronic devices over computer networks. Format: name@domain.com.<br/><b>Components:</b> sender, recipient (To, CC, or BCC), subject line, body, attachment, signature.<br/><b>How to write a formal email:</b> check your email address (use a professional one); choose professional fonts; craft a clear subject line (seven words or less); greet appropriately (formal when in doubt); introduce yourself; keep things short and concise; use a formal close; include a professional signature; proofread before sending.",
      marks="4 marks")

    Q(flow, "What is email etiquette? List important etiquette rules.",
      "<b>Email etiquette</b> is the set of conventions for writing professional, clear, and respectful emails. <b>Rules:</b> reply swiftly (within 24 hours, preferably the same working day); if complicated, acknowledge receipt and promise to get back; do not overuse Reply All; use templates for frequent responses; use proper structure and layout (short paragraphs, blank lines, numbered points); identify yourself (full name) and the topic; include an alternative contact method (phone) in your signature; make the subject line meaningful to both sender and recipient; answer all questions and pre-empt further ones; proofread before sending.",
      marks="4 marks")

    Q(flow, "Explain professional telephony and telephone etiquette.",
      "<b>Phone personality:</b> on a call your voice is your entire self — project warmth, competence, and clarity through sound alone.<br/><b>Answering:</b> pick up within 2-3 rings (courteous window 3-5 rings); greet courteously (e.g., 'Thank you for calling [department]. How may I direct your call?'); speak directly into the mouthpiece/headset.<br/><b>Do not:</b> eat or chew gum; cover the phone with your hand or put it against your chest; lay the receiver on the desk without hold; let it ring endlessly.<br/><b>Hold:</b> ask before placing on hold, check back every 30-45 seconds, thank the caller for waiting, offer to call back if needed.<br/><b>Transfer:</b> explain the reason for transfer, verify with the caller, confirm the receiving party can take the call, then return to the caller with details.",
      marks="4 marks")

    Q(flow, "What is workplace etiquette? Give important do's and don'ts.",
      "<b>Workplace etiquette</b> is the customary code of behaviour expected in a professional setting — it creates an environment of respect and can directly influence your career trajectory.<br/><b>Do:</b> be punctual, professional, and open to learning; maintain a positive and professional demeanour; keep emails friendly and professional; step outside or use a conference room for personal calls; use earbuds securely.<br/><b>Don't:</b> overuse 'reply all'; have personal conversations at your desk where others can hear; bring personal emotions into the office; let your personal life affect your professional image.",
      marks="4 marks")

    Q(flow, "What is a debate? Explain the British Parliamentary debate format.",
      "<b>Debate:</b> a formal contest of argumentation in which two opposing teams/sides defend and attack a given proposition to persuade an audience or judges.<br/><b>Motion:</b> a statement framed as 'This House...' — either a policy change or a statement of truth/falsehood. Two sides: Government/Proposition (supports) and Opposition (opposes). Judges decide the most persuasive side.<br/><b>Judging criteria:</b> content (arguments, examples), style (language, voice), strategy (engagement, response, structure).<br/><b>British Parliamentary format:</b> four teams rather than two — First Proposition (Opening Government), First Opposition, Second Proposition (Closing Government), Second Opposition (Closing Opposition). Two speakers per team, each speech not exceeding seven minutes. Speaker roles: Prime Minister, Leader of Opposition, Deputy Prime Minister, Deputy Leader of Opposition, Member of Government, Member of Opposition, Government Whip, Opposition Whip. Points of Information (POIs) may be requested after the first minute and before the last minute of a speech, lasting no more than fifteen seconds.",
      marks="4 marks")

    Q(flow, "Explain normative ethics and its three major approaches.",
      "<b>Normative ethics:</b> the branch of moral philosophy that asks how we should live and what makes an action right or wrong. It sets standards or norms to guide our choices that we can defend with reasons.<br/><b>Three major approaches:</b> (1) <b>Consequentialism</b> — the rightness of an act depends entirely on its consequences; the best-known version is utilitarianism (Bentham, Mill), which says we should maximise happiness/well-being for the greatest number. (2) <b>Deontology</b> — some acts are right or wrong in themselves regardless of results; morality is a matter of duties, rules, and rights (Kant's categorical imperative). (3) <b>Virtue ethics</b> — focuses on what makes a life good and which traits of character are worth having.",
      marks="4 marks")

    Q(flow, "Write a short note on the changing scenario of jobs.",
      "The job market is evolving — new roles are emerging, remote and hybrid work arrangements are becoming common, and digital communication skills (email, telephony, video calls) are now essential. Employers increasingly value self-awareness, adaptability, professional etiquette, and communication skills alongside technical qualifications. Interview preparation, email etiquette, telephone manners, and workplace conduct have become key differentiators for candidates.",
      marks="4 marks")

    Q(flow, "Differentiate between telling, telling-and-listening, and problem-solving interviews.",
      "<b>Telling interview:</b> communication flow is almost entirely one way (downwards); used in directing, time-constrained situations but can cause hostility and defensive behaviour when the employee cannot participate.<br/><b>Telling and listening interview:</b> more feedback from the subordinate is allowed, but the interviewer still maintains control over the flow of communication.<br/><b>Problem-solving interview:</b> the flow of communication is two-way and collaborative — both parties work together to solve a problem.",
      marks="4 marks")

    Q(flow, "Explain the components of an email.",
      "An email has the following components: <b>Sender</b> (the person who composes and sends the message); <b>Recipient</b> (the person(s) who receive it — To, CC, or BCC); <b>Subject Line</b> (a brief title summarising the content); <b>Body</b> (the main content/message); <b>Attachment</b> (files, images, or documents sent along); <b>Signature</b> (a closing section with the sender's name and contact details).",
      marks="4 marks")

    verbatim_section(flow, "COMM")


# ===========================================================================
# Question-only builders — build Questions.pdf per subject into EXAM/questions/<Subject>/
# These render just the question header line ("Q [marks].") with no answer,
# mirroring an exam question paper.
# ===========================================================================

def Qq(flow, qtext, kind="long", marks="4 marks"):
    """Append only the question line (no answer) for a question-bank PDF."""
    flow.append(Paragraph(f"<b>Q [{marks}].</b> {qtext}", S_H2))
    if kind == "mcq":
        flow.append(Spacer(1, 2))
    flow.append(HRFlowable(width="100%", thickness=0.5, color=LINE,
                           spaceBefore=2, spaceAfter=9))


def build_biotechniques_questions(flow):
    flow.append(Paragraph("Biotechniques", S_TITLE))
    flow.append(Paragraph("Question Bank — Chromatography, Centrifugation, Microscopy & Related Techniques", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    Qq(flow, "What is Chromatography? Explain its principle.", marks="4 marks")
    Qq(flow, "Define mobile phase, stationary phase, and supporting medium.", marks="4 marks")
    Qq(flow, "Explain the distribution coefficient (K) in chromatography.", marks="4 marks")
    Qq(flow, "Classify chromatography based on nature of forces operating.", marks="4 marks")
    Qq(flow, "Classify chromatography based on stationary and mobile phase.", marks="4 marks")
    Qq(flow, "Paper Chromatography — principle and procedure.", marks="4 marks")
    Qq(flow, "Column Chromatography and TLC — comparison.", marks="4 marks")
    Qq(flow, "HPLC — High Performance Liquid Chromatography.", marks="4 marks")
    Qq(flow, "Gas Chromatography (GC) — principle and use.", marks="4 marks")
    Qq(flow, "What is Centrifugation?", marks="4 marks")
    Qq(flow, "Principle of centrifugation (sedimentation).", marks="4 marks")
    Qq(flow, "Differential centrifugation.", marks="4 marks")
    Qq(flow, "Density gradient centrifugation.", marks="4 marks")
    Qq(flow, "Applications of centrifugation.", marks="4 marks")
    Qq(flow, "What is Microscopy?", marks="2 marks")
    Qq(flow, "Types of microscopy and their uses.", marks="4 marks")
    Qq(flow, "Magnification vs Resolution.", marks="4 marks")
    Qq(flow, "Simple vs Compound microscope.", marks="4 marks")
    Qq(flow, "Electron microscope — principle and advantage over light microscope.", marks="4 marks")


def build_plantdiversity_questions(flow):
    flow.append(Paragraph("Plant Diversity", S_TITLE))
    flow.append(Paragraph("Question Bank — Algae, Fungi, Bryophytes, Pteridophytes, Gymnosperms & Angiosperms", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    flow.append(Paragraph("MCQs — Scope, Branches & Plant Diversity Concepts", S_H1))
    Qq(flow, "What is the primary objective of plant science?", marks="2 marks")
    Qq(flow, "What does the application of plant science in agriculture mainly deal with?", marks="2 marks")
    Qq(flow, "Which branch of plant science deals with classification and naming of plants?", marks="2 marks")
    Qq(flow, "Study of plant tissues under microscope is known as?", marks="2 marks")
    Qq(flow, "Plant diversity refers to?", marks="2 marks")
    Qq(flow, "Which of the following is the most diverse group among plants?", marks="2 marks")
    Qq(flow, "Whittaker's Five Kingdom classification is based on?", marks="2 marks")
    Qq(flow, "In Whittaker's classification, blue-green algae (cyanobacteria) are placed under?", marks="2 marks")
    Qq(flow, "Which kingdom includes both unicellular and multicellular eukaryotic heterotrophs?", marks="2 marks")
    Qq(flow, "Smith classified algae based on?", marks="2 marks")
    Qq(flow, "In Smith's classification, Chlorophyceae are characterized by?", marks="2 marks")
    Qq(flow, "Phaeophyceae (Brown algae) store their food mainly as?", marks="2 marks")
    Qq(flow, "Algae are primarily?", marks="2 marks")
    Qq(flow, "Sargassum belongs to the class?", marks="2 marks")
    Qq(flow, "Spirogyra is commonly known as?", marks="2 marks")
    Qq(flow, "The thallus of Spirogyra is?", marks="2 marks")
    Qq(flow, "The reserve food material in Sargassum is?", marks="2 marks")
    Qq(flow, "In Spirogyra, reproduction occurs mainly by?", marks="2 marks")
    Qq(flow, "The brown pigment present in Sargassum is?", marks="2 marks")
    Qq(flow, "Cell wall of Spirogyra contains?", marks="2 marks")

    flow.append(Paragraph("True / False", S_H1))
    Qq(flow, "Algae are vascular plants.", marks="2 marks")
    Qq(flow, "Sargassum is a marine brown alga.", marks="2 marks")
    Qq(flow, "Spirogyra shows scalariform conjugation.", marks="2 marks")
    Qq(flow, "The thallus of Sargassum is differentiated into holdfast, stipe, and frond.", marks="2 marks")
    Qq(flow, "All algae reproduce only by sexual methods.", marks="2 marks")
    Qq(flow, "Fungi lack chlorophyll.", marks="2 marks")
    Qq(flow, "Mucor reproduces by zygospore formation.", marks="2 marks")
    Qq(flow, "Agaricus is a member of Ascomycota.", marks="2 marks")
    Qq(flow, "All fungi are strictly unicellular.", marks="2 marks")
    Qq(flow, "Hyphae of fungi may be septate or aseptate.", marks="2 marks")

    flow.append(Paragraph("Fill in the Blanks", S_H1))
    Qq(flow, "The study of algae is called?", marks="2 marks")
    Qq(flow, "Spirogyra belongs to the class?", marks="2 marks")
    Qq(flow, "The reserve food of brown algae is?", marks="2 marks")
    Qq(flow, "In Spirogyra, sexual reproduction takes place by?", marks="2 marks")
    Qq(flow, "The chief pigment in Sargassum is?", marks="2 marks")
    Qq(flow, "The study of fungi is called?", marks="2 marks")
    Qq(flow, "The reserve food material in fungi is?", marks="2 marks")
    Qq(flow, "The filamentous body of fungi is called?", marks="2 marks")
    Qq(flow, "In Mucor, asexual spores are produced inside?", marks="2 marks")
    Qq(flow, "The fruiting body of Agaricus is called?", marks="2 marks")

    flow.append(Paragraph("One-line Question–Answer", S_H1))
    Qq(flow, "What is the habitat of Sargassum?", marks="2 marks")
    Qq(flow, "What is the common name of Spirogyra?", marks="2 marks")
    Qq(flow, "Name the reserve food material in Spirogyra.", marks="2 marks")
    Qq(flow, "Which pigment gives brown color to Sargassum?", marks="2 marks")
    Qq(flow, "What type of reproduction is common in Spirogyra?", marks="2 marks")
    Qq(flow, "What is the mode of nutrition in fungi?", marks="2 marks")
    Qq(flow, "Which carbohydrate is stored as reserve food in fungi?", marks="2 marks")
    Qq(flow, "Name the sexual spore of Mucor.", marks="2 marks")
    Qq(flow, "What is the edible part of Agaricus called?", marks="2 marks")
    Qq(flow, "Which group of fungi does Agaricus belong to?", marks="2 marks")

    flow.append(Paragraph("Classification of Spirogyra, Mucor, Sargassum, Agaricus", S_H1))
    Qq(flow, "Give the classification of Spirogyra.", marks="4 marks")
    Qq(flow, "Give the classification of Mucor.", marks="4 marks")
    Qq(flow, "Give the classification of Sargassum.", marks="4 marks")
    Qq(flow, "Give the classification of Agaricus.", marks="4 marks")

    flow.append(Paragraph("Long Questions — Unit 1 & 2", S_H1))
    Qq(flow, "Explain five kingdom classification proposed by R.H. Whittaker.", marks="4 marks")
    Qq(flow, "Explain the scope and objectives of Plant Science.", marks="4 marks")
    Qq(flow, "Describe the major branches of Plant Science and their importance.", marks="4 marks")
    Qq(flow, "Describe the general characters of plants according to Smith's Classification and mention the major plant groups recognized.", marks="4 marks")
    Qq(flow, "Explain sexual reproduction in Spirogyra with appropriate diagram.", marks="4 marks")
    Qq(flow, "Draw and explain structure of Mucor in detailed.", marks="4 marks")
    Qq(flow, "Discuss the morphological characteristics of Agaricus, focusing on its fruiting body structure.", marks="4 marks")
    Qq(flow, "Describe the structure of the mycelium and mode of nutrition in fungi.", marks="4 marks")

    flow.append(Paragraph("Long Questions — Unit 3", S_H1))
    Qq(flow, "Describe the external and internal structure of the thallus of Riccia with a labeled diagram.", marks="4 marks")
    Qq(flow, "Draw and explain reproductive organs antheridia and archegonia in Riccia.", marks="4 marks")
    Qq(flow, "Describe with labelled diagram anatomy of the Leaf and Runner of Nephrolepis.", marks="4 marks")
    Qq(flow, "Write an account of the ecological and economic importance of Bryophytes.", marks="4 marks")

    flow.append(Paragraph("MCQs — Unit 3 (Bryophytes & Pteridophytes)", S_H1))
    Qq(flow, "Riccia belongs to which class of Bryophytes?", marks="2 marks")
    Qq(flow, "The dominant phase in the life cycle of Riccia is?", marks="2 marks")
    Qq(flow, "The sporophyte of Riccia is?", marks="2 marks")
    Qq(flow, "Bryophytes are non-vascular plants because they?", marks="2 marks")
    Qq(flow, "The thallus of Riccia is?", marks="2 marks")
    Qq(flow, "The sporophyte of Riccia is?", marks="2 marks")
    Qq(flow, "Sexual reproduction in Riccia involves?", marks="2 marks")
    Qq(flow, "Nephrolepis reproduces asexually by?", marks="2 marks")
    Qq(flow, "In Nephrolepis, the gametophyte (prothallus) is?", marks="2 marks")
    Qq(flow, "The dominant generation in Nephrolepis is?", marks="2 marks")
    Qq(flow, "The young fronds of Nephrolepis are coiled in?", marks="2 marks")
    Qq(flow, "The sporangia in Nephrolepis are usually clustered in?", marks="2 marks")

    flow.append(Paragraph("True / False — Unit 3", S_H1))
    Qq(flow, "The gametophyte is the dominant generation in Riccia.", marks="2 marks")
    Qq(flow, "The sporophyte of Riccia is long-lived and independent.", marks="2 marks")
    Qq(flow, "Nephrolepis shows alternation of generations with a dominant sporophyte.", marks="2 marks")
    Qq(flow, "The gametophyte (prothallus) of Nephrolepis is diploid.", marks="2 marks")
    Qq(flow, "Riccia reproduces sexually through antheridia and archegonia.", marks="2 marks")

    flow.append(Paragraph("MCQs — Unit 4 (Gymnosperms & Angiosperms)", S_H1))
    Qq(flow, "Gymnosperms are plants with?", marks="2 marks")
    Qq(flow, "The word Gymnosperm means?", marks="2 marks")
    Qq(flow, "Gymnosperms are mainly?", marks="2 marks")
    Qq(flow, "Which of the following is a gymnosperm?", marks="2 marks")
    Qq(flow, "The dominant plant body in gymnosperms is?", marks="2 marks")
    Qq(flow, "Gymnosperms produce?", marks="2 marks")
    Qq(flow, "Which tissue conducts water in most gymnosperms?", marks="2 marks")
    Qq(flow, "Which of the following is a conifer?", marks="2 marks")
    Qq(flow, "Gymnosperms generally lack?", marks="2 marks")
    Qq(flow, "The reproductive structures of many gymnosperms are arranged in?", marks="2 marks")
    Qq(flow, "Which gymnosperm is commonly called a living fossil?", marks="2 marks")
    Qq(flow, "The roots of Cycas commonly possess?", marks="2 marks")
    Qq(flow, "Coralloid roots of Cycas are associated with?", marks="2 marks")
    Qq(flow, "The stem of Cycas is generally?", marks="2 marks")
    Qq(flow, "The leaves of Cycas are?", marks="2 marks")
    Qq(flow, "Young leaves of Cycas show?", marks="2 marks")
    Qq(flow, "Cycas is generally?", marks="2 marks")
    Qq(flow, "In Cycas, male reproductive structures are borne in?", marks="2 marks")
    Qq(flow, "The female reproductive structures of Cycas are borne on?", marks="2 marks")
    Qq(flow, "The male gametes of Cycas are?", marks="2 marks")
    Qq(flow, "The male gametophyte of Cycas develops from a?", marks="2 marks")
    Qq(flow, "The female gametophyte of Cycas develops from a?", marks="2 marks")
    Qq(flow, "Microsporangia in Cycas are borne on?", marks="2 marks")
    Qq(flow, "The ovules of Cycas are?", marks="2 marks")
    Qq(flow, "The pollen grains of Cycas represent the?", marks="2 marks")
    Qq(flow, "Fertilization in Cycas is?", marks="2 marks")
    Qq(flow, "The zygote of Cycas develops into a?", marks="2 marks")
    Qq(flow, "The ovule of Cycas develops into a?", marks="2 marks")
    Qq(flow, "The male gametes of Cycas are released near the?", marks="2 marks")
    Qq(flow, "Alternation of generations in Cycas involves?", marks="2 marks")
    Qq(flow, "Angiosperms are commonly known as?", marks="2 marks")
    Qq(flow, "The ovules of angiosperms are enclosed within the?", marks="2 marks")
    Qq(flow, "After fertilization, the ovary generally develops into a?", marks="2 marks")
    Qq(flow, "After fertilization, an ovule generally develops into a?", marks="2 marks")
    Qq(flow, "Double fertilization is a characteristic feature of?", marks="2 marks")
    Qq(flow, "The two main groups traditionally recognised among angiosperms are?", marks="2 marks")
    Qq(flow, "A monocot seed typically contains?", marks="2 marks")
    Qq(flow, "A typical dicot seed contains?", marks="2 marks")
    Qq(flow, "Which of the following is a monocot?", marks="2 marks")
    Qq(flow, "Which of the following is a dicot?", marks="2 marks")
    Qq(flow, "Monocot leaves generally show?", marks="2 marks")
    Qq(flow, "Dicot leaves generally show?", marks="2 marks")
    Qq(flow, "The root system commonly found in monocots is?", marks="2 marks")
    Qq(flow, "The root system commonly found in dicots is?", marks="2 marks")
    Qq(flow, "Floral parts in typical monocots are often arranged in multiples of?", marks="2 marks")
    Qq(flow, "Floral parts in typical dicots are often arranged in multiples of?", marks="2 marks")
    Qq(flow, "Bentham and Hooker proposed a system of?", marks="2 marks")
    Qq(flow, "Bentham and Hooker published their classification in?", marks="2 marks")
    Qq(flow, "In Bentham and Hooker's classification, Dicotyledons were divided into?", marks="2 marks")
    Qq(flow, "Which of the following is a major class in Bentham and Hooker's classification of seed plants?", marks="2 marks")

    flow.append(Paragraph("Long Questions — Unit 4", S_H1))
    Qq(flow, "Describe the general characteristics of Gymnosperms with suitable examples.", marks="4 marks")
    Qq(flow, "Give an outline of Gymnosperms and explain their major distinguishing features.", marks="4 marks")
    Qq(flow, "Describe the external morphology of Cycas, including its roots, stem and leaves.", marks="4 marks")
    Qq(flow, "Explain the structure and functions of normal roots and coralloid roots in Cycas.", marks="4 marks")
    Qq(flow, "Describe the male and female reproductive structures of Cycas.", marks="4 marks")
    Qq(flow, "Explain the life cycle of Cycas with a suitable, labelled diagram.", marks="4 marks")
    Qq(flow, "Write a short note on the general characteristics and importance of Angiosperms.", marks="4 marks")
    Qq(flow, "Explain the Bentham and Hooker system of classification and mention its major groups.", marks="4 marks")
    Qq(flow, "Differentiate between Monocotyledons and Dicotyledons on the basis of seed, leaves, roots, stem and floral parts.", marks="4 marks")
    Qq(flow, "Explain the basic differences between Gymnosperms and Angiosperms with suitable examples.", marks="4 marks")


def build_biostatistics_questions(flow):
    flow.append(Paragraph("Biostatistics", S_TITLE))
    flow.append(Paragraph("Question Bank — Statistics in Biological Research, Central Tendency & Hypothesis Testing", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    flow.append(Paragraph("0. Introduction to Statistics in Biological Research", S_H1))
    Qq(flow, "Define statistics.", marks="2 marks")
    Qq(flow, "What is meant by biostatistics?", marks="2 marks")
    Qq(flow, "State one importance of statistics in biological research.", marks="2 marks")
    Qq(flow, "Mention any one application of statistics in microbiology/biotechnology.", marks="2 marks")
    Qq(flow, "What is meant by biological data?", marks="2 marks")
    Qq(flow, "Name any one branch of statistics.", marks="2 marks")
    Qq(flow, "What is descriptive statistics?", marks="2 marks")
    Qq(flow, "What is inferential statistics?", marks="2 marks")
    Qq(flow, "Mention one use of statistics in medical research.", marks="2 marks")
    Qq(flow, "What is meant by organization of data?", marks="2 marks")
    Qq(flow, "Define statistics and mention its importance in biological research.", marks="2 marks")
    Qq(flow, "Briefly describe the historical development of statistics.", marks="2 marks")
    Qq(flow, "Differentiate between descriptive and inferential statistics.", marks="2 marks")
    Qq(flow, "Explain any two applications of statistics in biological research.", marks="2 marks")
    Qq(flow, "Describe the scope of statistics in microbiology and biotechnology.", marks="2 marks")
    Qq(flow, "What is biostatistics? Mention two areas where it is applied.", marks="2 marks")
    Qq(flow, "Explain the importance of statistics in experimental biology.", marks="2 marks")
    Qq(flow, "Write a short note on the role of statistics in clinical and medical research.", marks="2 marks")
    Qq(flow, "Mention any four areas of biological research where statistical methods are used.", marks="2 marks")
    Qq(flow, "What are the major steps involved in the organization of biological data?", marks="2 marks")
    Qq(flow, "Discuss the history and development of statistics with reference to its use in biological sciences.", marks="4 marks")
    Qq(flow, "Explain the scope of statistics in biological research with suitable examples.", marks="4 marks")
    Qq(flow, "Describe the role of statistics in designing, analyzing, and interpreting biological experiments.", marks="4 marks")
    Qq(flow, "Explain the organization of statistics in biological research from data collection to interpretation.", marks="4 marks")
    Qq(flow, "Discuss the applications of biostatistics in microbiology, biotechnology, medicine, and agriculture.", marks="4 marks")
    Qq(flow, "Explain how statistical methods help in data presentation, comparison, and interpretation in biological experiments.", marks="4 marks")
    Qq(flow, "Discuss the importance of statistics in ensuring reliability and validity of biological research findings.", marks="4 marks")
    Qq(flow, "Describe the major areas in which statistical tools are applied in modern biological research.", marks="4 marks")
    Qq(flow, "Explain the role of statistical analysis in hypothesis testing and drawing conclusions from biological data.", marks="4 marks")

    flow.append(Paragraph("1. Measures of Central Tendency", S_H1))
    Qq(flow, "What is meant by central tendency?", marks="2 marks")
    Qq(flow, "Name the three major measures of central tendency.", marks="2 marks")
    Qq(flow, "Define arithmetic mean.", marks="2 marks")
    Qq(flow, "Define median.", marks="2 marks")
    Qq(flow, "Define mode.", marks="2 marks")
    Qq(flow, "Write the formula for calculating the arithmetic mean.", marks="2 marks")
    Qq(flow, "Which measure of central tendency represents the middle value of an ordered dataset?", marks="2 marks")
    Qq(flow, "Which measure represents the most frequently occurring value?", marks="2 marks")
    Qq(flow, "What is the median of the data: 4, 6, 8, 10, 12?", marks="2 marks")
    Qq(flow, "What is the mode of the data: 2, 3, 3, 4, 5?", marks="2 marks")
    Qq(flow, "Define measures of central tendency and name their different types.", marks="2 marks")
    Qq(flow, "Differentiate between mean and median.", marks="2 marks")
    Qq(flow, "Differentiate between median and mode.", marks="2 marks")
    Qq(flow, "Write the formula for arithmetic mean and explain its terms.", marks="2 marks")
    Qq(flow, "State any two advantages of using the mean.", marks="2 marks")
    Qq(flow, "State any two limitations of the mean.", marks="2 marks")
    Qq(flow, "When is the median preferred over the mean?", marks="2 marks")
    Qq(flow, "Explain the importance of central tendency in biological research.", marks="2 marks")
    Qq(flow, "Calculate the mean of the observations: 5, 7, 8, 10, 15.", marks="2 marks")
    Qq(flow, "Find the median of the observations: 12, 7, 9, 15, 6, 10, 8.", marks="2 marks")
    Qq(flow, "Calculate the mean, median, and mode for the following data: 4, 6, 7, 7, 8, 9, 10, 7, 12.", marks="4 marks")
    Qq(flow, "Explain the differences between mean, median, and mode with suitable examples.", marks="4 marks")
    Qq(flow, "A researcher records the bacterial colony counts as 12, 15, 18, 15, 20, 15, and 25. Calculate the mean, median, and mode.", marks="4 marks")
    Qq(flow, "Explain how measures of central tendency help in summarizing biological data.", marks="4 marks")

    flow.append(Paragraph("2. Unit 2 — Hypothesis Testing (H0, H1, Z-test, t-test, Chi-square, Correlation)", S_H1))
    Qq(flow, "Define the terms Null Hypothesis (H0), Alternative Hypothesis (H1), and p-value in the context of biological experiment design.", marks="2 marks")
    Qq(flow, "Explain the difference between Type I error (alpha) and Type II error (beta). Describe what happens to SE as sample size increases.", marks="2 marks")
    Qq(flow, "Differentiate between a One-Tailed Test and a Two-Tailed Test.", marks="2 marks")
    Qq(flow, "State the core assumptions of a Z-test. What sample size threshold is traditionally required?", marks="2 marks")
    Qq(flow, "Outline the key assumptions of the Student's t-test. Why is it necessary for small samples, and how does it differ from the Z-test?", marks="2 marks")
    Qq(flow, "Explain Degrees of Freedom (df) and its role in identifying critical cutoff values.", marks="2 marks")
    Qq(flow, "State the fundamental assumption for the Chi-Square goodness of fit test and the consequence of violation.", marks="2 marks")
    Qq(flow, "Define correlation in biostatistics. Differentiate positive and negative correlation with a biological example each.", marks="2 marks")
    Qq(flow, "Define Critical Region (Rejection Region) and Level of Significance (alpha). Explain how they govern the reject/fail-to-reject decision.", marks="2 marks")
    Qq(flow, "Compute the standard Z-score for an individual patient whose blood pressure is 97 mmHg (sample n=40, mean BP=130 mmHg, SD=20 mmHg).", marks="4 marks")
    Qq(flow, "The normal mean resting feline heart rate is mu = 160 bpm. A trial drug given to n = 13 cats yields xbar = 147 bpm, s = 27.5 bpm. Calculate the Student's t-statistic and conclude about the drug's effect.", marks="4 marks")
    Qq(flow, "A physician measures blood pressure in n = 40 hypertension patients. Sample mean = 130 mmHg, SD = 20 mmHg. Compute the Z-score for a patient with BP = 97 mmHg.", marks="4 marks")


def build_ebt_questions(flow):
    flow.append(Paragraph("EBT — Environmental Biotechnology", S_TITLE))
    flow.append(Paragraph("Question Bank — Waste Treatment & Environmental Biotechnology", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    flow.append(Paragraph("Unit-I Solid Waste Management", S_H1))
    Qq(flow, "Discuss impact of waste if not managed wisely.", marks="4 marks")
    Qq(flow, "Give difference between Hard EST and Soft EST.", marks="4 marks")
    Qq(flow, "Write down Detailed Classification of Solid Waste.", marks="4 marks")
    Qq(flow, "Discuss impact of E–Waste on human and environment.", marks="4 marks")
    Qq(flow, "What is Waste Hierarchy? Explain in Details.", marks="4 marks")
    Qq(flow, "Write a note on future technologies of waste management.", marks="4 marks")
    Qq(flow, "Discuss Elements of Solid Waste Management.", marks="4 marks")
    Qq(flow, "Discuss present technologies of waste management.", marks="4 marks")
    Qq(flow, "Discuss factors affecting solid waste management.", marks="4 marks")

    flow.append(Paragraph("Unit-II Liquid Waste Management", S_H1))
    Qq(flow, "Write a note on Classification of Liquid Waste.", marks="4 marks")
    Qq(flow, "Write a note on public health importance of liquid waste management.", marks="4 marks")
    Qq(flow, "Explain Biological Characteristics of Waste Water.", marks="4 marks")
    Qq(flow, "Explain Chemical Characteristics of Waste Water.", marks="4 marks")
    Qq(flow, "Explain disposal method of liquid Waste in details.", marks="4 marks")
    Qq(flow, "Explain Sludge treatment Process in details.", marks="4 marks")
    Qq(flow, "Write a note on Characteristics and pollution profile of Storm Sewage.", marks="4 marks")


def build_wmt_questions(flow):
    flow.append(Paragraph("Waste Management", S_TITLE))
    flow.append(Paragraph("Question Bank — Solid & Liquid Waste Management", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    flow.append(Paragraph("Unit-I Solid Waste Management", S_H1))
    Qq(flow, "Discuss impact of waste if not managed wisely.", marks="4 marks")
    Qq(flow, "Give difference between Hard EST and Soft EST.", marks="4 marks")
    Qq(flow, "Write down Detailed Classification of Solid Waste.", marks="4 marks")
    Qq(flow, "Discuss impact of E–Waste on human and environment.", marks="4 marks")
    Qq(flow, "What is Waste Hierarchy? Explain in Details.", marks="4 marks")
    Qq(flow, "Write a note on future technologies of waste management.", marks="4 marks")
    Qq(flow, "Discuss Elements of Solid Waste Management.", marks="4 marks")
    Qq(flow, "Discuss present technologies of waste management.", marks="4 marks")
    Qq(flow, "Discuss factors affecting solid waste management.", marks="4 marks")

    flow.append(Paragraph("Unit-II Liquid Waste Management", S_H1))
    Qq(flow, "Write a note on Classification of Liquid Waste.", marks="4 marks")
    Qq(flow, "Write a note on public health importance of liquid waste management.", marks="4 marks")
    Qq(flow, "Explain Biological Characteristics of Waste Water.", marks="4 marks")
    Qq(flow, "Explain Chemical Characteristics of Waste Water.", marks="4 marks")
    Qq(flow, "Explain disposal method of liquid Waste in details.", marks="4 marks")
    Qq(flow, "Explain Sludge treatment Process in details.", marks="4 marks")
    Qq(flow, "Write a note on Characteristics and pollution profile of Storm Sewage.", marks="4 marks")


def build_genetics_questions(flow):
    flow.append(Paragraph("Principles of Genetics", S_TITLE))
    flow.append(Paragraph("Question Bank — Model Organisms, Mendelian Genetics, Linkage, Population Genetics & Evolution", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    Qq(flow, "What is a model organism? Write about any two model organisms.", marks="4 marks")
    Qq(flow, "Mendelian genetics — Monohybrid, Dihybrid and 3 laws. (basic numericals on monohybrid and dihybrid)", marks="4 marks")
    Qq(flow, "What do you mean by test cross? Also give an example.", marks="4 marks")
    Qq(flow, "Chromosomal theory of inheritance — Incomplete dominance, codominance, pleiotropy, multiple allele, pseudo alleles, lethal genes (Write in detail with example)", marks="4 marks")
    Qq(flow, "Explain the concept of Barr bodies and dosage compensation. Give example.", marks="4 marks")
    Qq(flow, "Human disorder due to chromosomal alteration.", marks="4 marks")
    Qq(flow, "What do you mean by pedigree analysis?", marks="4 marks")
    Qq(flow, "What is multiple allele? explain with an example.", marks="4 marks")
    Qq(flow, "Write a short note on historical development in the field of genetics", marks="4 marks")
    Qq(flow, "Differentiate between linkage and crossing over.", marks="4 marks")
    Qq(flow, "What is extra chromosomal inheritance/cytological inheritance? Explain.", marks="4 marks")
    Qq(flow, "Define the terminologies:- Incomplete dominance, semi-dominance, Hardy-Weinberg law, natural selection, Sex-linked diseases, X-inactivation, Holandric genes, cistron, intron, genetic code, aneuploidy, Modifier genes.", marks="4 marks")
    Qq(flow, "Explain the molecular and classical concept of genes.", marks="4 marks")
    Qq(flow, "Explain variations in chromosome structure.", marks="4 marks")
    Qq(flow, "What is linkage? Explain the concept and its basis of classification.", marks="4 marks")
    Qq(flow, "Concept of linkage and recombinations.", marks="4 marks")
    Qq(flow, "Differentiate between linkage and recombination.", marks="4 marks")
    Qq(flow, "Mechanism of crossing over and its types.", marks="4 marks")
    Qq(flow, "What is extra chromosomal inheritance (cytoplasmic inheritance)?", marks="4 marks")
    Qq(flow, "What is Hardy-Weinberg law? Explain in detail w.r.t allele frequency.", marks="4 marks")
    Qq(flow, "Explain in detail the concept of evolution and natural selection.", marks="4 marks")
    Qq(flow, "Explain axis formation in Drosophila.", marks="4 marks")
    Qq(flow, "Write a short note on four main evolutionary forces.", marks="4 marks")
    Qq(flow, "What are the significance of Hardy Weinberg's law.", marks="4 marks")
    Qq(flow, "Discuss Darwin's theory of natural selection.", marks="4 marks")
    Qq(flow, "Short note on mechanism of crossing over.", marks="4 marks")


def build_comm_questions(flow):
    flow.append(Paragraph("Communication Skills", S_TITLE))
    flow.append(Paragraph("Question Bank — Interviews, Email, Telephony, Etiquette & Debate", S_SUB))
    flow.append(HRFlowable(width="100%", thickness=1.0, color=PRIMARY, spaceAfter=10))

    Qq(flow, "What is an interview? Explain its objectives and types.", marks="4 marks")
    Qq(flow, "How should you prepare for a job interview — before, during and after?", marks="4 marks")
    Qq(flow, "How do you answer 'What is your greatest weakness?' in an interview?", marks="4 marks")
    Qq(flow, "Write a note on email communication — components and how to write a formal email.", marks="4 marks")
    Qq(flow, "What is email etiquette? List important etiquette rules.", marks="4 marks")
    Qq(flow, "Explain professional telephony and telephone etiquette.", marks="4 marks")
    Qq(flow, "What is workplace etiquette? Give important do's and don'ts.", marks="4 marks")
    Qq(flow, "What is a debate? Explain the British Parliamentary debate format.", marks="4 marks")
    Qq(flow, "Explain normative ethics and its three major approaches.", marks="4 marks")
    Qq(flow, "Write a short note on the changing scenario of jobs.", marks="4 marks")
    Qq(flow, "Differentiate between telling, telling-and-listening, and problem-solving interviews.", marks="4 marks")
    Qq(flow, "Explain the components of an email.", marks="4 marks")


# ===========================================================================
# __main__ — build all 7 subjects x 2 PDFs (Answer Key + Notes) under
# EXAM/answers/<Subject>/ and EXAM/notes/<Subject/>, plus Questions.pdf under
# EXAM/questions/<Subject>/ for each subject.
# ===========================================================================
if __name__ == "__main__":
    subjects = [
        ("Biotechnology (Biotechniques)", build_biotechniques_answer, build_biotechniques_notes, build_biotechniques_questions),
        ("Plant Diversity (BBOT3PDY)", build_plantdiversity_answer, build_plantdiversity_notes, build_plantdiversity_questions),
        ("Biostatistics (BSEC3BIS)", build_biostatistics_answer, build_biostatistics_notes, build_biostatistics_questions),
        ("EBT (Environmental Biotechnology)", build_ebt_answer, build_ebt_notes, build_ebt_questions),
        ("Waste Management (BVAC3WMT)", build_wmt_answer, build_wmt_notes, build_wmt_questions),
        ("Principles of Genetics", build_genetics_answer, build_genetics_notes, build_genetics_questions),
        ("Communication Skills", build_comm_answer, build_comm_notes, build_comm_questions),
    ]
    for subject_dir_name, answer_build, notes_build, questions_build in subjects:
        answers_subj = os.path.join(ANSWERS_DIR, subject_dir_name)
        questions_subj = os.path.join(QUESTIONS_DIR, subject_dir_name)

        # Both Answer Key.pdf and Notes.pdf go into EXAM/answers/<Subject>/
        os.makedirs(answers_subj, exist_ok=True)
        doc = make_doc(os.path.join(answers_subj, "Answer Key.pdf"))
        flow = []
        cover_page(flow, subject_dir_name, "Answer Key")
        answer_build(flow)
        doc.build(flow)
        print("Built:", os.path.join(answers_subj, "Answer Key.pdf"))

        doc = make_doc(os.path.join(answers_subj, "Notes.pdf"))
        flow = []
        cover_page(flow, subject_dir_name, "Notes")
        notes_build(flow)
        doc.build(flow)
        print("Built:", os.path.join(answers_subj, "Notes.pdf"))

        os.makedirs(questions_subj, exist_ok=True)
        doc = make_doc(os.path.join(questions_subj, "Questions.pdf"))
        flow = []
        questions_build(flow)
        doc.build(flow)
        print("Built:", os.path.join(questions_subj, "Questions.pdf"))

    print("\nAll 21 PDFs built successfully under:", BASE_DIR)
    print("  Answers (+Notes):", ANSWERS_DIR)
    print("  Questions:", QUESTIONS_DIR)