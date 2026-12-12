"""Convierte los documentos Markdown de este proyecto en PDF para la entrega."""

import os
import re
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.shapes import Drawing, Line, Rect, String
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer


ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "output" / "pdf"
DOCUMENTS = ("informe-tecnico", "manual-usuario", "manual-tecnico", "evidencias-gp-is")
FONT_DIR = Path(os.environ.get("ISO_FONT_DIR", Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"))
GREEN = colors.HexColor("#1b513d")


def markup(text):
    safe = escape(text)
    safe = re.sub(r"`([^`]+)`", r"<font face='Courier'>\1</font>", safe)
    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", safe)


def diagram():
    drawing = Drawing(448, 161)
    nodes = {
        "Familia": (5, 119), "Norma": (115, 119), "Apartado": (225, 119), "Ítem": (335, 119),
        "Organización": (5, 68), "Evaluación": (115, 68), "Respuesta": (225, 68), "Evidencia": (335, 68),
        "Usuario": (5, 17),
    }
    links = [
        ("Familia", "Norma", "1:N"), ("Norma", "Apartado", "1:N"), ("Apartado", "Ítem", "1:N"),
        ("Organización", "Evaluación", "1:N"), ("Evaluación", "Respuesta", "1:N"),
        ("Respuesta", "Evidencia", "1:N"), ("Usuario", "Evaluación", "1:N"),
        ("Norma", "Evaluación", "1:N"), ("Ítem", "Respuesta", "0..1:N"),
    ]
    for first, second, label in links:
        x1, y1 = nodes[first]
        x2, y2 = nodes[second]
        if y1 == y2:
            start, end = (x1 + 80, y1 + 13), (x2, y2 + 13)
            label_x, label_y = (start[0] + end[0]) / 2, y1 + 17
        elif x1 == x2:
            start, end = (x1 + 40, y1), (x2 + 40, y2 + 26)
            label_x, label_y = x1 + 54, (start[1] + end[1]) / 2
        else:
            start, end = (x1 + 42, y1 if y1 > y2 else y1 + 26), (x2 + 46, y2 + 26 if y1 > y2 else y2)
            label_x, label_y = (start[0] + end[0]) / 2 + 7, (start[1] + end[1]) / 2 + 3
        drawing.add(Line(*start, *end, strokeColor=colors.HexColor("#52675b")))
        drawing.add(String(label_x, label_y, label, fontName="Times", fontSize=8, textAnchor="middle"))
    for name, (x, y) in nodes.items():
        drawing.add(Rect(x, y, 80, 26, rx=4, ry=4,
                         fillColor=colors.HexColor("#edf4eb"), strokeColor=GREEN))
        drawing.add(String(x + 40, y + 8, name, fontName="TimesBold", fontSize=10,
                           fillColor=GREEN, textAnchor="middle"))
    return drawing


def make_styles(academic):
    ink = colors.black if academic else GREEN
    body = ParagraphStyle("Body", fontName="Times", fontSize=12, leading=18, spaceAfter=6,
                          firstLineIndent=36 if academic else 0)
    return {
        "body": body,
        "cover": ParagraphStyle("Cover", parent=body, alignment=TA_CENTER, firstLineIndent=0,
                                spaceAfter=12),
        "title": ParagraphStyle("Title", parent=body, fontName="TimesBold", fontSize=24 if not academic else 20,
                                leading=29, firstLineIndent=0, spaceAfter=13, textColor=ink,
                                alignment=TA_CENTER if academic else 0),
        "section": ParagraphStyle("Section", parent=body, fontName="TimesBold", fontSize=14, leading=19,
                                  firstLineIndent=0, spaceBefore=10, spaceAfter=6, textColor=ink,
                                  keepWithNext=True),
        "subsection": ParagraphStyle("Subsection", parent=body, fontName="TimesBold", firstLineIndent=0,
                                     spaceBefore=6, textColor=ink, keepWithNext=True),
        "list": ParagraphStyle("List", parent=body, leftIndent=20, firstLineIndent=0,
                              bulletIndent=3, bulletFontName="Times", spaceAfter=4),
        "reference": ParagraphStyle("Reference", parent=body, leftIndent=36, firstLineIndent=-36,
                                   spaceAfter=10),
        "code": ParagraphStyle("Code", parent=body, fontName="Courier", fontSize=9, leading=13,
                              backColor=colors.HexColor("#f3f5f3"), borderPadding=8,
                              firstLineIndent=0, spaceBefore=4, spaceAfter=9),
        "caption": ParagraphStyle("Caption", parent=body, fontSize=10, leading=14,
                                  firstLineIndent=0, fontName="TimesItalic", spaceAfter=3),
    }


def compose(source, academic):
    styles = make_styles(academic)
    flow = [Spacer(1, 128)] if academic else []
    cover, references, code = academic, False, None
    for raw in source.splitlines():
        line = raw.strip()
        if line.startswith("```"):
            if code is None:
                code = []
            else:
                flow.append(Preformatted("\n".join(code), styles["code"]))
                code = None
            continue
        if code is not None:
            code.append(raw)
            continue
        if not line:
            continue
        if line == "<!-- pagebreak -->":
            flow.append(PageBreak())
            cover = False
        elif line == "<!-- er-diagram -->":
            flow.extend((Paragraph("Figura 1. Relaciones principales del modelo de datos.", styles["caption"]),
                         diagram(), Paragraph("1:N significa uno a muchos. Un ítem de origen puede faltar en una respuesta histórica.", styles["caption"])))
        elif line.startswith("# "):
            flow.append(Paragraph(markup(line[2:]), styles["title"]))
        elif line.startswith("## "):
            references = line == "## Referencias"
            flow.append(Paragraph(markup(line[3:]), styles["section"]))
        elif line.startswith("### "):
            flow.append(Paragraph(markup(line[4:]), styles["subsection"]))
        elif line.startswith("- "):
            flow.append(Paragraph(markup(line[2:]), styles["list"], bulletText="•"))
        elif re.match(r"^\d+\. ", line):
            number, detail = line.split(" ", 1)
            flow.append(Paragraph(markup(detail), styles["list"], bulletText=number))
        else:
            style = "cover" if cover else "reference" if references else "body"
            flow.append(Paragraph(markup(line), styles[style]))
    return flow


def build(name):
    academic = name == "informe-tecnico"
    source = (ROOT / "docs" / f"{name}.md").read_text(encoding="utf-8")
    title = source.splitlines()[0][2:]
    document = SimpleDocTemplate(str(OUTPUT / f"{name}.pdf"), pagesize=letter, title=title,
                                 author="Proyecto académico ESPE", leftMargin=72, rightMargin=72,
                                 topMargin=65, bottomMargin=63)

    def page_number(canvas, _document):
        canvas.setFont("Times", 11)
        canvas.drawRightString(540, 752, str(canvas.getPageNumber()))
        if not academic:
            canvas.setStrokeColor(colors.HexColor("#cddbd1"))
            canvas.line(72, 48, 540, 48)
            canvas.setFont("Times", 10)
            canvas.setFillColor(GREEN)
            canvas.drawString(72, 34, "ISO-Guía 29110 · Documentación del proyecto")

    document.build(compose(source, academic), onFirstPage=page_number, onLaterPages=page_number)


if __name__ == "__main__":
    for family, filename in (("Times", "times.ttf"), ("TimesBold", "timesbd.ttf"),
                             ("TimesItalic", "timesi.ttf"), ("TimesBoldItalic", "timesbi.ttf")):
        pdfmetrics.registerFont(TTFont(family, str(FONT_DIR / filename)))
    pdfmetrics.registerFontFamily("Times", normal="Times", bold="TimesBold", italic="TimesItalic",
                                  boldItalic="TimesBoldItalic")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    for document_name in DOCUMENTS:
        build(document_name)
