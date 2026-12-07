import datetime
import html
import json
from pathlib import Path
import re
import xml.etree.ElementTree as ET
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, PageBreak, NextPageTemplate, Table, TableStyle
from report_diagrams import architecture, classes, export

root = Path(__file__).resolve().parents[1]
docs = root / "docs"
directory = docs / "evidence/audit"
audit = json.loads((directory / "execution.json").read_text(encoding="utf-8"))
font, bold, italic = "Times-Roman", "Times-Bold", "Times-Italic"
fonts = Path("C:/Windows/Fonts")
if (fonts / "times.ttf").exists():
    for name, file in [("Academic", "times.ttf"), ("AcademicBold", "timesbd.ttf"), ("AcademicItalic", "timesi.ttf")]:
        pdfmetrics.registerFont(TTFont(name, str(fonts / file)))
    pdfmetrics.registerFontFamily("Academic", normal="Academic", bold="AcademicBold", italic="AcademicItalic", boldItalic="AcademicBold")
    font, bold, italic = "Academic", "AcademicBold", "AcademicItalic"
styles = {
    "body": ParagraphStyle("Body", fontName=font, fontSize=10.5, leading=14, alignment=TA_JUSTIFY, spaceAfter=8),
    "heading": ParagraphStyle("Heading", fontName=bold, fontSize=13, leading=17, spaceBefore=8, spaceAfter=9, keepWithNext=True),
    "caption": ParagraphStyle("Caption", fontName=italic, fontSize=9, leading=12, spaceBefore=7, spaceAfter=5),
    "note": ParagraphStyle("Note", fontName=font, fontSize=9, leading=12, spaceAfter=7),
    "cell": ParagraphStyle("Cell", fontName=font, fontSize=9.3, leading=12),
    "center": ParagraphStyle("Center", fontName=font, fontSize=12, leading=17, alignment=TA_CENTER, spaceAfter=8),
    "title": ParagraphStyle("Title", fontName=bold, fontSize=25, leading=32, alignment=TA_CENTER),
}

def p(value, style="body"):
    value = html.escape(str(value))
    value = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", value)
    return Paragraph(value, styles[style])

sections = {}
current = None
for line in (docs / "rapport.md").read_text(encoding="utf-8").splitlines():
    if line.startswith("## "):
        current = line[3:]
        sections[current] = []
    elif current and line.strip() and not line.startswith(("![", "|")):
        sections[current].append(line)

def section(number, indices=None):
    name = next(name for name in sections if name.startswith(str(number) + "."))
    values = sections[name] if indices is None else [sections[name][index] for index in indices]
    return [p(name, "heading")] + [p(value) for value in values]

def table(rows, widths):
    content = [[p(value, "cell") for value in row] for row in rows]
    item = Table(content, colWidths=widths, repeatRows=1, hAlign="LEFT")
    item.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eeeeee")),
        ("GRID", (0, 0), (-1, -1), .45, colors.HexColor("#888888")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7)
    ]))
    return item

def image(path, width, height):
    source_width, source_height = ImageReader(str(path)).getSize()
    scale = min(width / source_width, height / source_height)
    result = Image(str(path), width=source_width * scale, height=source_height * scale)
    result.hAlign = "CENTER"
    return result

def diagram(drawing):
    scale = min(740 / drawing.width, 440 / drawing.height)
    drawing.scale(scale, scale)
    drawing.width *= scale
    drawing.height *= scale
    return drawing

suites = []
for path in sorted(root.glob("*/target/surefire-reports/TEST-*.xml")):
    values = ET.parse(path).getroot().attrib
    suites.append({"name": path.relative_to(root).parts[0] + " / " + values["name"].rsplit(".", 1)[-1],
                   "tests": int(values["tests"]), "failures": int(values.get("failures", 0)),
                   "errors": int(values.get("errors", 0)), "skipped": int(values.get("skipped", 0))})
log_path = directory / "maven-verify.txt"
raw = log_path.read_bytes()
log = raw.decode("utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig", errors="replace")
log = "\n".join(line.rstrip() for line in log.splitlines()).rstrip() + "\n"
with log_path.open("w", encoding="utf-8", newline="\n") as output:
    output.write(log)
