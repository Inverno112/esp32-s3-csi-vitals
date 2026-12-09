#!/usr/bin/env python3
"""Genera docs/poster/poster_csi_esp32.pdf (A0 vertical, 84,1 × 118,9 cm).

Uso (desde la raíz del repositorio):
    pip install reportlab matplotlib numpy scipy pillow
    python docs/poster/figuras_poster.py      # figuras y métricas (simulación)
    python docs/poster/generar_poster.py

Tipografía según la guía del curso: título 80 pt, subtítulos 44 pt,
cuerpo 26 pt y nada por debajo de 22 pt. Edita DATOS para cambiar la portada.
"""
import hashlib
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image as PILImage
from reportlab.graphics import renderPDF
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Paragraph

DATOS = {
    "titulo": "Detección de presencia, movimiento y<br/>signos vitales con Wi-Fi CSI",
    "autor": "Adrian Alberto Diosa Benavides",
    "asignatura": "Teoría de la información y las comunicaciones",
    "profesor": "Oswaldo Rojas Camacho",
    "programa": "Ingeniería de Sistemas y Computación",
    "universidad": "Universidad Nacional de Colombia",
    "fecha": "Diciembre de 2026",
    "contacto": "github.com/Inverno112",
    "repo": "https://github.com/Inverno112/esp32-s3-csi-vitals",
}

AQUI = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(AQUI, "_fig")
SALIDA = os.path.join(AQUI, "poster_csi_esp32.pdf")
MET = json.load(open(os.path.join(FIG, "metricas.json")))

W, H = 84.1 * cm, 118.9 * cm
MX = 72                       # margen lateral
GAP = 64                      # separación entre columnas
LW = 880                      # columna izquierda
RX = MX + LW + GAP
RW = W - MX - RX              # columna derecha (resultados)

NAVY = HexColor("#13233a")
GOLD = HexColor("#c8902e")
INK = HexColor("#1f2a37")
GRAY = HexColor("#5c6773")
SOFT = HexColor("#f1f3f6")
LINE = HexColor("#d5dae1")
PALE = HexColor("#b9c4d2")

TTF = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
for nombre, archivo in (("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"),
                        ("DV-I", "DejaVuSans-Oblique.ttf"),
                        ("DV-BI", "DejaVuSans-BoldOblique.ttf")):
    pdfmetrics.registerFont(TTFont(nombre, os.path.join(TTF, archivo)))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I",
                              boldItalic="DV-BI")

CUERPO = 26
PEQ = 22


