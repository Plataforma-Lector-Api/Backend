"""Genera PDF, DOCX y presentación con diagramas locales, sin servicios externos.

Uso desde la raíz: python docs/entrega-3/generar_entregables.py
Dependencias opcionales: docs/entrega-3/requirements-docs.txt
La fuente académica es INFORME_ENTREGA_3.md; los esquemas dibujados abajo
representan sus mismos actores, flujos y entidades, no ejecutan Mermaid.
"""

from __future__ import annotations

import hashlib
import html
import math
import re
import textwrap
from pathlib import Path

from docx import Document
from docx.shared import Inches as DocInches
from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    Image as PDFImage,
)
from reportlab.platypus import (
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent
FIGURES = ROOT / "figuras"
FONT = Path("C:/Windows/Fonts/arial.ttf")
if not FONT.exists():
    FONT = Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
NAVY = "#172C38"
TEAL = "#007C80"


def font(size: int):
    return ImageFont.truetype(str(FONT), size)


def canvas(title: str, height=1080):
    image = Image.new("RGB", (1900, height), "#F4F7F8")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 1900, 100), fill=NAVY)
    draw.text((45, 25), title, font=font(37), fill="white")
    return image, draw


def box(draw, rect, title, body=""):
    x, y, right, bottom = rect
    draw.rounded_rectangle(rect, radius=18, fill="white", outline=TEAL, width=4)
    title_lines = textwrap.wrap(title, max(18, int((right - x - 40) / 17)))
    for i, line in enumerate(title_lines):
        draw.text((x + 20, y + 15 + i * 37), line, fill=NAVY, font=font(32))
    for i, line in enumerate(body.splitlines()):
        draw.text((x + 20, y + 30 + len(title_lines) * 37 + i * 38), line, fill=NAVY, font=font(27))


def arrow(draw, start, end, label=""):
    draw.line((start, end), fill=TEAL, width=5)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    points = [end]
    for delta in (-0.45, 0.45):
        points.append(
            (end[0] - 20 * math.cos(angle + delta), end[1] - 20 * math.sin(angle + delta))
        )
    draw.polygon(points, fill=TEAL)
    if label:
        draw.text(
            ((start[0] + end[0]) / 2 + 12, (start[1] + end[1]) / 2 - 35),
            label,
            font=font(25),
            fill=NAVY,
        )


def save(image, number):
    path = FIGURES / f"figura-{number:02}.png"
    image.save(path)
    return path


def architecture():
    image, draw = canvas("Arquitectura desplegada y servicio adicional")
    box(
        draw,
        (50, 165, 570, 355),
        "Navegador / React",
        "Vercel: frontend y proxy /api/*\nCookies HttpOnly, mismo origen",
    )
    box(
        draw,
        (730, 165, 1260, 355),
        "FastAPI / Render",
        "Reglas de negocio y RBAC\nGET y HEAD /ready",
    )
    box(
        draw,
        (1390, 165, 1850, 355),
        "UptimeRobot",
        "HTTP(S) cada 5 minutos\nAlertas al titular; UP observado",
    )
    box(
        draw,
        (370, 550, 925, 825),
        "PostgreSQL / Neon",
        "Socios y sesiones\nEjemplares y préstamos\nNotificaciones\nReservas: solo tabla, sin flujo",
    )
    box(
        draw,
        (1110, 550, 1800, 825),
        "MongoDB Atlas + GridFS",
        "Catálogo y etiquetas\nReseñas, biblioteca y progreso\nEspejo histórico de usuarios\nPDF/EPUB privados vía API",
    )
    arrow(draw, (570, 265), (730, 265))
    arrow(draw, (1390, 305), (1260, 305))
    arrow(draw, (900, 355), (650, 550), "SQL")
    arrow(draw, (1100, 355), (1380, 550), "PyMongo")
    draw.text(
        (70, 930),
        "R2: adaptador opcional, NO activado. No representa un servicio operativo.",
        font=font(31),
        fill=NAVY,
    )
    return save(image, 1)


