import datetime
import html
import json
import re
from pathlib import Path
import xml.etree.ElementTree as ET
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image, PageBreak, Table, TableStyle, KeepTogether

root = Path(__file__).resolve().parents[1]
docs = root / "docs"
evidence = docs / "evidence"
evidence.mkdir(parents=True, exist_ok=True)
font = "Times-Roman"
bold = "Times-Bold"
italic = "Times-Italic"
fonts = Path("C:/Windows/Fonts")
if (fonts / "times.ttf").exists():
    for name, file in [("Academic", "times.ttf"), ("AcademicBold", "timesbd.ttf"), ("AcademicItalic", "timesi.ttf")]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / file)))
    pdfmetrics.registerFontFamily("Academic", normal="Academic", bold="AcademicBold", italic="AcademicItalic", boldItalic="AcademicBold")
    font, bold, italic = "Academic", "AcademicBold", "AcademicItalic"

styles = {
    "body": ParagraphStyle("Body", fontName=font, fontSize=10.5, leading=14, alignment=TA_JUSTIFY, spaceAfter=7),
    "heading": ParagraphStyle("Heading", fontName=bold, fontSize=13, leading=17, spaceBefore=11, spaceAfter=8, keepWithNext=True),
    "caption": ParagraphStyle("Caption", fontName=italic, fontSize=9, leading=11, alignment=TA_CENTER, spaceBefore=6, spaceAfter=12),
    "note": ParagraphStyle("Note", fontName=font, fontSize=9, leading=11.5, alignment=TA_JUSTIFY, spaceAfter=8),
    "center": ParagraphStyle("Center", fontName=font, fontSize=12, leading=17, alignment=TA_CENTER),
    "title": ParagraphStyle("Title", fontName=bold, fontSize=25, leading=32, alignment=TA_CENTER),
    "subtitle": ParagraphStyle("Subtitle", fontName=font, fontSize=14, leading=20, alignment=TA_CENTER),
}

