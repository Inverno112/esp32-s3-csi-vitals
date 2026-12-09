#!/usr/bin/env python3
"""Genera docs/presentacion/presentacion_csi_esp32.pdf (diapositivas 16:9).

Uso (desde la raíz del repositorio):
    pip install reportlab matplotlib numpy scipy
    python docs/figuras/generar_figuras.py
    python docs/presentacion/generar_presentacion.py
"""
import hashlib
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Paragraph

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
FIG = os.path.join(RAIZ, "docs", "figuras")
EQ_DIR = os.path.join(AQUI, "_ec")
SALIDA = os.path.join(AQUI, "presentacion_csi_esp32.pdf")
os.makedirs(EQ_DIR, exist_ok=True)

# Métricas compartidas con el informe y el póster
import json  # noqa: E402
MC = json.load(open(os.path.join(RAIZ, "docs", "poster", "_fig", "metricas.json")))["mc"]
SUB = json.load(open(os.path.join(FIG, "subportadoras.json")))

DATOS = {
    "autor": "Adrian Alberto Diosa Benavides",
    "asignatura": "Teoría de la información y las comunicaciones",
    "profesor": "Oswaldo Rojas Camacho",
    "institucion": "Universidad Nacional de Colombia",
    "fecha": "Diciembre de 2026",
    "contacto": "github.com/Inverno112",
    "repo": "github.com/Inverno112/esp32-s3-csi-vitals",
}

# ------------------------------------------------------------------ estilo
W, H = 960, 540
M = 64                      # margen lateral
NAVY = HexColor("#13233a")
NAVY2 = HexColor("#1c3250")
GOLD = HexColor("#d4a24c")
INK = HexColor("#1f2a37")
GRAY = HexColor("#6b7683")
SOFT = HexColor("#f3f5f8")
LINE = HexColor("#dde2e8")
GREEN = HexColor("#2e7d5b")
AMBER = HexColor("#d9822b")
RED = HexColor("#c0463a")
STONE = HexColor("#8a949f")

TTF = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
for nombre, archivo in (("DV", "DejaVuSans.ttf"), ("DV-B", "DejaVuSans-Bold.ttf"),
                        ("DV-I", "DejaVuSans-Oblique.ttf"),
                        ("DV-BI", "DejaVuSans-BoldOblique.ttf"),
                        ("DVM", "DejaVuSansMono.ttf")):
    pdfmetrics.registerFont(TTFont(nombre, os.path.join(TTF, archivo)))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I",
                              boldItalic="DV-BI")


def estilo(size=16, color=INK, font="DV", leading=None, align=TA_LEFT):
    return ParagraphStyle("s", fontName=font, fontSize=size, textColor=color,
                          leading=leading or size * 1.35, alignment=align)


def texto(c, txt, x, y_top, w, size=16, color=INK, font="DV", leading=None,
          align=TA_LEFT):
    """Dibuja un párrafo con su borde superior en y_top. Devuelve la altura."""
    p = Paragraph(txt, estilo(size, color, font, leading, align))
    _, h = p.wrap(w, H)
    p.drawOn(c, x, y_top - h)
    return h


def ecuacion(c, latex, x, y_top, size=20, color="#13233a", center_w=None):
    """Renderiza LaTeX (mathtext) como imagen. Devuelve (ancho, alto)."""
    h = hashlib.md5(f"{latex}{size}{color}".encode()).hexdigest()[:10]
    ruta = os.path.join(EQ_DIR, f"{h}.png")
    if not os.path.exists(ruta):
        fig = plt.figure(figsize=(0.01, 0.01))
        fig.text(0, 0, f"${latex}$", fontsize=size, color=color)
        fig.savefig(ruta, dpi=300, bbox_inches="tight", pad_inches=0.02,
                    transparent=True)
        plt.close(fig)
    from PIL import Image as PILImage
    with PILImage.open(ruta) as im:
        pw, ph = im.size
    w, hh = pw * 72 / 300, ph * 72 / 300
    if center_w is not None:
        x = x + (center_w - w) / 2
    c.drawImage(ruta, x, y_top - hh, w, hh, mask="auto")
    return w, hh


def imagen(c, ruta, x, y, w_max, h_max):
    from PIL import Image as PILImage
    with PILImage.open(ruta) as im:
        pw, ph = im.size
    k = min(w_max / pw, h_max / ph)
    w, h = pw * k, ph * k
    c.drawImage(ruta, x + (w_max - w) / 2, y + (h_max - h) / 2, w, h)
    return w, h


def tarjeta(c, x, y, w, h, fill=SOFT, stroke=None, r=10):
    c.setFillColor(fill)
    if stroke is not None:
        c.setStrokeColor(stroke)
        c.setLineWidth(1)
    c.roundRect(x, y, w, h, r, stroke=1 if stroke is not None else 0, fill=1)


def flecha(c, x1, y1, x2, y2, color=GRAY, ancho=1.6):
    import math
    c.setStrokeColor(color)
    c.setFillColor(color)
    c.setLineWidth(ancho)
    c.line(x1, y1, x2, y2)
    a = math.atan2(y2 - y1, x2 - x1)
    s = 7
    p = c.beginPath()
    p.moveTo(x2, y2)
    p.lineTo(x2 - s * math.cos(a - 0.4), y2 - s * math.sin(a - 0.4))
    p.lineTo(x2 - s * math.cos(a + 0.4), y2 - s * math.sin(a + 0.4))
    p.close()
    c.drawPath(p, stroke=0, fill=1)


def vinyeta(c, txt, x, y_top, w, size=17, color=INK, gap=10):
    c.setFillColor(GOLD)
    c.rect(x, y_top - size * 0.78, 6, 6, stroke=0, fill=1)
    h = texto(c, txt, x + 20, y_top, w - 20, size, color)
    return h + gap


def ondas(c, cx, cy, radios, color, ancho=1.2, ini=-40, ext=80):
    c.setStrokeColor(color)
    c.setLineWidth(ancho)
    for r in radios:
        c.arc(cx - r, cy - r, cx + r, cy + r, ini, ext)


# ------------------------------------------------------------------ marco
DIAPOS = []


def diapo(f):
    DIAPOS.append(f)
    return f


def marco(c, n, total, seccion, titulo):
    c.setFillColor(white)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    c.setFillColor(NAVY)
    c.rect(0, H - 6, W, 6, stroke=0, fill=1)
    c.setFont("DV-B", 10)
    c.setFillColor(GOLD)
    c.drawString(M, H - 46, seccion.upper())
    texto(c, titulo, M, H - 54, W - 2 * M, 28, NAVY, "DV-B")
    c.setStrokeColor(GOLD)
    c.setLineWidth(2)
    c.line(M, H - 100, M + 56, H - 100)
    c.setStrokeColor(LINE)
    c.setLineWidth(0.8)
    c.line(M, 34, W - M, 34)
    c.setFont("DV", 9)
    c.setFillColor(GRAY)
    c.drawString(M, 20, "Wi-Fi CSI con ESP32-S3  ·  " + DATOS["autor"])
    c.drawRightString(W - M, 20, f"{n} / {total}")


