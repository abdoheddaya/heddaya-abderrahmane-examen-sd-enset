import json
import re
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from PIL import Image

root = Path(__file__).resolve().parents[1]
docs = root / "docs"
document = Document()
document.core_properties.title = "Application bancaire distribuée — Rapport de projet"
document.core_properties.author = "Abderrahmane Heddaya"
document.core_properties.language = "fr-FR"
normal = document.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(10.5)
normal.paragraph_format.line_spacing = 1.15
normal.paragraph_format.space_after = Pt(6)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
for name, size in [("Title", 25), ("Heading 1", 13), ("Heading 2", 11)]:
    style = document.styles[name]
    style.font.name = "Times New Roman"
    style.font.size = Pt(size)
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.paragraph_format.space_before = Pt(10)
    style.paragraph_format.space_after = Pt(7)
    style.paragraph_format.keep_with_next = True
document.styles["Caption"].font.name = "Times New Roman"
document.styles["Caption"].font.size = Pt(9)
document.styles["Caption"].font.italic = True

def setup(section):
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2)
    section.bottom_margin = Cm(1.8)
    section.left_margin = Cm(2.2)
    section.right_margin = Cm(2.2)
    section.header_distance = Cm(.9)
    section.footer_distance = Cm(.9)

def text(value, size=None, center=False):
    paragraph = document.add_paragraph()
    if center:
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for index, part in enumerate(re.split(r"\*\*(.*?)\*\*", value)):
        run = paragraph.add_run(part)
        run.bold = index % 2 == 1
        if size:
            run.font.size = Pt(size)
    return paragraph

def space(points):
    paragraph = document.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.line_spacing = 1
    paragraph.add_run().font.size = Pt(points)

def figure(file, caption, height):
    path = docs / file
    with Image.open(path) as picture:
        width, source_height = picture.size
    scale = min(470 / width, height / source_height)
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.add_run().add_picture(str(path), width=Pt(width * scale), height=Pt(source_height * scale))
    paragraph = document.add_paragraph(caption, "Caption")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_after = Pt(10)

sections = {}
current = None
for line in (docs / "rapport.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("## "):
        current = line[3:]
        sections[current] = []
    elif current and line.strip() and not line.startswith("!["):
        sections[current].append(line)

def section(number):
    name = next(name for name in sections if name.startswith(str(number) + "."))
    document.add_heading(name, level=1)
    for value in sections[name]:
        text(value)

setup(document.sections[0])
space(20)
text("Université Hassan II de Casablanca", 12, True)
text("ENSET Mohammedia", 12, True)
space(75)
text("RAPPORT DE PROJET", 14, True)
space(12)
paragraph = document.add_paragraph("Application bancaire distribuée", "Title")
paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
text("CQRS, Event Sourcing et assistant MCP", 14, True)
space(45)
table = document.add_table(rows=0, cols=2)
table.columns[0].width = Cm(4)
table.columns[1].width = Cm(10)
for label, value in [
    ("Réalisé par", "Abderrahmane Heddaya"),
    ("Encadrant", "Pr. Mohamed YOUSSFI"),
    ("Module", "Systèmes distribués agentiques")
]:
    cells = table.add_row().cells
    cells[0].text = label
    cells[1].text = value
space(50)
text("Décembre 2026", 12, True)

body = document.add_section(WD_SECTION_START.NEW_PAGE)
setup(body)
body.header.is_linked_to_previous = False
body.footer.is_linked_to_previous = False
numbering = OxmlElement("w:pgNumType")
numbering.set(qn("w:start"), "1")
body._sectPr.append(numbering)
header = body.header.paragraphs[0]
header.text = "Application bancaire distribuée"
header.runs[0].font.size = Pt(8.5)
footer = body.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer.add_run("Abderrahmane Heddaya — ").font.size = Pt(8.5)
field = OxmlElement("w:fldSimple")
field.set(qn("w:instr"), "PAGE")
footer._p.append(field)

section(1)
document.add_heading("2. Conception", level=1)
concept = sections[next(name for name in sections if name.startswith("2."))]
text(concept[0])
figure("figures/architecture_style_plantuml.png", "Figure 1 — Architecture technique.", 245)
figure("figures/classes_style_plantuml.png", "Figure 2 — Diagramme de classes.", 175)
text(concept[1], 9)
document.add_page_break()

for number in range(3, 7):
    section(number)
document.add_page_break()

document.add_heading("Annexe A — Résultats des tests", level=1)
text("Synthèse établie à partir des preuves enregistrées dans docs/evidence.")
evidence = docs / "evidence"
rows = [("Validation", "Résultat")]
suites = json.loads((evidence / "unit-tests.json").read_text(encoding="utf-8"))["suites"]
rows.append(("Tests backend Maven", f"{sum(s['tests'] for s in suites)} tests ; {sum(s['failures'] + s['errors'] for s in suites)} échec(s)"))
for file, key, label in [("smoke.json", "checks", "Contrôles REST / Axon / MCP"), ("mcp-sdk.json", "results", "Serveurs MCP — SDK officiel")]:
    values = json.loads((evidence / file).read_text(encoding="utf-8"))[key]
    rows.append((label, f"{sum(bool(item['passed']) for item in values)}/{len(values)} validés"))
browser = json.loads((evidence / "browser-tests.json").read_text(encoding="utf-8"))
rows.append(("Parcours navigateur Playwright", f"{browser['passed']} réussis ; {browser['failed']} échec(s)"))
chat = json.loads((evidence / "chat.json").read_text(encoding="utf-8"))
rows.append(("Ollama et outils MCP", "Appel confirmé : " + chat["tools"]))
table = document.add_table(rows=0, cols=2)
table.style = "Table Grid"
for index, values in enumerate(rows):
    cells = table.add_row().cells
    for cell, value in zip(cells, values):
        cell.text = value
        for run in cell.paragraphs[0].runs:
            run.font.size = Pt(9)
            run.bold = index == 0
space(12)
figure("screenshots/00-tests-maven.png", "Figure 3 — Synthèse HTML des résultats XML Surefire, capturée dans le navigateur ; ce n'est pas une capture du terminal.", 330)
document.add_page_break()

document.add_heading("Annexe B — Interface et virements", level=1)
figure("screenshots/01-beneficiaires.png", "Figure 4 — Gestion des bénéficiaires dans l'interface minimaliste.", 275)
figure("screenshots/02-virement-pending.png", "Figure 5 — Création d'un virement à l'état PENDING.", 275)
document.add_page_break()

document.add_heading("Annexe C — Historique et assistant", level=1)
figure("screenshots/03-evenements-axon.png", "Figure 6 — Historique des événements d'un virement dans Axon Server.", 275)
figure("screenshots/04-assistant-mcp.png", "Figure 7 — Réponse d'Ollama après consultation des données via MCP.", 275)

path = docs / "rapport.docx"
document.save(path)
print("DOCX generated:", path)