sections = {}
current = None
for line in (docs / "rapport.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("## "):
        current = line[3:]
        sections[current] = []
    elif current and line.strip() and not line.startswith("!["):
        sections[current].append(line)

def paragraph(text, style="body"):
    text = html.escape(text)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    return Paragraph(text, styles[style])

def section(number, notes=False):
    title = next(name for name in sections if name.startswith(str(number) + "."))
    items = [paragraph(title, "heading")]
    items.extend(paragraph(text, "note" if notes else "body") for text in sections[title])
    return items

def figure(path, caption, max_height, width=470):
    if not path.exists():
        raise FileNotFoundError(path)
    source_width, source_height = ImageReader(str(path)).getSize()
    scale = min(width / source_width, max_height / source_height)
    picture = Image(str(path), width=source_width * scale, height=source_height * scale)
    picture.hAlign = "CENTER"
    return KeepTogether([picture, paragraph(caption, "caption")])

suites = []
for path in sorted(root.glob("*/target/surefire-reports/TEST-*.xml")):
    suite = ET.parse(path).getroot()
    suites.append({
        "name": path.relative_to(root).parts[0] + " / " + suite.attrib["name"].rsplit(".", 1)[-1],
        "tests": int(suite.attrib["tests"]),
        "failures": int(suite.attrib.get("failures", 0)),
        "errors": int(suite.attrib.get("errors", 0)),
        "skipped": int(suite.attrib.get("skipped", 0))
    })
if suites:
    summary = {"generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(), "suites": suites}
    (evidence / "unit-tests.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    rows = "".join(f"<tr><td>{html.escape(s['name'])}</td><td>{s['tests']}</td><td>{s['failures']}</td><td>{s['errors']}</td></tr>" for s in suites)
    (evidence / "tests.html").write_text(f"""<!doctype html><html lang="fr"><meta charset="utf-8"><title>Résultats des tests</title><style>body{{font:16px Segoe UI;background:#f4f7f9;padding:50px;color:#183347}}h1{{color:#168472}}table{{background:white;border-collapse:collapse;width:100%}}td,th{{text-align:left;padding:15px;border-bottom:1px solid #ddd}}small{{color:#789}}</style><h1>Tests Maven — résultats Surefire</h1><p>{sum(s['tests'] for s in suites)} tests · {sum(s['failures'] + s['errors'] for s in suites)} échec(s)</p><table><tr><th>Suite exécutée</th><th>Tests</th><th>Échecs</th><th>Erreurs</th></tr>{rows}</table><p><small>Données lues dans les fichiers XML Surefire. Généré le {summary['generatedAt']}.</small></p></html>""", encoding="utf-8")
elif (evidence / "unit-tests.json").exists():
    suites = json.loads((evidence / "unit-tests.json").read_text(encoding="utf-8"))["suites"]

story = [
    Spacer(1, 24),
    paragraph("Université Hassan II de Casablanca", "center"),
    paragraph("ENSET Mohammedia", "center"),
    Spacer(1, 96),
    paragraph("RAPPORT DE PROJET", "subtitle"),
    Spacer(1, 24),
    paragraph("Application bancaire distribuée", "title"),
    Spacer(1, 14),
    paragraph("CQRS, Event Sourcing et assistant MCP", "subtitle"),
    Spacer(1, 65),
]
metadata = [
    [paragraph("Réalisé par", "body"), paragraph("Abderrahmane Heddaya", "body")],
    [paragraph("Encadrant", "body"), paragraph("Pr. Mohamed YOUSSFI", "body")],
    [paragraph("Module", "body"), paragraph("Systèmes distribués agentiques", "body")]
]
table = Table(metadata, colWidths=[100, 290], hAlign="CENTER")
table.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
story.extend([table, Spacer(1, 65), paragraph("Décembre 2026", "center"), PageBreak()])

story.extend(section(1))
story.append(paragraph("2. Conception", "heading"))
concept = sections[next(name for name in sections if name.startswith("2."))]
story.append(paragraph(concept[0]))
story.append(figure(docs / "figures/architecture_style_plantuml.png", "Figure 1 — Architecture technique.", 260))
story.append(figure(docs / "figures/classes_style_plantuml.png", "Figure 2 — Diagramme de classes.", 190))
story.append(paragraph(concept[1], "note"))
story.append(PageBreak())

story.extend(section(3))
story.extend(section(4))
story.extend(section(5))
story.extend(section(6))
story.append(PageBreak())

story.append(paragraph("Annexe A — Résultats des tests", "heading"))
story.append(paragraph("Synthèse établie à partir des preuves enregistrées dans docs/evidence."))
data = [[paragraph("Validation", "note"), paragraph("Résultat", "note")]]
if suites:
    count = sum(item["tests"] for item in suites)
    failures = sum(item["failures"] + item["errors"] for item in suites)
    data.append([paragraph("Tests backend Maven", "note"), paragraph(f"{count} tests ; {failures} échec(s)", "note")])
for file, key, label in [("smoke.json", "checks", "Contrôles REST / Axon / MCP"), ("mcp-sdk.json", "results", "Serveurs MCP — SDK officiel")]:
    path = evidence / file
    if path.exists():
        values = json.loads(path.read_text(encoding="utf-8"))[key]
        passed = sum(bool(item["passed"]) for item in values)
        data.append([paragraph(label, "note"), paragraph(f"{passed}/{len(values)} validés", "note")])
if (evidence / "browser-tests.json").exists():
    result = json.loads((evidence / "browser-tests.json").read_text(encoding="utf-8"))
    data.append([paragraph("Parcours navigateur Playwright", "note"), paragraph(f"{result['passed']} réussis ; {result['failed']} échec(s)", "note")])
if (evidence / "chat.json").exists():
    result = json.loads((evidence / "chat.json").read_text(encoding="utf-8"))
    data.append([paragraph("Ollama et outils MCP", "note"), paragraph("Appel confirmé : " + result["tools"], "note")])
table = Table(data, colWidths=[245, 225])
table.setStyle(TableStyle([
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("LINEABOVE", (0, 0), (-1, 0), .7, colors.black),
    ("LINEBELOW", (0, 0), (-1, 0), .5, colors.black),
    ("LINEBELOW", (0, -1), (-1, -1), .7, colors.black),
    ("TOPPADDING", (0, 0), (-1, -1), 7),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5)
]))
story.extend([table, Spacer(1, 24)])
story.append(figure(docs / "screenshots/00-tests-maven.png", "Figure 3 — Synthèse HTML des résultats XML Surefire, capturée dans le navigateur ; ce n'est pas une capture du terminal.", 360))
story.append(PageBreak())

story.append(paragraph("Annexe B — Interface et virements", "heading"))
story.append(figure(docs / "screenshots/01-beneficiaires.png", "Figure 4 — Gestion des bénéficiaires dans l'interface minimaliste.", 292))
story.append(figure(docs / "screenshots/02-virement-pending.png", "Figure 5 — Création d'un virement à l'état PENDING.", 292))
story.append(PageBreak())

story.append(paragraph("Annexe C — Historique et assistant", "heading"))
story.append(figure(docs / "screenshots/03-evenements-axon.png", "Figure 6 — Historique des événements d'un virement dans Axon Server.", 292))
story.append(figure(docs / "screenshots/04-assistant-mcp.png", "Figure 7 — Réponse d'Ollama après consultation des données via MCP.", 292))

def page_layout(canvas, document):
    if document.page == 1:
        return
    width, height = A4
    canvas.setStrokeColor(colors.HexColor("#777777"))
    canvas.setLineWidth(.4)
    canvas.line(2.2 * cm, height - 1.55 * cm, width - 2.2 * cm, height - 1.55 * cm)
    canvas.setFont(font, 8.5)
    canvas.drawString(2.2 * cm, height - 1.3 * cm, "Application bancaire distribuée")
    canvas.drawRightString(width - 2.2 * cm, height - 1.3 * cm, "ENSET Mohammedia")
    canvas.drawString(2.2 * cm, 1.2 * cm, "Abderrahmane Heddaya")
    canvas.drawRightString(width - 2.2 * cm, 1.2 * cm, str(document.page - 1))

SimpleDocTemplate(
    str(docs / "rapport.pdf"), pagesize=A4,
    leftMargin=2.2 * cm, rightMargin=2.2 * cm,
    topMargin=2 * cm, bottomMargin=1.8 * cm,
    title="Application bancaire distribuée — Rapport de projet",
    author="Abderrahmane Heddaya"
).build(story, onFirstPage=page_layout, onLaterPages=page_layout)
print("PDF generated:", docs / "rapport.pdf")