def fondo_oscuro(c):
    c.setFillColor(NAVY)
    c.rect(0, 0, W, H, stroke=0, fill=1)
    ondas(c, W - 40, 230, range(60, 420, 32), NAVY2, 1.4, 110, 140)


# ================================================================== diapositivas
@diapo
def portada(c, n, total):
    fondo_oscuro(c)
    c.setFont("DV-B", 11)
    c.setFillColor(GOLD)
    c.drawString(M, H - 80, "PROYECTO FINAL  ·  " + DATOS["asignatura"].upper())
    ht = texto(c, "Detección de presencia, movimiento<br/>y signos vitales con Wi-Fi CSI",
               M, H - 116, 800, 36, white, "DV-B", leading=46)
    y = H - 116 - ht - 22
    texto(c, "Dos ESP32-S3  ·  ESP-IDF  ·  Procesado en tiempo real con Python",
          M, y, 700, 17, HexColor("#b9c4d2"))
    c.setStrokeColor(GOLD)
    c.setLineWidth(2)
    c.line(M, y - 40, M + 70, y - 40)
    texto(c, DATOS["autor"], M, 176, 600, 18, white, "DV-B")
    texto(c, f"Docente: {DATOS['profesor']}", M, 146, 600, 14, HexColor("#b9c4d2"))
    texto(c, DATOS["institucion"], M, 122, 600, 14, HexColor("#b9c4d2"))
    texto(c, DATOS["fecha"], M, 98, 600, 14, HexColor("#b9c4d2"))


@diapo
def idea(c, n, total):
    marco(c, n, total, "Introducción y contexto", "Sensar personas con la señal Wi-Fi")
    texto(c, "Una placa emite señal Wi-Fi y otra la recibe. Cuando una persona se "
             "mueve o respira entre ellas, <b>la señal cambia</b>, y un programa "
             "detecta esos cambios.", M, H - 135, W - 2 * M, 22, INK, leading=31)
    texto(c, "POR QUÉ ES RELEVANTE HOY", M, 292, 400, 10.5, GOLD, "DV-B")
    items = (("Infraestructura existente", "El Wi-Fi ya está en casi todos los "
              "edificios: se reutiliza la señal."),
             ("Ya es estándar", "IEEE 802.11bf (2025) define el sensado dentro de "
              "Wi-Fi."),
             ("Privacidad", "Sin cámaras ni sensores en el cuerpo: domótica, sueño, "
              "personas mayores."))
    cw, gap = (W - 2 * M - 2 * 24) / 3, 24
    for i, (t, d) in enumerate(items):
        x = M + i * (cw + gap)
        tarjeta(c, x, 74, cw, 196)
        c.setFillColor(GOLD)
        c.rect(x, 74 + 196 - 4, cw, 4, stroke=0, fill=1)
        texto(c, t, x + 22, 74 + 196 - 28, cw - 44, 18, NAVY, "DV-B")
        texto(c, d, x + 22, 74 + 196 - 92, cw - 44, 14.5, GRAY)


@diapo
def problema(c, n, total):
    marco(c, n, total, "Planteamiento del problema", "El reto")
    y = H - 132
    for b in ("La investigación en CSI usa <b>tarjetas de red de PC</b> con varias "
              "antenas: más caras y menos accesibles.",
              "El ESP32-S3 es barato y entrega CSI, pero con <b>una sola antena</b>, "
              "valores de <b>8 bits</b> y relojes TX/RX <b>sin sincronizar</b>.",
              "Por defecto ESP-NOW transmite en <b>802.11b</b> (1 Mbps), que no es OFDM "
              "y no da CSI útil.",
              "La señal del latido es <b>≈ 24 veces menor</b> que la de la "
              "respiración."):
        y -= vinyeta(c, b, M, y, W - 2 * M, 16.5, gap=14)
    tarjeta(c, M, 62, W - 2 * M, 112, NAVY)
    c.setFillColor(GOLD)
    c.rect(M, 62, 6, 112, stroke=0, fill=1)
    texto(c, "PREGUNTA DEL PROYECTO", M + 30, 158, 400, 10.5, GOLD, "DV-B")
    texto(c, "¿Se puede, con dos ESP32-S3 de una antena, detectar en tiempo real la "
             "presencia y el movimiento de una persona y estimar su respiración y su "
             "pulso a partir de la amplitud de la CSI?", M + 30, 136, W - 2 * M - 60,
          17, white, "DV-B", leading=24)


@diapo
def objetivos(c, n, total):
    marco(c, n, total, "Objetivos", "Objetivo general y específicos")
    tarjeta(c, M, 340, W - 2 * M, 76, NAVY)
    texto(c, "GENERAL", M + 24, 404, 200, 10.5, GOLD, "DV-B")
    texto(c, "Detectar en tiempo real presencia y movimiento, y estimar respiración y "
             "pulso, con dos ESP32-S3 y la amplitud de la CSI.", M + 24, 384,
          W - 2 * M - 48, 16, white, leading=21)
    items = (("OE1", "TX y RX de CSI", "100 tramas/s, 52 subportadoras por trama"),
             ("OE2", "Textura 2D", "52 subportadoras × 15 s, refresco de 2 Hz"),
             ("OE3", "Estados automáticos", "Decisión cada 0,1 s; detectar "
              "movimientos de 0,6 s"),
             ("OE4", "Respiración y pulso", "Error menor que la resolución "
              "(≈ 2 rpm) con señal conocida"))
    cw, gap = (W - 2 * M - 3 * 18) / 4, 18
    for i, (k, t, d) in enumerate(items):
        x = M + i * (cw + gap)
        tarjeta(c, x, 70, cw, 250)
        c.setFillColor(GOLD)
        c.rect(x, 70 + 250 - 4, cw, 4, stroke=0, fill=1)
        texto(c, k, x + 20, 296, cw - 40, 26, GOLD, "DV-B")
        texto(c, t, x + 20, 252, cw - 40, 16.5, NAVY, "DV-B")
        texto(c, "INDICADOR", x + 20, 186, cw - 40, 9.5, GRAY, "DV-B")
        texto(c, d, x + 20, 168, cw - 40, 13.5, INK)