def dec(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")


# ------------------------------------------------------------------ utilidades
def texto(c, txt, x, y_top, w, size=CUERPO, color=INK, font="DV", leading=None,
          align=TA_LEFT):
    st = ParagraphStyle("s", fontName=font, fontSize=size, textColor=color,
                        leading=leading or size * 1.32, alignment=align)
    p = Paragraph(txt, st)
    _, h = p.wrap(w, H)
    p.drawOn(c, x, y_top - h)
    return h


def tarjeta(c, x, y, w, h, fill=SOFT, r=18):
    c.setFillColor(fill)
    c.roundRect(x, y, w, h, r, stroke=0, fill=1)


def flecha_v(c, x, y1, y2, color=GOLD, ancho=4):
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(ancho)
    c.line(x, y1, x, y2 + 12)
    p = c.beginPath()
    p.moveTo(x, y2)
    p.lineTo(x - 11, y2 + 16)
    p.lineTo(x + 11, y2 + 16)
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def ecuacion(c, latex, x, y_top, size=34, color="#13233a", center_w=None):
    h = hashlib.md5(f"{latex}{size}{color}".encode()).hexdigest()[:10]
    ruta = os.path.join(FIG, f"eq_{h}.png")
    if not os.path.exists(ruta):
        fig = plt.figure(figsize=(0.01, 0.01))
        fig.text(0, 0, f"${latex}$", fontsize=size, color=color)
        fig.savefig(ruta, dpi=300, bbox_inches="tight", pad_inches=0.02,
                    transparent=True)
        plt.close(fig)
    with PILImage.open(ruta) as im:
        pw, ph = im.size
    w, hh = pw * 72 / 300, ph * 72 / 300
    if center_w is not None:
        x += (center_w - w) / 2
    c.drawImage(ruta, x, y_top - hh, w, hh, mask="auto")
    return w, hh


def figura(c, nombre, x, y_top, w):
    ruta = os.path.join(FIG, nombre)
    with PILImage.open(ruta) as im:
        pw, ph = im.size
    h = w * ph / pw
    c.drawImage(ruta, x, y_top - h, w, h)
    return h


def seccion(c, num, titulo, x, y, w):
    c.setFillColor(GOLD)
    c.circle(x + 30, y - 28, 30, stroke=0, fill=1)
    c.setFillColor(white)
    c.setFont("DV-B", 32)
    c.drawCentredString(x + 30, y - 39, str(num))
    c.setFillColor(NAVY)
    c.setFont("DV-B", 44)
    c.drawString(x + 80, y - 44, titulo)
    c.setStrokeColor(LINE)
    c.setLineWidth(2)
    c.line(x, y - 78, x + w, y - 78)
    return y - 98


def vinyetas(c, items, x, y, w, size=CUERPO, color=INK, gap=16, marca=GOLD):
    for t in items:
        c.setFillColor(marca)
        c.rect(x, y - size * 0.82, 12, 12, stroke=0, fill=1)
        y -= texto(c, t, x + 32, y, w - 32, size, color) + gap
    return y


# ------------------------------------------------------------------ póster
c = rl_canvas.Canvas(SALIDA, pagesize=(W, H))
c.setTitle("Póster: detección de presencia y signos vitales con Wi-Fi CSI")
c.setAuthor(DATOS["autor"])

# ---- encabezado
HH = 500
c.setFillColor(NAVY)
c.rect(0, H - HH, W, HH, stroke=0, fill=1)
c.setFillColor(GOLD)
c.rect(0, H - HH, W, 10, stroke=0, fill=1)
ls = 340
c.setFillColor(white)
c.circle(MX + ls / 2, H - HH / 2, ls / 2 + 8, stroke=0, fill=1)
c.drawImage(os.path.join(AQUI, "logo_unal.png"), MX, H - HH / 2 - ls / 2, ls, ls,
            mask="auto")
tx = MX + ls + 70
tw = W - MX - tx
y = H - 66
y -= texto(c, DATOS["titulo"], tx, y, tw, 80, white, "DV-B", leading=94) + 26
y -= texto(c, DATOS["autor"], tx, y, tw, 38, GOLD, "DV-B") + 12
y -= texto(c, f"{DATOS['asignatura']}  ·  Docente: {DATOS['profesor']}", tx, y, tw,
           28, PALE) + 6
texto(c, f"{DATOS['programa']}  ·  {DATOS['universidad']}  ·  {DATOS['fecha']}",
      tx, y, tw, 28, PALE)

TOP = H - HH - 70

# ================================================================ columna izquierda
x, w = MX, LW
y = seccion(c, 1, "Introducción y problema", x, TOP, w)
y = vinyetas(c, (
    "Una persona que respira o se mueve cambia los caminos por los que viaja la "
    "señal Wi-Fi.",
    "El receptor mide ese cambio en la <b>CSI</b> (estado del canal) de cada "
    "subportadora OFDM.",
    "<b>Reto:</b> lograrlo con dos ESP32-S3 de una antena, CSI de 8 bits y relojes "
    "sin sincronizar."), x, y, w)
hb = 168
tarjeta(c, x, y - hb - 6, w, hb, NAVY)
c.setFillColor(GOLD)
c.rect(x, y - hb - 6, 10, hb, stroke=0, fill=1)
texto(c, "OBJETIVO", x + 40, y - 30, w, PEQ, GOLD, "DV-B")
texto(c, "Detectar en tiempo real presencia y movimiento, y estimar respiración y "
         "pulso, usando solo la amplitud de la CSI.", x + 40, y - 60, w - 70, 27,
      white, leading=36)
y -= hb + 40

y = seccion(c, 2, "Modelo del sistema", x, y, w)
bloques = (("FUENTE", "ESP32-S3 transmisor", "trama con símbolos conocidos X<sub>k</sub>,"
            " 100 por segundo", NAVY),
           ("MODULACIÓN", "OFDM 802.11n, MCS0", "64 subportadoras (52 útiles), "
            "Δf = 312,5 kHz", NAVY),
           ("CANAL", "Multitrayecto + persona", "paredes, muebles y el tórax que "
            "se mueve", GOLD),
           ("RECEPTOR", "ESP32-S3 receptor", "estima la CSI de cada subportadora",
            NAVY),
           ("DESTINO", "PC con Python", "estado, respiraciones y latidos por minuto",
            SOFT))
lab_w, bh, ag = 210, 90, 30
bx, bw = x + lab_w, w - lab_w
for i, (rol, t, d, fill) in enumerate(bloques):
    by = y - bh
    tarjeta(c, bx, by, bw, bh, fill)
    claro = fill == SOFT
    c.setFillColor(GOLD if not claro else NAVY)
    c.setFont("DV-B", PEQ)
    c.drawRightString(bx - 24, by + bh / 2 - 8, rol)
    texto(c, t, bx + 30, by + bh - 12, bw - 50, 28,
          NAVY if claro else white, "DV-B")
    texto(c, d, bx + 30, by + bh - 50, bw - 50, PEQ,
          GRAY if claro else (NAVY if fill == GOLD else PALE))
    y = by
    if i < len(bloques) - 1:
        flecha_v(c, bx + bw / 2, y - 4, y - ag + 4)
        y -= ag
y -= 28

ecs = ((r"Y_k = H_k\,X_k + N_k\quad\Rightarrow\quad \hat{H}_k = Y_k\,/\,X_k",
        "El receptor conoce X<sub>k</sub> y despeja el canal. Se usa solo la "
        "amplitud, porque la fase llega corrompida."),
       (r"A_k(t) \approx |H_{s,k}| + |a_d|\cos\!\left(\theta_{k} + "
        r"\dfrac{4\pi\,x(t)}{\lambda}\right)",
        "Parte fija + eco del tórax, que «gira» cuando el pecho se desplaza x(t). "
        "λ = 12,2 cm (canal 11)."),
       (r"\beta = \dfrac{4\pi D}{\lambda}",
        "Respiración (D ≈ 5 mm): β = 0,52 rad. Latido (0,2 mm): β = 0,021 rad. "
        "<b>El latido llega ≈ 24 veces más débil.</b>"))
for i, (eq, d) in enumerate(ecs, 1):
    _, he = ecuacion(c, eq, x, y - 24, 34, center_w=w)
    hd = Paragraph(d, ParagraphStyle("m", fontName="DV", fontSize=PEQ + 1,
                                     leading=31)).wrap(w - 60, H)[1]
    ht = he + hd + 56
    tarjeta(c, x, y - ht, w, ht)
    ecuacion(c, eq, x, y - 24, 34, center_w=w)
    c.setFillColor(GOLD)
    c.setFont("DV-B", PEQ)
    c.drawString(x + 22, y - 40, f"({i})")
    texto(c, d, x + 30, y - he - 38, w - 60, PEQ + 1, GRAY, leading=31)
    y -= ht + 16
y -= 22

y = seccion(c, 3, "Metodología", x, y, w)
y -= texto(c, "<b>Herramientas:</b> ESP-IDF (C) en VS Code · Python 3 con NumPy, SciPy, "
              "Matplotlib y pySerial · Git y GitHub.", x, y, w) + 24
filas = (("Canal", "11 (2462 MHz), 20 MHz"),
         ("Modulación", "HT20 MCS0: BPSK + OFDM"),
         ("Tramas", "ESP-NOW, 100 por segundo"),
         ("CSI", "L-LTF, 52 subportadoras k = ±1…±26"),
         ("Ventanas", "1 s (movimiento) · 30 s (vitales)"),
         ("Distancia TX–RX", "1 a 3 m, persona en medio"))
rh = 46
for i, (k, v) in enumerate(filas):
    if i % 2 == 0:
        tarjeta(c, x, y - rh + 6, w, rh, SOFT, 8)
    c.setFillColor(NAVY)
    c.setFont("DV-B", 24)
    c.drawString(x + 20, y - 30, k)
    c.setFillColor(INK)
    c.setFont("DV", 24)
    c.drawString(x + 300, y - 30, v)
    y -= rh
y -= 20
for rot, pasos, eq in (("RÁPIDO · cada 0,1 s", "paso alto 2 Hz → índice M → z → estado",
                        r"z = \dfrac{M-\mu_0}{\sigma_0}"),
                       ("LENTO · cada 1 s", "paso banda → PCA → FFT → pico × 60.<br/>Pulso: se suprime la respiración",
                        r"f^{*} = \arg\max_f\,|\mathrm{FFT}\{y\}|^2")):
    hc = 126
    tarjeta(c, x, y - hc, w, hc, SOFT)
    c.setFillColor(GOLD)
    c.rect(x, y - hc, 10, hc, stroke=0, fill=1)
    texto(c, rot, x + 34, y - 22, 400, PEQ, GOLD, "DV-B")
    texto(c, pasos, x + 34, y - 60, 470, PEQ + 1, INK, leading=31)
    _, he = ecuacion(c, eq, x + 520, y - hc / 2 + 34, 30, center_w=w - 540)
    y -= hc + 14
IZQ_FIN = y

# ================================================================ columna derecha
x, w = RX, RW
y = seccion(c, 4, "Resultados y análisis", x, TOP, w)
L = MET["linea"]
y -= figura(c, "linea_tiempo.png", x, y, w) + 8
y -= texto(c, "Figura 1. 80 s simulados con el modelo de señal y procesados con el "
              "código del visor: sala vacía, persona quieta desde 30 s, movimiento de "
              "0,6 s en 45 s y de 7 s entre 60 y 67 s.", x, y, w, PEQ, GRAY) + 22
y -= figura(c, "espectros.png", x, y, w) + 8
y -= texto(c, "Figura 2. Espectro (FFT con ventana de Hann) de 30 s de señal: el pico "
              "más alto da el ritmo. La respiración deja picos en 2×, 3×, 4×… su ritmo; "
              "para medir el pulso se suprimen (paso banda 0,8–2 Hz y borrado de "
              "±0,06 Hz en cada múltiplo, zonas grises).", x, y, w, PEQ, GRAY) + 24

M_ = MET["mc"]
tw_ = 800
filas = (("Respiración: error medio", f"{dec(M_['resp_err_medio'], 2)} rpm "
          f"(máx. {dec(M_['resp_err_max'], 2)})"),
         ("Pulso dentro de ±3 lpm", f"{M_['pulso_ok3']:.0f} %"),
         ("· lejos de un eco", f"{M_['pulso_ok3_lejos']:.0f} %"),
         ("· cerca de un eco", f"{M_['pulso_ok3_cerca']:.0f} %"),
         ("Movimiento de 0,6 s", "detectado"),
         ("Presencia tras empezar a respirar",
          f"{dec(L['quieta'][0][0] - 30)} s"),
         )
y0 = y
texto(c, f"Monte Carlo: {M_['n']} casos (12–20 rpm, 60–96 lpm)",
      x, y, tw_, PEQ + 1, NAVY, "DV-B")
y -= 44
rh = 46
for i, (k, v) in enumerate(filas):
    if i % 2 == 0:
        tarjeta(c, x, y - rh + 6, tw_, rh, SOFT, 8)
    c.setFillColor(INK)
    c.setFont("DV", 24)
    c.drawString(x + 20, y - 30, k)
    c.setFillColor(NAVY)
    c.setFont("DV-B", 24)
    c.drawRightString(x + tw_ - 20, y - 30, v)
    y -= rh
ax_ = x + tw_ + 44
aw = W - MX - ax_
ANAL = ("Decide cada 0,1 s, sin depender de la pantalla.",
        "El pulso solo falla cerca de un eco de la respiración.",
        "Placas reales: presencia y movimiento detectados.")
st_ = ParagraphStyle("a", fontName="DV", fontSize=PEQ + 1, leading=(PEQ + 1) * 1.32)
need = 66 + sum(Paragraph(t, st_).wrap(aw - 82, H)[1] + 14 for t in ANAL) + 10
yb_ = min(y, y0 - need)
tarjeta(c, ax_, yb_, aw, y0 - yb_, NAVY)
texto(c, "ANÁLISIS", ax_ + 30, y0 - 26, aw, PEQ, GOLD, "DV-B")
vinyetas(c, ANAL, ax_ + 30, y0 - 66, aw - 50, PEQ + 1, white, gap=14)
y = yb_ - 22

# subportadoras: qué aporta cada zona (captura real)
SUB = json.load(open(os.path.join(AQUI, "..", "figuras", "subportadoras.json")))
hs_ = 172
tarjeta(c, x, y - hs_, w, hs_, SOFT)
c.setFillColor(GOLD)
c.rect(x, y - hs_, 10, hs_, stroke=0, fill=1)
texto(c, "SUBPORTADORAS (captura real)", x + 34, y - 20, w, PEQ, GOLD, "DV-B")
texto(c, f"Movimiento: promedio de las 52 por igual. Respiración y pulso: la PCA pesa más "
         f"las que más varían. Las exteriores (|k| = 14…26) respondieron "
         f"×{dec(SUB['resp_ext'])} a la respiración y ×{dec(SUB['mov_ext'])} al movimiento; "
         f"las centrales (|k| ≤ 9), ×{dec(SUB['resp_cen'])} y ×{dec(SUB['mov_cen'])}.",
      x + 34, y - 54, w - 60, PEQ + 1, INK, leading=31)
y -= hs_ + 34

y = seccion(c, 5, "Conclusiones", x, y, w)
y = vinyetas(c, (
    "Dos ESP32-S3 de una antena bastan para detectar presencia y movimiento en tiempo "
    "real con la amplitud de la CSI.",
    "Comparar con la sala vacía (z robusto) separa los tres estados con un solo número.",
    f"En simulación la respiración se estima con error menor de "
    f"{dec(M_['resp_err_max'] + 0.005, 1)} rpm y el pulso acierta el "
    f"{M_['pulso_ok3']:.0f} % de las veces.",
    "El pulso es experimental: su señal es ≈ 24 veces menor y falta validarlo con una "
    "persona real y un pulsioxímetro."), x, y, w, gap=12)
y -= 16

y = seccion(c, 6, "Referencias y contacto", x, y, w)
qs = 230
rw_ = w - qs - 50
yr = y
for r in (
    "[1] Espressif Systems, «Wi-Fi Channel State Information», <i>ESP-IDF Programming "
    "Guide</i>. [En línea]. Disponible: docs.espressif.com/projects/esp-idf",
    "[2] J. Liu, Y. Wang, Y. Chen, J. Yang, X. Chen y J. Cheng, «Tracking vital signs "
    "during sleep leveraging off-the-shelf WiFi», en <i>Proc. ACM MobiHoc</i>, 2015.",
    "[3] D. Halperin, W. Hu, A. Sheth y D. Wetherall, «Tool release: gathering 802.11n "
    "traces with channel state information», <i>ACM SIGCOMM Comput. Commun. Rev.</i>, "
    "vol. 41, n.º 1, 2011."):
    yr -= texto(c, r, x, yr, rw_, PEQ, INK, leading=29) + 12
qr = QrCodeWidget(DATOS["repo"])
qr.barFillColor = NAVY
b = qr.getBounds()
d = Drawing(qs, qs, transform=[qs / (b[2] - b[0]), 0, 0, qs / (b[3] - b[1]), 0, 0])
d.add(qr)
qx = x + w - qs
renderPDF.draw(d, c, qx, y - qs)
texto(c, "Código e informe", qx, y - qs - 8, qs, PEQ, NAVY, "DV-B", align=TA_CENTER)
DER_FIN = min(yr, y - qs - 40)

# ---- pie
c.setFillColor(NAVY)
c.rect(0, 0, W, 70, stroke=0, fill=1)
c.setFillColor(PALE)
c.setFont("DV", PEQ)
c.drawString(MX, 25, f"{DATOS['autor']}  ·  {DATOS['contacto']}")
c.drawRightString(W - MX, 25, DATOS["repo"].replace("https://", ""))
c.save()
print("PDF:", SALIDA)
print(f"espacio libre al final: izquierda {IZQ_FIN - 70:.0f} pt, "
      f"derecha {DER_FIN - 70:.0f} pt")
