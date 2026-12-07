from pathlib import Path
import json
import re
from reportlab.graphics.shapes import Drawing, Rect, String, Line, Polygon, PolyLine
from reportlab.graphics import renderPDF, renderSVG
from reportlab.lib import colors

ink = colors.HexColor("#202020")
light = colors.HexColor("#f4f4f4")
root = Path(__file__).resolve().parents[1]

def java_fields(module, area, name):
    path = root / module / "src/main/java/io/github/abdoheddaya/bank" / area / (name + ".java")
    source = path.read_text(encoding="utf-8")
    return [f"{name} : {type_name}" for type_name, name in re.findall(r"private\s+([\w<>]+)\s+(\w+)\s*;", source)]

def label(drawing, x, y, text, size=10, bold=False, anchor="middle"):
    drawing.add(String(x, y, text, fontName="Helvetica-Bold" if bold else "Helvetica",
                       fontSize=size, textAnchor=anchor, fillColor=ink))

def box(drawing, x, y, width, height, title, lines=(), size=10):
    drawing.add(Rect(x, y, width, height, fillColor=colors.white, strokeColor=ink, strokeWidth=.8))
    label(drawing, x + width / 2, y + height - 17, title, 11, True)
    for index, text in enumerate(lines):
        label(drawing, x + width / 2, y + height - 34 - index * 14, text, size)

def arrow(drawing, points, dashed=False, both=False):
    flattened = [value for point in points for value in point]
    drawing.add(PolyLine(flattened, strokeColor=ink, strokeWidth=.9, strokeDashArray=[4, 3] if dashed else None))
    def head(previous, end):
        x, y = end
        dx, dy = x - previous[0], y - previous[1]
        length = (dx * dx + dy * dy) ** .5
        ux, uy = dx / length, dy / length
        drawing.add(Polygon([x, y, x - 6 * ux - 3 * uy, y - 6 * uy + 3 * ux,
                             x - 6 * ux + 3 * uy, y - 6 * uy - 3 * ux], fillColor=ink, strokeColor=None))
    head(points[-2], points[-1])
    if both:
        head(points[1], points[0])

def architecture():
    drawing = Drawing(740, 500)
    box(drawing, 10, 445, 210, 45, "Keycloak", ["OIDC / PKCE ; hôte :18080"])
    box(drawing, 260, 445, 220, 45, "Angular 21 / Nginx", ["Navigateur ; hôte :4200"])
    arrow(drawing, [(260, 467), (220, 467)], both=True)
    box(drawing, 260, 360, 220, 50, "gateway-service :8888", ["Spring Cloud Gateway réactive"])
    arrow(drawing, [(370, 445), (370, 410)])
    label(drawing, 385, 427, "HTTP /api + JWT", 9, anchor="start")
    box(drawing, 10, 360, 210, 50, "discovery-service :8761", ["Eureka ; hôte local :18761"])
    box(drawing, 520, 360, 210, 50, "config-service :9999", ["Dépôt natif ; hôte local :19999"])
    arrow(drawing, [(220, 385), (260, 385)], dashed=True, both=True)
    arrow(drawing, [(520, 385), (480, 385)], dashed=True)
    label(drawing, 120, 423, "Découverte et enregistrement HTTP", 9)
    label(drawing, 625, 423, "Configuration HTTP des 4 clients", 9)
    for x, name, port in [(10, "beneficiary-service", 8081), (260, "transfer-service", 8082)]:
        drawing.add(Rect(x, 125, 220, 180, fillColor=light, strokeColor=ink, strokeWidth=1))
        label(drawing, x + 110, 287, f"{name} :{port}", 11, True)
        box(drawing, x + 10, 250, 200, 28, "Command : agrégat Axon")
        box(drawing, x + 10, 205, 200, 28, "Query : JPA, REST et MCP")
        box(drawing, x + 10, 145, 200, 40, "H2 fichier", ["Projection + jetons Axon"], size=9)
        arrow(drawing, [(x + 110, 205), (x + 110, 185)], both=True)
    box(drawing, 520, 175, 210, 130, "chat-bot-service :8083",
        ["Spring AI / ChatClient", "McpReadClient (HTTP JSON-RPC)", "Jeton utilisateur relayé", "Aucun accès aux commandes"])
    arrow(drawing, [(370, 360), (370, 335), (120, 335), (120, 305)])
    arrow(drawing, [(370, 335), (370, 305)])
    arrow(drawing, [(370, 335), (625, 335), (625, 305)])
    label(drawing, 428, 347, "HTTP / JWT", 9)
    arrow(drawing, [(520, 219), (470, 219)], dashed=True)
    arrow(drawing, [(520, 235), (505, 235), (505, 320), (245, 320), (245, 219), (220, 219)], dashed=True)
    label(drawing, 412, 309, "MCP HTTP : lecture seule", 9)
    box(drawing, 260, 20, 220, 65, "Axon Server :8124 (gRPC)", ["Command / Query / Event Bus", "Event Store persistant ; UI :18024"])
    arrow(drawing, [(120, 125), (120, 95), (355, 95), (355, 85)], both=True)
    arrow(drawing, [(375, 125), (375, 85)], both=True)
    label(drawing, 165, 107, "gRPC : commandes, requêtes, événements", 9, anchor="start")
    box(drawing, 520, 20, 210, 65, "Ollama :11434", ["Modèle qwen2.5:1.5b", "Aucun accès aux bases"])
    arrow(drawing, [(625, 175), (625, 85)], both=True)
    label(drawing, 639, 126, "HTTP", 9, anchor="start")
    label(drawing, 370, 3, "Démonstration : HTTP local. HTTPS et mTLS : mesures proposées pour la production.", 9)
    return drawing