@diapo
def csi(c, n, total):
    marco(c, n, total, "Marco teórico", "Qué mide el receptor: la CSI")
    y = H - 135
    for b in ("Wi-Fi 802.11n a 20 MHz divide el canal en <b>64 subportadoras</b> "
              "(OFDM), separadas 312,5 kHz.",
              "Cada trama empieza con una secuencia <b>conocida</b> (L-LTF).",
              "El chip compara lo que llegó con lo esperado: eso es la <b>CSI</b>, "
              "un número complejo por subportadora.",
              "Se usan las <b>52</b> con señal, k = −26…−1 y +1…+26 (se descartan "
              "la central y las de guarda), y solo su <b>amplitud</b>."):
        y -= vinyeta(c, b, M, y, 460, 16.5)
    x0, w0 = 560, W - M - 560
    tarjeta(c, x0, 110, w0, 290)
    texto(c, "COMPARACIÓN EN EL CHIP", x0 + 24, 380, w0, 10, GOLD, "DV-B")
    ecuacion(c, r"\hat{H}_k = \dfrac{Y_k}{X_k}", x0, 356, 24, center_w=w0)
    texto(c, "recibido / esperado", x0, 286, w0, 12, GRAY, align=TA_CENTER)
    texto(c, "AMPLITUD", x0 + 24, 250, w0, 10, GOLD, "DV-B")
    ecuacion(c, r"A_k = \sqrt{R_k^2 + I_k^2}", x0, 226, 24, center_w=w0)
    texto(c, "R, I: parte real e imaginaria (8 bits)", x0, 160, w0, 12, GRAY,
          align=TA_CENTER)
    texto(c, "La amplitud no tiene unidades físicas: se analizan sus "
             "<b>variaciones relativas</b>.", M, 92, 460, 14, GRAY)


@diapo
def cuerpo(c, n, total):
    marco(c, n, total, "Marco teórico", "Por qué el cuerpo cambia la señal")
    tarjeta(c, M, 330, W - 2 * M, 80)
    ecuacion(c, r"A_k(t) \approx |H_{s,k}| + |a_d|\,\cos\!\left(\theta_{k0} + "
                r"\dfrac{4\pi\,x(t)}{\lambda}\right)", M, 400, 22, center_w=W - 2 * M)
    texto(c, "parte fija (paredes, muebles)  +  rebote en el tórax, que gira al "
             "desplazarse x(t)  ·  λ = 12,19 cm (canal 11)", M, 318, W - 2 * M, 12.5,
          GRAY, align=TA_CENTER)
    y = 272
    for b in ("<b>θ<sub>k0</sub> distinto en cada subportadora:</b> unas ven la "
              "respiración fuerte, otras débil o en contrafase.",
              "<b>La respiración deja picos en 1×, 2×, 3×… su ritmo:</b> del 4× en "
              "adelante caen en la banda del pulso.",
              "<b>La señal es proporcional al desplazamiento.</b>"):
        y -= vinyeta(c, b, M, y, 500, 15.5, gap=12)
    x0 = 600
    for i, (t, d, b, col) in enumerate((("Respiración", "≈ 5 mm", "β = 0,52", NAVY),
                                        ("Latido", "≈ 0,2 mm", "β = 0,021", RED))):
        yy = 190 - i * 92
        tarjeta(c, x0, yy, W - M - x0, 80)
        c.setFillColor(col)
        c.rect(x0, yy, 4, 80, stroke=0, fill=1)
        texto(c, t, x0 + 20, yy + 66, 140, 15, NAVY, "DV-B")
        texto(c, d, x0 + 20, yy + 40, 140, 13, GRAY)
        texto(c, b, x0 + 150, yy + 56, 140, 20, col, "DV-B")
    texto(c, "El latido da una señal <b>≈ 24 veces menor</b>.", x0, 82,
          W - M - x0, 13.5, INK)




@diapo
def antecedentes(c, n, total):
    marco(c, n, total, "Marco teórico", "Antecedentes")
    hitos = (("2011", "Halperin et al.", "Herramienta de CSI para tarjetas Intel 5300 "
              "[6]."),
             ("2015", "Liu et al.", "Respiración y pulso durante el sueño con Wi-Fi "
              "comercial [4]."),
             ("2016", "Wang et al.", "Efecto de la posición y orientación en la "
              "respiración [3]."),
             ("2017", "PhaseBeat", "Usa la fase de la CSI tras corregir desfases [5]."),
             ("2025", "IEEE 802.11bf", "El sensado WLAN entra en el estándar [8]."),
             ("Hoy", "Este proyecto", "ESP32-S3 de una antena, solo amplitud [1, 2]."))
    yl = 330
    c.setStrokeColor(LINE)
    c.setLineWidth(2)
    c.line(M, yl, W - M, yl)
    cw = (W - 2 * M) / len(hitos)
    for i, (a, t, d) in enumerate(hitos):
        x = M + i * cw
        ultimo = i == len(hitos) - 1
        col = GOLD if ultimo else NAVY
        c.setFillColor(col)
        c.circle(x + 14, yl, 8, stroke=0, fill=1)
        texto(c, a, x, yl + 46, cw - 10, 22, col, "DV-B")
        texto(c, t, x, yl - 26, cw - 14, 14.5, NAVY, "DV-B")
        texto(c, d, x, yl - 66, cw - 14, 12.5, GRAY)
    texto(c, "La idea de fondo es la misma en todos: el cuerpo altera los caminos de la "
             "señal y eso queda registrado en la CSI.", M, 112, W - 2 * M, 14.5, INK)