maven = {
    "command": "./mvnw.cmd -B -ntp verify",
    "buildSuccess": "BUILD SUCCESS" in log and "BUILD FAILURE" not in log,
    "finishedAt": next((line.split("Finished at:", 1)[1].strip() for line in log.splitlines() if "Finished at:" in line), None),
    "tests": sum(item["tests"] for item in suites),
    "failures": sum(item["failures"] + item["errors"] for item in suites),
    "suites": suites
}
(directory / "maven-summary.json").write_text(json.dumps(maven, ensure_ascii=False, indent=2), encoding="utf-8")
export()
run = audit.get("githubActions", {})
date = audit.get("completedAt", audit["startedAt"])
story = []
pages = []
orientation = "portrait"

def new_page(title, target="portrait"):
    global orientation
    if story:
        story.extend([NextPageTemplate(target), PageBreak()])
    orientation = target
    pages.append({"title": title, "orientation": target})
    if title:
        story.append(p(title, "heading"))

new_page("")
story.extend([
    Spacer(1, 25), p("Université Hassan II de Casablanca", "center"), p("ENSET Mohammedia", "center"),
    Spacer(1, 65), p("RAPPORT D’EXAMEN", "center"), Spacer(1, 20),
    p("Systèmes distribués agentiques", "title"), Spacer(1, 14),
    p("POC bancaire : CQRS, Event Sourcing et MCP", "center"), Spacer(1, 45)
])
story.append(table([
    ["Réalisé par", "Abderrahmane HEDDAYA"],
    ["Filière / classe", "II-BDCC — 3e année"],
    ["Année universitaire", "2026–2027"],
    ["Encadrant", "Pr. Mohamed YOUSSFI"]
], [160, 310]))
story.extend([Spacer(1, 36), p("Rapport révisé à partir du code et des preuves d’exécution.", "center"), p("Audit du 7 décembre 2026", "center")])

new_page("1. Préparation et couverture de l’énoncé")
story.extend([p(value) for value in sections[next(name for name in sections if name.startswith("1."))]])
story.append(table([
    ["N°", "Élément traité", "État / preuve"],
    ["1", "Maven, dépôt privé et remise", "Projet et rapport présents ; cadence originale et remises non attestées ; publication différée."],
    ["2", "Architecture et classes", "Deux diagrammes corrigés, vectoriels et en grand format."],
    ["3", "Bénéficiaires / CQRS / ES", "Code relu, tests d’agrégats et HTTP T01–T02."],
    ["4", "Virements / règles / états", "Tests HTTP T03–T07 ; événements et projections observés."],
    ["5", "Assistant MCP", "Deux serveurs testés par SDK ; appel list_transfers confirmé."],
    ["6", "Eureka / Gateway / Config", "Quatre applications UP ; routage et configuration réellement lus."],
    ["7", "Frontend Angular", "Sources et captures existantes ; tests navigateur antérieurs identifiés."],
    ["8", "DevOps", "Build/tests/images réussis au SHA enregistré ; Docker local UP ; deploy distant skipped."],
    ["9", "Sécurité", "Contrôles JWT/propriétaire exécutés ; durcissements de production séparés."]
], [45, 150, 275]))
story.append(p("Lecture des preuves : les annexes API/Docker/Actions sont des restitutions HTML de données réelles. Seule la capture Eureka est prise directement dans son interface Web ; elles ne sont jamais présentées comme Postman, un terminal ou GitHub Web.", "note"))

new_page("2. Architecture technique corrigée — question 2", "landscape")
story.append(p("Angular ; MCP dans les parties Query ; H2 fichier par service ; Axon Server distinct des bases de lecture.", "note"))
story.append(diagram(architecture()))
story.append(p("Figure 1 — Architecture de la pile locale. Les flèches MCP visent les endpoints Query, jamais H2 directement. Les composants Command/Query sont dans le même service déployé.", "caption"))

new_page("2. Diagramme de classes corrigé — question 2", "landscape")
story.append(p("Attributs des quatre classes extraits des sources Java par scripts/report_diagrams.py.", "note"))
story.append(diagram(classes()))
story.append(p("Figure 2 — Entités de lecture et agrégats, noms et types exacts. beneficiaryId est une référence logique ; aucun lien JPA interservices. Les DTO de lecture sont BeneficiaryView et TransferView.", "caption"))