def class_box(drawing, x, y, width, title, fields, stereotype=None):
    header = 40 if stereotype else 27
    height = header + len(fields) * 14 + 10
    drawing.add(Rect(x, y, width, height, fillColor=colors.white, strokeColor=ink, strokeWidth=.9))
    if stereotype:
        label(drawing, x + width / 2, y + height - 13, stereotype, 8.5)
    label(drawing, x + width / 2, y + height - header + 9, title, 11, True)
    drawing.add(Line(x, y + height - header, x + width, y + height - header, strokeColor=ink, strokeWidth=.7))
    for index, field in enumerate(fields):
        label(drawing, x + 10, y + height - header - 17 - 14 * index, field, 10, anchor="start")
    return height

def classes():
    drawing = Drawing(740, 480)
    class_box(drawing, 10, 245, 275, "BeneficiaryEntity",
              java_fields("beneficiary-service", "beneficiary/query", "BeneficiaryEntity"), "<< Entity / modèle de lecture >>")
    class_box(drawing, 390, 217, 340, "TransferEntity",
              java_fields("transfer-service", "transfer/query", "TransferEntity"), "<< Entity / modèle de lecture >>")
    arrow(drawing, [(390, 331), (285, 331)], dashed=True)
    label(drawing, 337, 350, "beneficiaryId", 9)
    label(drawing, 337, 314, "référence logique", 9)
    label(drawing, 337, 301, "pas de relation JPA", 9)
    class_box(drawing, 10, 105, 275, "BeneficiaryAggregate",
              java_fields("beneficiary-service", "beneficiary/command", "BeneficiaryAggregate"))
    class_box(drawing, 390, 105, 340, "TransferAggregate",
              java_fields("transfer-service", "transfer/command", "TransferAggregate"))
    arrow(drawing, [(147, 184), (147, 245)], dashed=True)
    arrow(drawing, [(560, 184), (560, 217)], dashed=True)
    label(drawing, 158, 224, "événements puis projection", 9, anchor="start")
    class_box(drawing, 10, 7, 220, "PersonType", ["PHYSIQUE, MORALE"], "<< enum >>")
    class_box(drawing, 250, 7, 235, "TransferType", ["NORMAL, INSTANTANE"], "<< enum >>")
    class_box(drawing, 505, 7, 225, "TransferStatus", ["PENDING, EXECUTED", "REJECTED, CANCELED"], "<< enum >>")
    label(drawing, 370, 469, "Types exacts du code Java ; UUID créés puis transportés sous forme de String.", 10)
    return drawing

def export():
    directory = Path(__file__).resolve().parents[1] / "docs/figures"
    directory.mkdir(parents=True, exist_ok=True)
    for name, drawing in [("architecture_corrected", architecture()), ("classes_corrected", classes())]:
        renderPDF.drawToFile(drawing, str(directory / (name + ".pdf")))
        renderSVG.drawToFile(drawing, str(directory / (name + ".svg")))
    analysis = {name: java_fields(module, area, name) for module, area, name in [
        ("beneficiary-service", "beneficiary/query", "BeneficiaryEntity"),
        ("transfer-service", "transfer/query", "TransferEntity"),
        ("beneficiary-service", "beneficiary/command", "BeneficiaryAggregate"),
        ("transfer-service", "transfer/command", "TransferAggregate")
    ]}
    evidence = root / "docs/evidence/audit"
    evidence.mkdir(parents=True, exist_ok=True)
    (evidence / "class-fields.json").write_text(json.dumps(analysis, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Corrected vector diagrams exported:", directory)

if __name__ == "__main__":
    export()