def use_cases():
    image, draw = canvas("Casos de uso: visitantes, lectores y administradores", 1200)
    groups = [
        ("Visitante", ["Explorar y buscar catálogo", "Registrarse e iniciar sesión"]),
        (
            "Lector",
            [
                "Biblioteca, reseñas y perfil",
                "Leer PDF/EPUB y guardar progreso",
                "Solicitar, consultar y devolver",
                "Consultar y marcar notificaciones",
            ],
        ),
        (
            "Administrador",
            [
                "Crear cuentas, roles y bajas",
                "CRUD de catálogo y archivos",
                "CRUD de ejemplares / stock",
                "Dashboard y préstamos globales",
            ],
        ),
    ]
    for row, (actor, actions) in enumerate(groups):
        y = 150 + row * 335
        box(draw, (50, y + 60, 440, y + 200), actor)
        rects = []
        for col, action in enumerate(actions):
            x = 700 + (col % 2) * 600
            top = y + (col // 2) * 140
            arrow(draw, (440, y + 130), (x, top + 60))
            rects.append(((x, top, x + 550, top + 115), action))
        for rect, action in rects:
            box(draw, rect, action)
    return save(image, 2)


def sequence(number, title, actors, messages):
    height = 260 + len(messages) * 80
    image, draw = canvas(title, height)
    xs = [130 + i * (1640 / (len(actors) - 1)) for i in range(len(actors))]
    for i, actor in enumerate(actors):
        x = xs[i]
        draw.rounded_rectangle((x - 125, 130, x + 125, 205), radius=12, fill=TEAL)
        draw.text((x - 110, 150), actor, font=font(28), fill="white")
        draw.line((x, 205, x, height - 30), fill="#A8BEC5", width=3)
    for row, (source, target, label) in enumerate(messages):
        y = 250 + row * 80
        start, end = xs[source], xs[target]
        if start == end:
            draw.line(
                (start, y, start + 75, y, start + 75, y + 35, start, y + 35), fill=TEAL, width=4
            )
            draw.text((start + 90, y - 5), label, font=font(27), fill=NAVY)
        else:
            arrow(draw, (start, y + 30), (end, y + 30))
            draw.text((min(start, end) + 10, y - 10), label, font=font(28), fill=NAVY)
    return save(image, number)


def relational():
    image, draw = canvas("Modelo relacional implementado: tipos y referencias", 1510)
    entities = [
        (
            "socios",
            "PK id: varchar(24)\nnombre, email UNIQUE\npassword_hash, rol, estado\navatar_url, bio\ncreated_at, updated_at\nlast_login_at",
        ),
        (
            "refresh_tokens",
            "PK id: varchar(36)\nFK socio_id: varchar(24)\ntoken_hash UNIQUE\nexpires_at, revoked_at\ncreated_at",
        ),
        (
            "notificaciones",
            "PK id: varchar(36)\nFK socio_id: varchar(24)\ntipo, titulo, mensaje, link\nleida: boolean\ncreated_at",
        ),
        (
            "ejemplares",
            "PK id: varchar(36)\ncontenido_id: varchar(24)\ncodigo UNIQUE, ubicacion\nestado, created_at\nReferencia lógica a Mongo",
        ),
        (
            "prestamos",
            "PK id: varchar(36)\nFK socio_id: varchar(24)\nFK ejemplar_id: varchar(36)\nfecha_prestamo\nfecha_vencimiento\nfecha_devolucion, estado",
        ),
        (
            "reservas [sin flujo]",
            "PK id: varchar(36)\nFK socio_id: varchar(24)\ncontenido_id: varchar(24)\nfecha_reserva, expira_at\nestado",
        ),
    ]
    for i, (title, body) in enumerate(entities):
        x, y = 35 + i % 3 * 630, 180 + i // 3 * 610
        box(draw, (x, y, x + 580, y + 400), title, body)
    arrow(draw, (615, 250), (665, 250), "")
    arrow(draw, (615, 900), (665, 900), "")
    draw.text((617, 212), "1:N", font=font(23), fill=NAVY)
    draw.text((617, 862), "1:N", font=font(23), fill=NAVY)
    # Routes in the free gutters keep relationships away from entity attributes.
    draw.line((325, 180, 325, 135, 1585, 135), fill=TEAL, width=4)
    arrow(draw, (1585, 135), (1585, 180))
    draw.text((1000, 105), "socios → notificaciones 1:N", font=font(25), fill=NAVY)
    draw.line((315, 580, 315, 650, 900, 650), fill=TEAL, width=4)
    arrow(draw, (900, 650), (900, 790))
    draw.text((365, 612), "socios → prestamos 1:N", font=font(25), fill=NAVY)
    draw.line((615, 500, 640, 500, 640, 710, 1590, 710), fill=TEAL, width=4)
    arrow(draw, (1590, 710), (1590, 790))
    draw.text((1070, 670), "socios → reservas 1:N", font=font(25), fill=NAVY)
    draw.text(
        (45, 1270),
        "Relaciones: socio 1:N sesiones, préstamos, notificaciones y reservas.",
        font=font(32),
        fill=NAVY,
    )
    draw.text(
        (45, 1320),
        "Ejemplar 1:N préstamos históricos. No hay FK entre SQL y MongoDB.",
        font=font(32),
        fill=NAVY,
    )
    draw.text(
        (45, 1370),
        "Fechas: TIMESTAMPTZ. Estados: VARCHAR validado por aplicación, sin CHECK SQL.",
        font=font(30),
        fill=NAVY,
    )
    return save(image, 8)


def diagrams():
    FIGURES.mkdir(exist_ok=True)
    result = [architecture(), use_cases()]
    result.append(
        sequence(
            3,
            "Secuencia: registro, sesión y validación SQL",
            ["Usuario", "Frontend", "API", "PostgreSQL", "Mongo"],
            [
                (0, 1, "Nombre, email y contraseña"),
                (1, 2, "POST /auth/register"),
                (2, 3, "INSERT socio con hash Argon2"),
                (2, 4, "Upsert espejo con mismo ID"),
                (1, 2, "POST /auth/login"),
                (2, 3, "Credencial, estado y hash refresh"),
                (2, 1, "{user} + cookies HttpOnly"),
                (1, 2, "GET /auth/me + cookie"),
                (2, 3, "Consultar rol y estado vigentes"),
                (2, 1, "Usuario público; nunca tokens en JSON"),
            ],
        )
    )
    result.append(
        sequence(
            4,
            "Secuencia: catálogo, biblioteca y reseñas",
            ["Lector", "Frontend", "API", "SQL", "Mongo"],
            [
                (0, 1, "Buscar o filtrar catálogo"),
                (1, 2, "GET /contents o /contents/search"),
                (2, 4, "Consulta / aggregate paginado"),
                (2, 1, "data + meta"),
                (1, 2, "Guardar contenido o enviar reseña"),
                (2, 3, "Validar identidad y estado"),
                (2, 4, "Validar contenido y escribir actividad"),
                (2, 1, "Resultado e invalidación de caché"),
            ],
        )
    )
    result.append(
        sequence(
            5,
            "Secuencia: lectura autenticada y progreso",
            ["Lector", "Visor React", "API", "SQL", "Atlas/GridFS"],
            [
                (0, 1, "Abrir Leer ahora"),
                (1, 2, "GET archivo con cookies"),
                (2, 3, "Verificar socio activo"),
                (2, 4, "Abrir stream binario"),
                (2, 1, "PDF/EPUB transmitido por API"),
                (0, 1, "Cambiar página"),
                (1, 2, "PUT /users/me/progress/{id}"),
                (2, 4, "Upsert reading_progress"),
                (2, 1, "Progreso guardado"),
            ],
        )
    )
    result.append(
        sequence(
            6,
            "Secuencia: préstamo transaccional y stock",
            ["Lector", "Frontend", "API", "Mongo", "PostgreSQL"],
            [
                (1, 2, "Consultar disponibilidad"),
                (2, 3, "Validar contenido"),
                (2, 4, "Contar copias disponibles"),
                (1, 2, "POST /loans {content_id}"),
                (2, 4, "Bloquear socio; validar límite y duplicado"),
                (2, 4, "Seleccionar copia con FOR UPDATE"),
                (2, 4, "Préstamo + copia + notificación; COMMIT"),
                (2, 1, "201 o 409 si no hay disponibilidad"),
                (1, 0, "Actualizar stock, historial y campana"),
            ],
        )
    )
    result.append(
        sequence(
            7,
            "Secuencia: devolución y notificaciones",
            ["Usuario", "Frontend", "API", "PostgreSQL"],
            [
                (1, 2, "POST /loans/{id}/return"),
                (2, 3, "Bloquear préstamo y validar propietario"),
                (2, 3, "Devolver, liberar copia y notificar"),
                (2, 3, "COMMIT"),
                (2, 1, "Préstamo devuelto"),
                (1, 2, "GET /notifications/unread-count"),
                (2, 3, "COUNT por socio"),
                (2, 1, "Contador para campana"),
                (1, 2, "PATCH /notifications/{id}/read"),
                (2, 3, "Validar propietario y marcar leída"),
            ],
        )
    )
    result.append(relational())
    return result


def blocks(text):
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            kind, data = line[3:].strip(), []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                data.append(lines[i])
                i += 1
            yield ("diagram" if kind == "mermaid" else "code"), "\n".join(data)
        elif line.startswith("|"):
            data = []
            while i < len(lines) and lines[i].startswith("|"):
                row = [cell.strip() for cell in lines[i].strip("|").split("|")]
                if not all(re.fullmatch(r"[:\- ]+", cell) for cell in row):
                    data.append(row)
                i += 1
            yield "table", data
            continue
        elif line.startswith("#"):
            yield "heading", (len(line) - len(line.lstrip("#")), line.lstrip("# "))
        elif line.strip():
            data = [line]
            while (
                i + 1 < len(lines)
                and lines[i + 1].strip()
                and not lines[i + 1].startswith(("#", "|", "```"))
            ):
                i += 1
                data.append(lines[i])
            yield "text", " ".join(data)
        i += 1


def clean(text):
    return re.sub(r"\[([^]]+)\]\(([^)]+)\)", r"\1 (\2)", text).replace("**", "").replace("`", "")


def export_report(figures):
    source = list(blocks((ROOT / "INFORME_ENTREGA_3.md").read_text(encoding="utf8")))
    document = Document()
    document.core_properties.title = "Lector+ — Entrega 3"
    document.core_properties.author = "Grupo 17"
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="TableBodyE3", fontSize=8, leading=11, splitLongWords=True))
    styles.add(ParagraphStyle(name="CodeE3", fontName="Courier", fontSize=7, leading=9))
    styles.add(ParagraphStyle(name="CaptionE3", fontSize=9, leading=12, alignment=TA_CENTER))
    story, figure_index = [], 0
    for kind, data in source:
        if kind == "heading":
            level, title = data
            document.add_heading(clean(title), min(level - 1, 3))
            story += [
                Paragraph(
                    html.escape(clean(title)),
                    styles["Title" if level == 1 else f"Heading{min(level - 1, 3)}"],
                ),
                Spacer(1, 5),
            ]
        elif kind == "diagram":
            image = figures[figure_index]
            figure_index += 1
            document.add_picture(str(image), width=DocInches(6.1))
            width, height = Image.open(image).size
            w = 17 * cm
            h = w * height / width
            story += [
                PDFImage(str(image), width=w, height=h),
                Paragraph(
                    f"Figura {figure_index}: esquema de la implementación", styles["CaptionE3"]
                ),
                Spacer(1, 10),
            ]
        elif kind == "table":
            table = document.add_table(rows=0, cols=len(data[0]))
            table.style = "Table Grid"
            for row in data:
                cells = table.add_row().cells
                for j, cell in enumerate(row):
                    cells[j].text = clean(cell)
            rows = [
                [Paragraph(html.escape(clean(cell)), styles["TableBodyE3"]) for cell in row]
                for row in data
            ]
            t = LongTable(
                rows, colWidths=[17 * cm / len(data[0])] * len(data[0]), repeatRows=1, hAlign="LEFT"
            )
            t.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DFEEEE")),
                        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#BAC9CE")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
                    ]
                )
            )
            story += [t, Spacer(1, 10)]
        elif kind == "code":
            for line in data.splitlines():
                document.add_paragraph(line, style="No Spacing")
                for wrapped in textwrap.wrap(line, 105, replace_whitespace=False) or [" "]:
                    story.append(
                        Paragraph(html.escape(wrapped).replace(" ", "&#160;"), styles["CodeE3"])
                    )
            story.append(Spacer(1, 10))
        else:
            document.add_paragraph(clean(data))
            story += [Paragraph(html.escape(clean(data)), styles["BodyText"]), Spacer(1, 7)]
    document.save(ROOT / "Grupo17-Lector-Entrega3.docx")

    def footer(c, doc):
        c.setFont("Helvetica", 8)
        c.drawString(2 * cm, 1.2 * cm, "Lector+ | Grupo 17 | Entrega 3 — cierre técnico sin video")
        c.drawRightString(19 * cm, 1.2 * cm, str(doc.page))

    SimpleDocTemplate(
        str(ROOT / "Grupo17-Lector-Entrega3.pdf"),
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.8 * cm,
        title="Lector+ — Entrega 3",
        author="Grupo 17",
    ).build(story, onFirstPage=footer, onLaterPages=footer)