new_page("3. CQRS et Event Sourcing — question 3")
story.extend(section(3)[1:])
story.append(p("Trace concrète de l’audit", "heading"))
event_record = next((item for item in audit["records"] if item["id"] == "axon-events"), None)
if event_record and event_record["status"] == 200:
    story.append(p("La lecture de l’Event Store du virement testé a renvoyé HTTP 200. Le flux contient :"))
    story.append(table([["Séquence", "Événement"], *[[item["sequence"], item["type"]] for item in event_record["response"]]], [70, 400]))
    story.append(p("Le GET de la projection a ensuite confirmé EXECUTED. Le test ne conclut pas à une mise à jour synchrone : il attend explicitement la projection. La relecture de l’agrégat est le mécanisme du framework ; aucun test distinct de reconstruction complète des bases n’est revendiqué.", "note"))
else:
    story.append(p("Preuve de lecture des événements absente ou non concluante ; aucun résultat n’est présumé."))

new_page("4. Règles de virement et tableau des tests — question 4")
values = sections[next(name for name in sections if name.startswith("4."))]
story.extend(p(value) for value in values[:2])
story.append(p(f"Audit HTTP terminé le {date}. Exécution Maven locale : {maven['tests']} tests, {maven['failures']} échec(s), BUILD SUCCESS = {maven['buildSuccess']}.", "note"))
rows = [["Cas testé", "Résultat attendu", "Résultat réellement observé"]]
for case in audit["cases"]:
    if case["id"].startswith("T"):
        rows.append([case["id"] + " — " + case["label"], case["expected"], case["observed"] + (" ; conforme" if case["passed"] else " ; ÉCHEC")])
story.append(table(rows, [165, 135, 170]))
story.append(Spacer(1, 10))
story.extend(p(value, "note") for value in values[2:])
story.append(p("Provenance : execution.json contient les requêtes, réponses, dates et états relus. maven-summary.json et maven-verify.txt documentent la nouvelle exécution des tests backend.", "note"))

new_page("5 à 7. MCP, services techniques et interface")
for number in [5, 6, 7]:
    story.extend(section(number))
story.append(table([["Client Eureka", "État observé"], *[[item["name"], ", ".join(instance["status"] for instance in item["instances"])] for item in audit.get("registeredApplications", [])]], [300, 170]))

new_page("8. DevOps : quatre étapes distinctes — question 8")
story.extend(section(8)[1:])
job_status = {job["name"]: job["conclusion"] for job in run.get("jobs", [])}
story.append(table([
    ["Étape", "Exécution / preuve", "État"],
    ["Compilation", "Maven et Angular dans les jobs backend/frontend.", str(job_status.get("backend", "non disponible")) + " / " + str(job_status.get("frontend", "non disponible"))],
    ["Tests", "Maven verify en local et en CI ; HTTP/MCP séparément sur Docker.", f"{maven['tests']} tests locaux ; {maven['failures']} échec(s)"],
    ["Images", "docker compose build dans containers.", str(job_status.get("containers", "non disponible"))],
    ["Déploiement", "Pile locale observée via Docker ; job distant conditionnel.", "Local : exécuté ; distant : " + str(job_status.get("deploy", "preuve absente"))]
], [80, 285, 105]))
if run:
    story.extend([Spacer(1, 12), p("Exécution GitHub vérifiée : " + str(run["id"]), "note"), p("SHA : " + run["headSha"], "note"), p(run["url"], "note")])
else:
    story.append(p("Résultat GitHub non accessible : " + audit.get("githubActionsError", "preuve manquante"), "note"))

new_page("9. Sécurité vérifiée et proposition de production")
story.extend(section(9)[1:])
story.append(table([["Contrôle HTTP", "Attendu", "Observé"], *[[case["label"], case["expected"], case["observed"]] for case in audit["cases"] if case["id"].startswith("S")]], [245, 110, 115]))
for filename, title in [("npm-production.json", "Dépendances npm de production"), ("npm-all.json", "npm, outillage inclus")]:
    path = directory / filename
    if path.exists():
        result = json.loads(path.read_text(encoding="utf-8-sig"))
        counts = result.get("metadata", {}).get("vulnerabilities", {})
        story.append(p(title + " : " + str(counts.get("total", "non disponible")) + " alertes ; sévérité élevée : " + str(counts.get("high", "non disponible")) + ". Les alertes d’outillage ne sont pas masquées par le succès du contrôle CI limité à la production.", "note"))

def annex(title, filename, caption, target="portrait", note=None):
    new_page(title, target)
    if note:
        story.append(p(note, "note"))
    path = docs / "screenshots/audit" / filename
    if not path.exists():
        story.append(p("Capture indisponible : " + filename + ". Aucun résultat visuel n’a été inventé."))
        return
    if target == "landscape":
        max_width, max_height = 740, 440
    else:
        max_width, max_height = 470, 620
    story.append(image(path, max_width, max_height))
    story.append(p(caption, "caption"))