@diapo
def materiales(c, n, total):
    marco(c, n, total, "Metodología y desarrollo", "Materiales y fases")
    texto(c, "MATERIALES Y HERRAMIENTAS", M, 420, 360, 10.5, GOLD, "DV-B")
    mats = (("2 × ESP32-S3-N16R8", "una como TX, otra como RX"),
            ("ESP-IDF + VS Code", "firmware en C"),
            ("Python 3", "NumPy · SciPy · Matplotlib · pySerial"),
            ("PC con Linux y USB", "alimentación y lectura del RX"),
            ("Git + GitHub", "versionado y documentación"))
    y = 400
    for t, d in mats:
        tarjeta(c, M, y - 56, 360, 52)
        texto(c, t, M + 18, y - 12, 330, 14.5, NAVY, "DV-B")
        texto(c, d, M + 18, y - 32, 330, 12, GRAY)
        y -= 62
    x0 = M + 400
    texto(c, "FASES", x0, 420, 300, 10.5, GOLD, "DV-B")
    fases = ("Estudio de OFDM, CSI y del API del ESP32",
             "Firmware del transmisor",
             "Firmware del receptor",
             "Programa del PC y señal sintética",
             "Pruebas con las dos placas",
             "Corrección: detección en hilo propio",
             "Documentación: informe y presentación")
    y = 398
    for i, t in enumerate(fases, 1):
        c.setFillColor(NAVY)
        c.circle(x0 + 13, y - 10, 13, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont("DV-B", 12)
        c.drawCentredString(x0 + 13, y - 14.5, str(i))
        texto(c, t, x0 + 38, y - 2, W - M - x0 - 38, 14.5, INK)
        if i < len(fases):
            c.setStrokeColor(LINE)
            c.setLineWidth(1.5)
            c.line(x0 + 13, y - 24, x0 + 13, y - 32)
        y -= 44


@diapo
def montaje(c, n, total):
    marco(c, n, total, "Metodología y desarrollo", "Montaje")
    yb, hb = 250, 96

    def caja(x, w, t, s, fill=NAVY, col=white):
        tarjeta(c, x, yb, w, hb, fill)
        texto(c, t, x, yb + hb - 26, w, 18, col, "DV-B", align=TA_CENTER)
        texto(c, s, x, yb + hb - 54, w, 12, HexColor("#b9c4d2") if fill == NAVY
              else GRAY, align=TA_CENTER)

    caja(M, 150, "TX", "ESP32-S3<br/>emite 100 tramas/s")
    caja(470, 150, "RX", "ESP32-S3<br/>captura la CSI")
    caja(760, W - M - 760, "PC", "Python<br/>csi_viewer.py", SOFT, NAVY)
    ondas(c, M + 150, yb + hb / 2, (26, 42, 58), GOLD, 1.6, -35, 70)
    # persona
    px, py = 340, yb + 26
    c.setFillColor(STONE)
    c.circle(px, py + 70, 11, stroke=0, fill=1)
    c.roundRect(px - 16, py, 32, 56, 12, stroke=0, fill=1)
    flecha(c, 620, yb + hb / 2, 755, yb + hb / 2, GRAY)
    texto(c, "USB · CSI_DATA", 620, yb + hb / 2 + 26, 135, 11, GRAY, align=TA_CENTER)
    c.setStrokeColor(LINE)
    c.setDash(4, 4)
    c.line(M + 150, yb - 22, 470, yb - 22)
    c.setDash()
    texto(c, "1 – 3 m · persona en medio, a la altura del tórax", M + 150, yb - 30,
          320, 12, GRAY, align=TA_CENTER)
    chips = ("ESP-NOW broadcast", "HT20 MCS0 (OFDM)", "Canal 11 · 2,4 GHz",
             "CSI L-LTF · 128 B/trama")
    x = M
    for t in chips:
        w = pdfmetrics.stringWidth(t, "DV", 12.5) + 30
        tarjeta(c, x, 96, w, 32, SOFT, LINE, 16)
        c.setFillColor(INK)
        c.setFont("DV", 12.5)
        c.drawCentredString(x + w / 2, 107, t)
        x += w + 12
    texto(c, "Detalle clave: ESP-NOW va por defecto a 1 Mbps (802.11b), que no "
             "genera CSI útil. Se fuerza 802.11n MCS0.", M, 76, W - 2 * M, 12.5, GRAY)


@diapo
def hilos(c, n, total):
    marco(c, n, total, "Metodología y desarrollo", "Software: tres hilos independientes")
    cols = (("Lector", "100 / s", "Lee el puerto serie, calcula las 52 amplitudes y "
             "las guarda en un búfer de 40 s."),
            ("Procesador", "10 Hz · 1 Hz", "Rápido: movimiento y estado.<br/>Lento: "
             "respiración y pulso."),
            ("Interfaz", "2 Hz", "Solo dibuja. No toma ninguna decisión."))
    cw, gap = (W - 2 * M - 2 * 40) / 3, 40
    for i, (t, r, d) in enumerate(cols):
        x = M + i * (cw + gap)
        tarjeta(c, x, 150, cw, 250)
        texto(c, t, x + 24, 376, cw - 48, 20, NAVY, "DV-B")
        texto(c, r, x + 24, 340, cw - 48, 30, GOLD, "DV-B")
        texto(c, d, x + 24, 280, cw - 48, 14.5, GRAY)
        if i < 2:
            flecha(c, x + cw + 6, 275, x + cw + gap - 6, 275, GOLD, 2)
    texto(c, "La detección <b>no depende del refresco de la pantalla</b>: cada cambio "
             "de estado se imprime en la terminal y se guarda en un historial.",
          M, 120, W - 2 * M, 15, INK)


@diapo
def cadena(c, n, total):
    marco(c, n, total, "Metodología · procesado", "Cadena de procesado")

    def caja(x, y, w, t, fill=SOFT, col=NAVY, h=50):
        tarjeta(c, x, y, w, h, fill)
        texto(c, t, x + 6, y + h / 2 + 9, w - 12, 12.5, col, "DV-B", leading=15,
              align=TA_CENTER)

    wc = 140
    for i, t in enumerate(("Línea CSI", "52 amplitudes", "Remuestreo<br/>50 Hz")):
        y = 330 - i * 80
        caja(M, y, wc, t, NAVY, white)
        if i < 2:
            flecha(c, M + wc / 2, y - 3, M + wc / 2, y - 27)
    xr, wb, gb = M + wc + 56, 112, 16
    filas = ((290, "RÁPIDO · cada 0,1 s", ("Mediana de 3", "Paso alto 2 Hz",
              "M = media<br/>σ/μ", "z-score", "Estado")),
             (170, "LENTO · cada 1 s", ("Hampel", "Paso banda", "PCA", "Hann + FFT",
              "rpm · lpm")))
    xe = M + wc + 26
    c.setStrokeColor(GRAY)
    c.setLineWidth(1.6)
    c.line(M + wc + 3, 195, xe, 195)
    c.line(xe, 195, xe, 315)
    flecha(c, xe, 315, xr - 4, 315)
    flecha(c, xe, 195, xr - 4, 195)
    for y, etiqueta, pasos in filas:
        texto(c, etiqueta, xr, y + 72, 300, 10.5, GOLD, "DV-B")
        for i, t in enumerate(pasos):
            x = xr + i * (wb + gb)
            ultimo = i == len(pasos) - 1
            caja(x, y, wb, t, GOLD if ultimo else SOFT, white if ultimo else NAVY)
            if not ultimo:
                flecha(c, x + wb + 2, y + 25, x + wb + gb - 2, y + 25)
    texto(c, "Cada paso reduce la información: de ~5200 números por segundo a una "
             "palabra y un número.", M, 120, W - 2 * M, 14, GRAY)


@diapo
def deteccion(c, n, total):
    marco(c, n, total, "Metodología · procesado", "Detección: comparar con la sala vacía")
    x0, w0 = M, 470
    pasos = ((r"M = \dfrac{1}{52}\sum_k \dfrac{\sigma(h_k)}{\mu(\tilde{a}_k)}",
              "Temblor rápido relativo, promedio de las 52"),
             (r"\mu_0 = \mathrm{med}(M_i),\quad \sigma_0 = 1.4826\,\mathrm{MAD} + 0.05\,\mu_0",
              "Calibración robusta: 10 s con la sala vacía"),
             (r"z = \dfrac{M - \mu_0}{\sigma_0}",
              "Cuántas veces se sale de lo normal: un solo número"))
    y = H - 128
    for eq, d in pasos:
        tarjeta(c, x0, y - 96, w0, 92)
        ecuacion(c, eq, x0, y - 10, 17, center_w=w0)
        texto(c, d, x0, y - 70, w0, 12, GRAY, align=TA_CENTER)
        y -= 108
    xs, ws = 580, W - M - 580
    estados = (("CALIBRANDO", "primeros 10 s", STONE),
               ("VACÍO", "ninguna condición", GREEN),
               ("PERSONA QUIETA", "z<sub>mov</sub> &gt; 4  o  z<sub>resp</sub> &gt; 4  ·  5 s",
                AMBER),
               ("MOVIMIENTO", "z<sub>mov</sub> &gt; 15  ·  2 s", RED))
    y = H - 128
    for t, d, col in estados:
        tarjeta(c, xs, y - 70, ws, 66, SOFT)
        c.setFillColor(col)
        c.roundRect(xs, y - 70, 8, 66, 4, stroke=0, fill=1)
        texto(c, t, xs + 24, y - 14, ws - 30, 15, col, "DV-B")
        texto(c, d, xs + 24, y - 40, ws - 30, 12.5, GRAY)
        y -= 80


@diapo
def vitales(c, n, total):
    marco(c, n, total, "Metodología · procesado", "Respiración y pulso")
    cw = (W - 2 * M - 36) / 2
    bloques = (("1 · Combinar las 52 con PCA",
                (r"C = X^{T}X", r"C\,w = \lambda_{\max}\,w", r"y = X\,w"),
                "Pesos con signo: suma alineadas las subportadoras en contrafase. "
                "Como un director de coro."),
               ("2 · Encontrar el ritmo",
                (r"P(f) = \left|\mathrm{FFT}\{y\cdot w_{\mathrm{Hann}}\}\right|^2",
                 r"f^{*} = \arg\max\,P(f)", r"\mathrm{rpm} = 60\,f^{*}"),
                "Ventana de 30 s · calidad q · para el pulso se suprimen los picos de la "
                "respiración · mediana de 7."))
    for i, (t, eqs, d) in enumerate(bloques):
        x = M + i * (cw + 36)
        tarjeta(c, x, 70, cw, 340)
        texto(c, t, x + 26, 388, cw - 52, 18, NAVY, "DV-B")
        y = 340
        for e in eqs:
            _, hh = ecuacion(c, e, x, y, 23, center_w=cw)
            y -= hh + 22
        texto(c, d, x + 26, 150, cw - 52, 13.5, GRAY)


def _figuras_espectro():
    """Figuras didácticas del espectro, calculadas con el código real del visor."""
    import sys
    sys.path.insert(0, os.path.join(RAIZ, "csi_rx", "tools"))
    import numpy as np
    import csi_viewer as cv
    fs, N = 50.0, 1500
    t = np.arange(N) / fs
    rng = np.random.default_rng(0)
    base = 20 + 10 * rng.random(52)
    gb, gh = rng.uniform(0.5, 1.5, 52), rng.uniform(0.5, 1.5, 52)
    A = (base + rng.normal(0, 0.15, (N, 52))
         + 0.8 * np.outer(np.sin(2 * np.pi * 0.25 * t), gb)
         + 0.08 * np.outer(np.sin(2 * np.pi * 1.2 * t), gh))
    yb = cv.band_signal(A, fs, 0.1, 0.5)
    # Ejemplo del pulso: 66 lpm (1,1 Hz), lejos de los armónicos de 15 rpm
    A2 = (base + rng.normal(0, 0.15, (N, 52))
          + 0.8 * np.outer(np.sin(2 * np.pi * 0.25 * t), gb)
          + 0.08 * np.outer(np.sin(2 * np.pi * 1.1 * t), gh))
    yh = cv.band_signal(A2, fs, 0.8, 2.0)
    fb, _ = cv.dominant_freq(yb, fs, 0.1, 0.5)
    fh, _ = cv.dominant_freq(yh, fs, 0.8, 2.0, exclude=[(k * fb, 0.06) for k in range(2, 9)])
    nfft = 8192
    fr = np.fft.rfftfreq(nfft, 1 / fs)

    def esp(y):
        P = np.abs(np.fft.rfft(y * np.hanning(len(y)), nfft)) ** 2
        return P / P.max()

    navy, gold, red, gray = "#13233a", "#d4a24c", "#c0463a", "#6b7683"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13,
                         "axes.edgecolor": "#b8c0ca", "axes.labelcolor": gray,
                         "xtick.color": gray, "ytick.color": gray})
    rutas = {}

    # --- respiración: tiempo -> frecuencia
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.6, 3.7),
                                 gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.45})
    a1.plot(t, yb / np.abs(yb).max(), color=navy, lw=1.8)
    a1.set_xlim(0, 30)
    a1.set_yticks([])
    a1.set_xlabel("tiempo (s)")
    a1.set_title("Lo que mide el sensor: 30 s de señal", color=navy, fontsize=14,
                 loc="left", fontweight="bold")
    a1.annotate("", xy=(4, 1.12), xytext=(8, 1.12),
                arrowprops=dict(arrowstyle="<->", color=gold, lw=2))
    a1.text(6, 1.2, "4 s", color=gold, ha="center", fontsize=12, fontweight="bold")
    a1.set_ylim(-1.3, 1.45)
    a1.text(29.5, -1.22, "7,5 ondas en 30 s", color=gray, ha="right", fontsize=12)
    m = (fr >= 0.05) & (fr <= 0.6)
    a2.fill_between(fr[m], esp(yb)[m], color=navy, alpha=0.12)
    a2.plot(fr[m], esp(yb)[m], color=navy, lw=1.8)
    a2.axvline(fb, color=red, ls="--", lw=1.4)
    a2.annotate(f"pico en {fb:.2f} Hz".replace(".", ","), xy=(fb, 1), xytext=(0.36, 0.82),
                color=red, fontsize=13, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=red, lw=1.4))
    a2.set_xlabel("frecuencia (Hz) = ciclos por segundo")
    a2.set_yticks([])
    a2.set_ylim(0, 1.12)
    a2.set_title("Su espectro: qué ritmos contiene", color=navy, fontsize=14, loc="left",
                 fontweight="bold")
    fig.text(0.535, 0.5, "FFT", color=gold, fontsize=15, fontweight="bold", ha="center")
    fig.patches.append(matplotlib.patches.FancyArrowPatch(
        (0.51, 0.43), (0.565, 0.43), transform=fig.transFigure, arrowstyle="-|>",
        mutation_scale=22, color=gold, lw=2.2))
    for a in (a1, a2):
        a.spines[["top", "right", "left"]].set_visible(False)
    rutas["resp"] = os.path.join(EQ_DIR, "didactica_resp.png")
    fig.savefig(rutas["resp"], dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)

    # --- pulso: zonas excluidas
    fig, ax = plt.subplots(figsize=(7.4, 3.9))
    m = (fr >= 0.75) & (fr <= 2.05)
    ax.axvspan(0.8, 2.0, color="#eef1f5", lw=0)
    for k in range(2, 9):
        f0 = k * fb
        if 0.8 <= f0 <= 2.0:
            ax.axvspan(f0 - 0.06, f0 + 0.06, color="#c9ced5", lw=0)
            ax.text(f0, 1.17, f"{k}×", color=gray, ha="center", fontsize=12,
                    fontweight="bold")
            ax.text(f0, 1.07, f"{f0 * 60:.0f}", color=gray, ha="center", fontsize=10)
    ax.plot(fr[m], esp(yh)[m], color=navy, lw=1.8)
    ax.axvline(fh, color=red, ls="--", lw=1.4)
    ax.annotate(f"pulso: {fh:.2f} Hz".replace(".", ","), xy=(fh, 0.95),
                xytext=(1.3, 0.72), color=red, fontsize=13, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=red, lw=1.4))
    ax.set_xlim(0.75, 2.05)
    ax.set_ylim(0, 1.28)
    ax.set_yticks([])
    ax.set_xlabel("frecuencia (Hz)")
    ax.spines[["top", "right", "left"]].set_visible(False)
    rutas["pulso"] = os.path.join(EQ_DIR, "didactica_pulso.png")
    fig.savefig(rutas["pulso"], dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    rutas["fb"], rutas["fh"] = fb, fh
    return rutas


def dec(v, d):
    return f"{v:.{d}f}".replace(".", ",")


_FIG_ESP = _figuras_espectro()


@diapo
def espectro(c, n, total):
    marco(c, n, total, "Metodología · procesado", "Del ritmo a un número: la respiración")
    imagen(c, _FIG_ESP["resp"], M, 196, W - 2 * M, 226)
    fb = _FIG_ESP["fb"]
    pasos = (("1", "La curva se repite", "Una respiración cada 4 s: "
              "7,5 en 30 segundos."),
             ("2", "La FFT busca ritmos", "Mide cuánta energía hay en cada "
              "velocidad de oscilación."),
             ("3", "El pico más alto gana", f"{dec(fb, 2)} Hz × 60 s = "
              f"<b>{fb * 60:.0f} respiraciones por minuto</b>."))
    cw, gap = (W - 2 * M - 2 * 20) / 3, 20
    for i, (k, t, d) in enumerate(pasos):
        x = M + i * (cw + gap)
        tarjeta(c, x, 58, cw, 120, NAVY if i == 2 else SOFT)
        col_t = white if i == 2 else NAVY
        col_d = HexColor("#b9c4d2") if i == 2 else GRAY
        c.setFillColor(GOLD)
        c.circle(x + 30, 148, 14, stroke=0, fill=1)
        c.setFillColor(white if i != 2 else NAVY)
        c.setFont("DV-B", 14)
        c.drawCentredString(x + 30, 143, k)
        texto(c, t, x + 54, 158, cw - 70, 15.5, col_t, "DV-B")
        texto(c, d, x + 22, 122, cw - 40, 13.5, col_d)


@diapo
def espectro_pulso(c, n, total):
    marco(c, n, total, "Metodología · procesado", "El pulso: primero se suprime la respiración")
    wi = 520
    imagen(c, os.path.join(FIG, "fig5_armonicos.png"), M - 10, 56, wi, 372)
    x0 = M + wi + 24
    w0 = W - M - x0
    y = 418
    y -= vinyeta(c, "La respiración deja <b>picos en 1×, 2×, 3×…</b> su ritmo. Con 15 rpm, "
                    "los de <b>60, 75, 90, 105 y 120 lpm</b> caen en la banda del pulso.",
                 x0, y, w0, 13.5, gap=14)
    texto(c, "PARA EL PULSO SE SUPRIME LA RESPIRACIÓN", x0, y, w0, 10.5, GOLD, "DV-B")
    y -= 24
    for k, t in (("1", "Se mide la respiración f<sub>b</sub>."),
                 ("2", "Paso banda 0,8–2 Hz: quita f<sub>b</sub>, 2× y 3×."),
                 ("3", "Se borran ±0,06 Hz alrededor de cada múltiplo k·f<sub>b</sub> "
                       "(gris)."),
                 ("4", "El pico más alto que queda es el pulso.")):
        c.setFillColor(NAVY)
        c.circle(x0 + 10, y - 9, 10, stroke=0, fill=1)
        c.setFillColor(white)
        c.setFont("DV-B", 11)
        c.drawCentredString(x0 + 10, y - 13, k)
        y -= texto(c, t, x0 + 28, y, w0 - 28, 13.5, INK) + 10
    y -= 4
    texto(c, "Sin el paso 3 ganaría el eco 4× (60 lpm); con él sale el latido: "
             "<b>66 lpm</b>.", x0, y, w0, 13.5, INK)
    texto(c, "Ilustración con el modelo físico: respiración no senoidal de 15 rpm y "
             "latido de 66 lpm.", x0, 82, w0, 11, GRAY)


@diapo
def subportadoras(c, n, total):
    marco(c, n, total, "Metodología · procesado", "Qué subportadoras aportan más")
    wi = 500
    imagen(c, os.path.join(FIG, "fig6_subportadoras.png"), M - 10, 50, wi, 380)
    x0 = M + wi + 20
    w0 = W - M - x0
    texto(c, "RANGO: 52 SUBPORTADORAS, k = ±1…±26", x0, 420, w0, 10.5, GOLD,
          "DV-B")
    filas = (("Movimiento", "Las 52 con el mismo peso (promedio).",
              f"Exteriores ×{dec(SUB['mov_ext'], 1)} · centrales ×{dec(SUB['mov_cen'], 1)}"),
             ("Respiración", "Las 52 con pesos de la PCA.",
              f"Exteriores ×{dec(SUB['resp_ext'], 1)} · centrales ×{dec(SUB['resp_cen'], 1)}"),
             ("Pulso", "Las 52 con pesos de la PCA en su banda.",
              "Sin referencia real: el modelo indica las mismas que la respiración"))
    y = 396
    for t, d, r in filas:
        tarjeta(c, x0, y - 92, w0, 86)
        texto(c, t, x0 + 16, y - 10, w0 - 30, 14.5, NAVY, "DV-B")
        texto(c, d, x0 + 16, y - 32, w0 - 30, 12, INK)
        texto(c, r, x0 + 16, y - 54, w0 - 30, 12, GRAY)
        y -= 98
    texto(c, "Captura real: exteriores |k| = 14…26, centrales |k| ≤ 9. Depende de dónde "
             "estén las placas; la PCA reparte los pesos sola.", x0, y - 2, w0, 11, GRAY)


@diapo
def interfaz(c, n, total):
    marco(c, n, total, "Resultados y demostración", "Interfaz en tiempo real")
    imagen(c, os.path.join(RAIZ, "csi_rx", "tools", "preview_simulado.png"),
           M + 40, 58, W - 2 * M - 300, 360)
    x0 = W - M - 230
    y = 400
    for t, d in (("Textura 2D", "52 subportadoras × 15 s"),
                 ("Franja de estados", "últimos 60 s, cada 0,1 s"),
                 ("Índice de movimiento", "con los umbrales"),
                 ("Respiración y pulso", "curvas de 30 s")):
        texto(c, t, x0, y, 230, 14, NAVY, "DV-B")
        texto(c, d, x0, y - 20, 230, 12, GRAY)
        y -= 70


@diapo
def resultados(c, n, total):
    marco(c, n, total, "Resultados y demostración", "Validación")
    nums = ((dec(MC["resp_err_medio"], 2), "rpm", "error medio de la respiración",
             f"{MC['n']} casos simulados (Monte Carlo)"),
            (f"{MC['pulso_ok3']:.0f} %", "", "pulso dentro de ±3 lpm",
             f"{MC['pulso_ok3_lejos']:.0f} % si no coincide con un eco"),
            ("0,6 s", "", "movimiento más corto detectado", "con la pantalla a 0,6 fps"),
            ("76", "/s", "tramas que llegan al PC", "hardware real; el TX envía 99,9/s"))
    cw, gap = (W - 2 * M - 3 * 20) / 4, 20
    for i, (v, u, t, s) in enumerate(nums):
        x = M + i * (cw + gap)
        tarjeta(c, x, 200, cw, 200)
        c.setFillColor(NAVY)
        c.setFont("DV-B", 40)
        c.drawString(x + 22, 320, v)
        if u:
            c.setFont("DV-B", 16)
            c.setFillColor(GOLD)
            c.drawString(x + 30 + pdfmetrics.stringWidth(v, "DV-B", 40), 322, u)
        texto(c, t, x + 22, 296, cw - 44, 14, INK, "DV-B")
        texto(c, s, x + 22, 250, cw - 44, 12, GRAY)
    texto(c, "<b>Simulación:</b> respiración, pulso y movimiento con valores conocidos, "
             "procesados con el código del visor.", M, 168, W - 2 * M, 14.5, INK)
    texto(c, "<b>Hardware real:</b> el sistema detecta presencia y movimiento entre las "
             "placas. La medición de respiración y pulso frente a una referencia queda "
             "pendiente.", M, 132, W - 2 * M, 14.5, INK)


@diapo
def montecarlo(c, n, total):
    marco(c, n, total, "Resultados y demostración", f"Validación con {MC['n']} casos")
    cw = 360
    tarjeta(c, M, 70, cw, 350, NAVY)
    texto(c, "QUÉ ES MONTE CARLO", M + 24, 398, cw - 48, 10.5, GOLD, "DV-B")
    texto(c, "Repetir la prueba muchas veces con valores al azar y contar cuántas sale "
             "bien. Un solo caso puede acertar por suerte.", M + 24, 374, cw - 48, 14,
          white)
    y = 280
    for t in ("Respiración al azar: 12–20 rpm.",
              "Pulso al azar: 60–96 lpm.",
              "Ruido y ganancias al azar en las 52 subportadoras.",
              "Mismas funciones del visor, con la respiración suprimida."):
        y -= vinyeta(c, t, M + 24, y, cw - 48, 13, white, gap=8)
    x0 = M + cw + 32
    w0 = W - M - x0
    filas = (("Respiración: error medio", f"{dec(MC['resp_err_medio'], 2)} rpm"),
             ("Respiración: error máximo", f"{dec(MC['resp_err_max'], 2)} rpm"),
             ("Pulso dentro de ±3 lpm", f"{MC['pulso_ok3']:.0f} %"),
             ("· lejos de un eco de la respiración", f"{MC['pulso_ok3_lejos']:.0f} %"),
             ("· a menos de 0,06 Hz de un eco", f"{MC['pulso_ok3_cerca']:.0f} %"))
    y = 420
    for i, (k, v) in enumerate(filas):
        if i % 2 == 0:
            tarjeta(c, x0, y - 44, w0, 44, SOFT, r=6)
        texto(c, k, x0 + 16, y - 12, w0 - 120, 14, INK)
        c.setFillColor(NAVY)
        c.setFont("DV-B", 16)
        c.drawRightString(x0 + w0 - 16, y - 28, v)
        y -= 44
    texto(c, "Todos los fallos del pulso ocurren cuando cae junto a un eco: al suprimir "
             "la respiración se borra también el pulso.", x0, y - 16, w0, 13.5, INK)
    texto(c, "Límite optimista: en la simulación el latido es 10 veces menor que la "
             "respiración (el modelo físico da 24) y la respiración no deja ecos.",
          x0, y - 76, w0, 12, GRAY)


@diapo
def interpretacion(c, n, total):
    marco(c, n, total, "Análisis y discusión", "Qué significan los resultados")
    items = (("El procesado es correcto", GREEN,
              f"{MC['n']} casos: respiración con error medio de "
              f"{dec(MC['resp_err_medio'], 2)} rpm; pulso ±3 lpm en el "
              f"{MC['pulso_ok3']:.0f} %.",
              "Solo prueba el procesado: la señal sintética no reproduce todo el "
              "entorno."),
             ("La detección no depende de la pantalla", GREEN,
              "Movimiento de 0,6 s detectado con la interfaz a 0,6 fps; 10 estados por "
              "segundo sin huecos.",
              "En el hardware, presencia y movimiento se detectan como predice el "
              "modelo."),
             ("El pulso es el punto débil", AMBER,
              "La señal es ≈ 24 veces menor que la respiratoria y la CSI tiene 8 bits.",
              "En el hardware es probable que quede bajo el ruido."))
    cw, gap = (W - 2 * M - 2 * 24) / 3, 24
    for i, (t, col, a, b) in enumerate(items):
        x = M + i * (cw + gap)
        tarjeta(c, x, 74, cw, 340)
        c.setFillColor(col)
        c.rect(x, 74 + 340 - 5, cw, 5, stroke=0, fill=1)
        ht = texto(c, t, x + 22, 388, cw - 44, 18, NAVY, "DV-B")
        ha = texto(c, a, x + 22, 388 - ht - 22, cw - 44, 14, INK)
        texto(c, b, x + 22, 388 - ht - ha - 44, cw - 44, 13, GRAY)


@diapo
def dificultades(c, n, total):
    marco(c, n, total, "Análisis y discusión", "Dificultades y cómo se superaron")
    filas = (("CSI sin información útil", "ESP-NOW iba en 802.11b",
              "Forzar HT20 MCS0 (OFDM)"),
             ("Tramas de otras redes", "El RX oye todo el Wi-Fi cercano",
              "MAC fija y filtro en el RX"),
             ("CPU del RX saturada", "128 printf por línea",
              "Conversión propia a texto"),
             ("Se perdían movimientos cortos", "Detección atada al refresco web",
              "Hilo propio a 10 Hz"),
             ("El filtro borraba el movimiento", "Hampel recortaba los picos",
              "Mediana de 3 muestras"),
             ("Procesado lento: 150 ms", "BLAS con 8 hilos para 52 × 52",
              "1 hilo y eigh de XᵀX: 4 ms"))
    x1, x2, x3 = M, M + 300, M + 560
    c.setFont("DV-B", 10.5)
    c.setFillColor(GOLD)
    for x, t in ((x1 + 18, "DIFICULTAD"), (x2, "CAUSA"), (x3 + 18, "SOLUCIÓN")):
        c.drawString(x, 410, t)
    y = 398
    for i, (p, causa, s) in enumerate(filas):
        h = 46
        tarjeta(c, x1, y - h, 280, h - 6)
        texto(c, p, x1 + 18, y - 14, 260, 13.5, NAVY, "DV-B")
        texto(c, causa, x2, y - 15, 240, 12.5, GRAY)
        flecha(c, x3 - 36, y - 23, x3 - 8, y - 23, GOLD, 1.8)
        tarjeta(c, x3, y - h, W - M - x3, h - 6, HexColor("#eaf3ee"))
        texto(c, s, x3 + 18, y - 14, W - M - x3 - 30, 13.5, GREEN, "DV-B")
        y -= h + 8


@diapo
def limitaciones(c, n, total):
    marco(c, n, total, "Análisis y discusión", "Limitaciones")
    items = (("Sin localización", "Un enlace indica que algo cambia, no dónde."),
             ("Pulso experimental", "Señal ≈ 24 veces menor y CSI de 8 bits."),
             ("Una sola persona", "Con varias, las respiraciones se mezclan."),
             ("Recalibrar", "Mover una placa o un mueble cambia la referencia."),
             ("Latencia", "La ventana de 30 s retrasa 15–30 s los signos vitales."),
             ("Ruido alto", "La PCA puede quedarse con una dirección de ruido."))
    cw, ch, gx, gy = (W - 2 * M - 2 * 24) / 3, 140, 24, 24
    for i, (t, d) in enumerate(items):
        x = M + (i % 3) * (cw + gx)
        y = 262 - (i // 3) * (ch + gy)
        tarjeta(c, x, y, cw, ch)
        c.setFillColor(GOLD)
        c.rect(x, y + ch - 4, cw, 4, stroke=0, fill=1)
        texto(c, t, x + 22, y + ch - 26, cw - 44, 18, NAVY, "DV-B")
        texto(c, d, x + 22, y + ch - 62, cw - 44, 14.5, GRAY)




@diapo
def conclusiones(c, n, total):
    marco(c, n, total, "Conclusiones y recomendaciones", "Respuesta a los objetivos")
    filas = (("OE1", "TX y RX de CSI", "TX 99,9 tramas/s; al PC llegan 76/s", "Cumplido", GREEN),
             ("OE2", "Textura 2D", "52 × 15 s, refresco de 2 Hz", "Cumplido", GREEN),
             ("OE3", "Estados", "0,6 s en simulación; también detecta "
              "en el hardware", "Cumplido", GREEN),
             ("OE4", "Respiración y pulso", f"Monte Carlo: {dec(MC['resp_err_medio'], 2)} rpm de "
              f"error; pulso {MC['pulso_ok3']:.0f} %; sin "
              "validar en persona", "Parcial", AMBER))
    wt = 540
    y = 418
    for k, t, d, est, col in filas:
        tarjeta(c, M, y - 64, wt, 58)
        texto(c, k, M + 16, y - 14, 50, 15, GOLD, "DV-B")
        texto(c, t, M + 66, y - 12, 300, 14, NAVY, "DV-B")
        texto(c, d, M + 66, y - 31, 340, 11.5, GRAY)
        tarjeta(c, M + wt - 104, y - 48, 88, 26, col, r=13)
        c.setFillColor(white)
        c.setFont("DV-B", 11.5)
        c.drawCentredString(M + wt - 60, y - 39, est)
        y -= 68
    texto(c, "Respuesta a la pregunta: <b>sí</b> para presencia y movimiento; la "
             "respiración falta confirmarla en el hardware; el pulso es experimental.",
          M, 132, wt, 13.5, INK)
    x2 = M + wt + 30
    w2 = W - M - x2
    tarjeta(c, x2, 70, w2, 348, NAVY)
    texto(c, "RECOMENDACIONES", x2 + 22, 398, w2 - 44, 10.5, GOLD, "DV-B")
    y = 372
    for b in ("Validar con pulsioxímetro y conteo de respiraciones.",
              "Usar la fase corrigiendo los relojes.",
              "Reducir la latencia&nbsp;(15–30&nbsp;s).",
              "Más receptores para localizar."):
        y -= vinyeta(c, b, x2 + 22, y, w2 - 40, 13.5, white, gap=14)


@diapo
def gracias(c, n, total):
    fondo_oscuro(c)
    texto(c, "Gracias", M, 380, 600, 52, white, "DV-B")
    c.setStrokeColor(GOLD)
    c.setLineWidth(2)
    c.line(M, 300, M + 70, 300)
    texto(c, "¿Preguntas?", M, 282, 600, 24, HexColor("#b9c4d2"))
    texto(c, "CONTACTO", M, 176, 400, 10.5, GOLD, "DV-B")
    texto(c, DATOS["autor"], M, 154, 600, 15, white, "DV-B")
    texto(c, DATOS["contacto"], M, 128, 600, 13.5, HexColor("#b9c4d2"))
    texto(c, DATOS["repo"], M, 106, 600, 13.5, GOLD)


@diapo
def bibliografia(c, n, total):
    marco(c, n, total, "Bibliografía", "Referencias")
    refs = (
        "[1] Espressif Systems. <i>ESP-IDF Programming Guide: Wi-Fi Channel State "
        "Information</i>. docs.espressif.com",
        "[2] Espressif Systems. <i>ESP-CSI</i>. github.com/espressif/esp-csi",
        "[3] H. Wang et al. «Human respiration detection with commodity WiFi devices». "
        "<i>ACM UbiComp</i>, 2016.",
        "[4] J. Liu et al. «Tracking vital signs during sleep leveraging off-the-shelf "
        "WiFi». <i>ACM MobiHoc</i>, 2015.",
        "[5] X. Wang, C. Yang, S. Mao. «PhaseBeat». <i>IEEE ICDCS</i>, 2017.",
        "[6] D. Halperin et al. «Tool release: gathering 802.11n traces with channel "
        "state information». <i>ACM SIGCOMM CCR</i>, 2011.",
        "[7] IEEE Std 802.11-2020. <i>Wireless LAN MAC and PHY Specifications</i>.",
        "[8] IEEE Std 802.11bf-2025. <i>Enhancements for Wireless LAN Sensing</i>.",
        "[9] C. R. Harris et al. «Array programming with NumPy». <i>Nature</i>, 2020.",
        "[10] P. Virtanen et al. «SciPy 1.0». <i>Nature Methods</i>, 2020.")
    cw = (W - 2 * M - 40) / 2
    for col in range(2):
        y = 420
        for r in refs[col * 5:(col + 1) * 5]:
            y -= texto(c, r, M + col * (cw + 40), y, cw, 12.5, INK, leading=17) + 18


# ------------------------------------------------------------------ salida
c = rl_canvas.Canvas(SALIDA, pagesize=(W, H))
c.setTitle("Detección de presencia y signos vitales con Wi-Fi CSI")
c.setAuthor(DATOS["autor"])
total = len(DIAPOS)
for i, f in enumerate(DIAPOS, 1):
    f(c, i, total)
    c.showPage()
c.save()
print("PDF:", SALIDA, "diapositivas:", total)