def export_slides(figures):
    deck = Presentation()
    deck.core_properties.title = "Lector+ — Entrega 3"
    deck.core_properties.author = "Grupo 17"
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    pdfmetrics.registerFont(TTFont("E3Arial", str(FONT)))
    pdf = Canvas(str(ROOT / "Grupo17-Lector-Entrega3-Presentacion.pdf"), pagesize=(960, 540))
    pdf.setTitle("Lector+ — Presentación Entrega 3")
    pdf.setAuthor("Grupo 17")

    def slide(title, body=None, picture=None):
        s = deck.slides.add_slide(deck.slide_layouts[6])
        pdf.setFillColor(colors.HexColor("#F4F7F8"))
        pdf.rect(0, 0, 960, 540, fill=1, stroke=0)
        pdf.setFillColor(colors.HexColor(NAVY))
        pdf.setFont("E3Arial", 26)
        pdf.drawString(36, 490, title)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = RGBColor.from_string("F4F7F8")
        title_box = s.shapes.add_textbox(Inches(0.5), Inches(0.25), Inches(12.3), Inches(0.8))
        p = title_box.text_frame.paragraphs[0]
        p.text = title
        p.font.size = Pt(28)
        p.font.bold = True
        p.font.color.rgb = RGBColor.from_string("172C38")
        if picture:
            w, h = Image.open(picture).size
            ratio = min(12.2 / w, 5.9 / h)
            width, height = w * ratio, h * ratio
            s.shapes.add_picture(
                str(picture),
                Inches((13.333 - width) / 2),
                Inches(1.1),
                width=Inches(width),
                height=Inches(height),
            )
            pdf.drawImage(
                str(picture),
                (960 - width * 72) / 2,
                (7.5 - 1.1 - height) * 72,
                width=width * 72,
                height=height * 72,
            )
        if body:
            tf = s.shapes.add_textbox(
                Inches(0.7), Inches(1.35), Inches(11.9), Inches(5.5)
            ).text_frame
            tf.word_wrap = True
            pdf.setFont("E3Arial", 21)
            ypos = 430
            for i, text in enumerate(body):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.text = text
                p.font.size = Pt(24)
                p.space_after = Pt(18)
                p.font.color.rgb = RGBColor.from_string("172C38")
                for line in textwrap.wrap(text, 82):
                    pdf.drawString(50, ypos, line)
                    ypos -= 29
                ypos -= 16
        p = s.shapes.add_textbox(
            Inches(0.6), Inches(7.1), Inches(12), Inches(0.25)
        ).text_frame.paragraphs[0]
        p.text = f"Grupo 17 · ICI-324 · Lector+     |     {len(deck.slides)}"
        p.font.size = Pt(10)
        pdf.setFont("E3Arial", 10)
        pdf.drawString(43, 18, p.text)
        pdf.showPage()

    slide(
        "Lector+ — Entrega 3",
        [
            "Continuidad de la plataforma: no es un proyecto nuevo.",
            "API REST con PostgreSQL/Neon y MongoDB Atlas.",
            "Frontend y backend desplegados; monitoreo operativo.",
            "Cierre técnico y documentación. El video se realizará por separado.",
        ],
    )
    slide(
        "Objetivo y continuidad",
        [
            "Descubrir, guardar, reseñar y leer contenidos digitales.",
            "Etapa 1: problema y modelo relacional. Entrega 2: API y lectura con MongoDB.",
            "Entrega 3: usuarios SQL, stock, préstamos y notificaciones.",
            "Mismos IDs históricos y aportes Git preservados.",
        ],
    )
    slide("Arquitectura y hosting", picture=figures[0])
    slide(
        "Requerimientos funcionales y no funcionales",
        [
            "RF01–RF05: búsqueda, biblioteca, cuentas, catálogo y autenticación.",
            "Ampliación: inventario, disponibilidad, préstamo, devolución y avisos internos.",
            "RNF: roles SQL, Argon2, cookies HttpOnly y parámetros SQL.",
            "Consistencia: transacciones y bloqueo de filas. Disponibilidad: /ready y UptimeRobot.",
        ],
    )
    slide("Casos de uso", picture=figures[1])
    for i, title in enumerate(
        [
            "Registro y autenticación",
            "Catálogo, biblioteca y reseñas",
            "Lectura y progreso",
            "Préstamos y disponibilidad",
            "Devolución y notificaciones",
        ],
        2,
    ):
        slide(title, picture=figures[i])
    slide("Modelo relacional real", picture=figures[7])
    slide(
        "Modelo documental y tipos JSON/BSON",
        [
            "contents: ObjectId, strings, tags[] acotado, enteros, promedio y BSON Date.",
            "collections, reviews y reading_progress: referencias a usuario/contenido.",
            "users es espejo; no autoriza sesiones. GridFS conserva PDF y EPUB.",
            "La API convierte ObjectId a id string y fechas a ISO 8601. No hay FK entre motores.",
        ],
    )
    slide(
        "API REST y consultas demostrables",
        [
            "57 operaciones / 45 rutas documentadas en Swagger y ReDoc.",
            "CRUD SQL: ejemplares; CRUD NoSQL: contenidos. Usuarios: alta, roles y baja lógica.",
            "10 consultas Mongo conservadas + 6 consultas SQL parametrizadas.",
            "401/403 autorización; 404 recursos; 409 duplicados/stock; 422 validación; 429 login.",
        ],
    )
    slide(
        "Seguridad, límites y correcciones",
        [
            "Login devuelve solo {user}; tokens en cookies HttpOnly, no localStorage.",
            "Rol y estado se consultan en SQL en cada petición autenticada.",
            "Proxy /api en Vercel evita depender de cookies de terceros.",
            "GET/HEAD en probes corrige el 405 inicial del monitoreo.",
            "Máximo 3 préstamos, plazo 14 días; PDF 15 MB y EPUB 30 MB por defecto.",
        ],
    )
    slide(
        "Pruebas y despliegue verificado",
        [
            "34 pruebas locales aprobadas; Ruff, ESLint y build TypeScript/Vite OK.",
            "Smoke real en Neon/Atlas: CRUD, sesión, préstamo, devolución y notificaciones.",
            "Concurrencia: dos solicitudes del mismo socio → 201 y 409; un préstamo.",
            "UI: ejemplar creado/editado, préstamo, devolución y baja final retired.",
            "UptimeRobot: UP cada 5 minutos, correo configurado. No se promete un SLA.",
        ],
    )
    slide(
        "Repositorios, aportes y límites",
        [
            "Frontend: https://github.com/Plataforma-Lector-Api/Frontend",
            "Backend: https://github.com/Plataforma-Lector-Api/Backend",
            "Commits reales y PR por rama; autores e historial conservados.",
            "Fuera de alcance: reservas, sanciones, avisos programados y R2 activo.",
            "Video pendiente, por acuerdo: no se presenta como entregado.",
        ],
    )
    slide(
        "Sistema disponible y cierre",
        [
            "Frontend: https://frontend-nine-nu-92.vercel.app",
            "API / Swagger: https://lector-api-k2ak.onrender.com/docs",
            "Readiness: https://lector-api-k2ak.onrender.com/ready",
            "PDF, DOCX, PPTX y fuentes reproducibles en docs/entrega-3.",
            "Continuar con el video en una etapa separada.",
        ],
    )
    deck.save(ROOT / "Grupo17-Lector-Entrega3.pptx")
    pdf.save()


if __name__ == "__main__":
    images = diagrams()
    export_report(images)
    export_slides(images)
    artifacts = sorted(ROOT.glob("Grupo17-Lector-Entrega3*"))
    checksums = [
        f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}" for p in artifacts if p.is_file()
    ]
    (ROOT / "SHA256SUMS.txt").write_text("\n".join(checksums) + "\n", encoding="utf8")
    print("Generados PDF, DOCX, PPTX y ocho diagramas en", ROOT)