annex("Annexe A — RIB valide et invalide", "api-rib.png", "Figure 3 — Requêtes et réponses réelles T01–T02. Capture d’une restitution HTML, pas d’un client REST natif.")
annex("Annexe B — Seuil strictement supérieur à 100 DH", "api-amount.png", "Figure 4 — T03 : 100 DH refusé ; T04 : 100,01 DH accepté. Les projections PENDING sont vérifiées dans execution.json.")
annex("Annexe C — Solde et transition autorisée", "api-balance-execution.png", "Figure 5 — T05 : solde insuffisant ; T06 : PENDING vers EXECUTED. Statuts réellement reçus.")
annex("Annexe D — Transition interdite et état conservé", "api-final-state.png", "Figure 6 — T07 : EXECUTED vers CANCELED refusé, puis GET confirmant EXECUTED.")
annex("Annexe E — Requête traversant la Gateway", "gateway.png", "Figure 7 — GET via :8888/api/query et GET direct sur :8081/query. HTTP 200 et réponses identiques.", note="Preuve de routage : gatewayVerified = " + str(audit.get("gatewayVerified")) + ". Le jeton n’est jamais enregistré dans les pièces jointes.")

new_page("Annexe F — Eureka et Config Server", "landscape")
story.append(p("Capture native du tableau d’instances d’Eureka ; restitution des propriétés JSON réellement servies par Config Server.", "note"))
story.append(image(docs / "screenshots/audit/eureka.png", 740, 130))
story.append(p("Figure 8 — Interface Eureka, http://localhost:18761 : les quatre clients sont UP.", "caption"))
story.append(image(docs / "screenshots/audit/config-server.png", 740, 260))
story.append(p("Figure 9 — GET http://localhost:19999/beneficiary-service/default. propertySources et valeurs retournées, sans secrets.", "caption"))

annex("Annexe G — Services Docker démarrés", "docker.png", "Figure 10 — Tableau obtenu depuis docker compose ps -a --format json. Ce n’est pas une capture de terminal. ollama-init est un job ponctuel terminé avec code 0.", "landscape")
annex("Annexe H — Pipeline GitHub Actions", "github-actions.png", "Figure 11 — Données réelles de l’API GitHub Actions, pas une capture de GitHub Web. Les jobs backend/frontend/containers ont réussi ; deploy est skipped.", "landscape")
annex("Annexe I — Appel d’un outil MCP par l’assistant", "assistant-mcp.png", "Figure 12 — Réponse HTTP réelle et champ tools renvoyé par le backend après l’appel MCP.", note="Appel list_transfers effectivement confirmé : " + str(audit.get("assistantToolVerified")) + ". Cette preuve ne certifie pas toutes les formulations du modèle.")

def layout(canvas, doc):
    if doc.page == 1:
        return
    width, height = canvas._pagesize
    canvas.setStrokeColor(colors.HexColor("#777777"))
    canvas.setLineWidth(.4)
    canvas.line(40, height - 31, width - 40, height - 31)
    canvas.setFont(font, 8.5)
    canvas.drawString(40, height - 23, "Examen final — Systèmes distribués agentiques")
    canvas.drawRightString(width - 40, height - 23, "ENSET Mohammedia")
    canvas.drawString(40, 17, "Abderrahmane HEDDAYA")
    canvas.drawRightString(width - 40, 17, str(doc.page - 1))

document = BaseDocTemplate(str(docs / "rapport.pdf"), title="Examen final — POC bancaire, rapport vérifié", author="Abderrahmane HEDDAYA")
portrait_frame = Frame(62, 42, A4[0] - 124, A4[1] - 94, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
wide = landscape(A4)
landscape_frame = Frame(40, 30, wide[0] - 80, wide[1] - 71, leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
document.addPageTemplates([
    PageTemplate(id="portrait", frames=[portrait_frame], pagesize=A4, onPage=layout),
    PageTemplate(id="landscape", frames=[landscape_frame], pagesize=wide, onPage=layout)
])
document.build(story)
(directory / "report-plan.json").write_text(json.dumps({"generatedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(), "plannedPages": pages}, ensure_ascii=False, indent=2), encoding="utf-8")
print("Verified report generated:", docs / "rapport.pdf")
