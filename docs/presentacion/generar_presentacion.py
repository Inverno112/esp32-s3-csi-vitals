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

DATOS = {
    "autor": "Adrian Alberto Diosa Benavides",
    "asignatura": "Teoría de la información y las comunicaciones",
    "profesor": "Oswaldo Rojas Camacho",
    "fecha": "Diciembre de 2026",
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
    c.drawString(M, H - 80, DATOS["asignatura"].upper())
    ht = texto(c, "Detección de presencia, movimiento<br/>y signos vitales con Wi-Fi CSI",
               M, H - 116, 800, 36, white, "DV-B", leading=46)
    y = H - 116 - ht - 22
    texto(c, "Dos ESP32-S3  ·  ESP-IDF  ·  Procesado en tiempo real con Python",
          M, y, 700, 17, HexColor("#b9c4d2"))
    c.setStrokeColor(GOLD)
    c.setLineWidth(2)
    c.line(M, y - 48, M + 70, y - 48)
    texto(c, DATOS["autor"], M, 150, 600, 18, white, "DV-B")
    texto(c, f"Profesor: {DATOS['profesor']}", M, 120, 600, 14, HexColor("#b9c4d2"))
    texto(c, DATOS["fecha"], M, 96, 600, 14, HexColor("#b9c4d2"))


@diapo
def idea(c, n, total):
    marco(c, n, total, "Introducción", "La idea")
    texto(c, "Una placa emite señal Wi-Fi y otra la recibe. Cuando una persona se "
             "mueve o respira entre ellas, <b>la señal cambia</b>, y un programa "
             "detecta esos cambios.", M, H - 135, W - 2 * M, 24, INK, leading=34)
    items = (("Sin cámaras", "No se graba imagen: solo se mide cómo llega la señal."),
             ("Sin contacto", "La persona no lleva ningún sensor encima."),
             ("Bajo coste", "Dos microcontroladores ESP32-S3 con una antena cada uno."))
    cw, gap = (W - 2 * M - 2 * 24) / 3, 24
    for i, (t, d) in enumerate(items):
        x = M + i * (cw + gap)
        tarjeta(c, x, 80, cw, 150)
        c.setFillColor(GOLD)
        c.rect(x, 80 + 150 - 4, cw, 4, stroke=0, fill=1)
        texto(c, t, x + 22, 80 + 150 - 26, cw - 44, 19, NAVY, "DV-B")
        texto(c, d, x + 22, 80 + 150 - 64, cw - 44, 14.5, GRAY)


@diapo
def csi(c, n, total):
    marco(c, n, total, "Fundamentos", "Qué mide el receptor: la CSI")
    y = H - 135
    for b in ("Wi-Fi 802.11n a 20 MHz divide el canal en <b>64 subportadoras</b> "
              "(OFDM), separadas 312,5 kHz.",
              "Cada trama empieza con una secuencia <b>conocida</b> (L-LTF).",
              "El chip compara lo que llegó con lo esperado: eso es la <b>CSI</b>, "
              "un número complejo por subportadora.",
              "Se usan las <b>52</b> subportadoras con señal y solo su "
              "<b>amplitud</b>."):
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
    marco(c, n, total, "Fundamentos", "Por qué el cuerpo cambia la señal")
    tarjeta(c, M, 330, W - 2 * M, 80)
    ecuacion(c, r"A_k(t) \approx |H_{s,k}| + |a_d|\,\cos\!\left(\theta_{k0} + "
                r"\dfrac{4\pi\,x(t)}{\lambda}\right)", M, 400, 22, center_w=W - 2 * M)
    texto(c, "parte fija (paredes, muebles)  +  rebote en el tórax, que gira al "
             "desplazarse x(t)  ·  λ = 12,19 cm (canal 11)", M, 318, W - 2 * M, 12.5,
          GRAY, align=TA_CENTER)
    y = 272
    for b in ("<b>θ<sub>k0</sub> distinto en cada subportadora:</b> unas ven la "
              "respiración fuerte, otras débil o en contrafase.",
              "<b>El coseno genera armónicos</b> en 2f, 3f… que caen en la banda "
              "del pulso.",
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
def montaje(c, n, total):
    marco(c, n, total, "Diseño", "Montaje")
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
             "CSI L-LTF · 128 B/trama", "921 600 baudios")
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
    marco(c, n, total, "Diseño", "Software: tres hilos independientes")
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
    marco(c, n, total, "Procesado", "Cadena de procesado")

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
    marco(c, n, total, "Procesado", "Detección: comparar con la sala vacía")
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
    marco(c, n, total, "Procesado", "Respiración y pulso")
    cw = (W - 2 * M - 36) / 2
    bloques = (("1 · Combinar las 52 con PCA",
                (r"C = X^{T}X", r"C\,w = \lambda_{\max}\,w", r"y = X\,w"),
                "Pesos con signo: suma alineadas las subportadoras en contrafase. "
                "Como un director de coro."),
               ("2 · Encontrar el ritmo",
                (r"P(f) = \left|\mathrm{FFT}\{y\cdot w_{\mathrm{Hann}}\}\right|^2",
                 r"f^{*} = \arg\max\,P(f)", r"\mathrm{rpm} = 60\,f^{*}"),
                "Ventana de 30 s · calidad q · se excluyen los armónicos de la "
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


@diapo
def espectro(c, n, total):
    marco(c, n, total, "Procesado", "El ritmo en el espectro")
    imagen(c, os.path.join(FIG, "fig4_espectro.png"), M, 90, W - 2 * M, 320)
    texto(c, "Simulación con 15 rpm y 72 lpm, procesada con el código del visor. En "
             "gris, los armónicos de la respiración excluidos al buscar el pulso.",
          M, 80, W - 2 * M, 12.5, GRAY, align=TA_CENTER)


@diapo
def interfaz(c, n, total):
    marco(c, n, total, "Resultados", "Interfaz en tiempo real")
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
    marco(c, n, total, "Resultados", "Validación")
    nums = (("15,0", "rpm", "respiración", "real: 15 rpm"),
            ("71,4", "lpm", "pulso", "real: 72 lpm"),
            ("0,6 s", "", "movimiento más corto detectado", "con la pantalla a 0,6 fps"),
            ("20 ms", "", "por ciclo de procesado", "de 100 ms disponibles"))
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
    texto(c, "<b>Señal sintética</b> generada con el modelo físico (respiración, latido, "
             "ruido y ráfagas de movimiento).", M, 168, W - 2 * M, 14.5, INK)
    texto(c, "<b>Hardware real:</b> el sistema detecta presencia y movimiento entre las "
             "placas. La medición de respiración y pulso frente a una referencia queda "
             "pendiente.", M, 132, W - 2 * M, 14.5, INK)


@diapo
def limitaciones(c, n, total):
    marco(c, n, total, "Discusión", "Limitaciones")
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
    marco(c, n, total, "Cierre", "Conclusiones y trabajo futuro")
    cw = (W - 2 * M - 40) / 2
    texto(c, "CONCLUSIONES", M, 410, cw, 11, GOLD, "DV-B")
    y = 380
    for b in ("Sistema completo con dos ESP32-S3: firmware de captura y procesado "
              "en tiempo real.",
              "Detección de presencia y movimiento funcionando con el hardware.",
              "Respiración recuperada con precisión en simulación.",
              "El modelo físico explica por qué combinar subportadoras y por qué "
              "el pulso es difícil."):
        y -= vinyeta(c, b, M, y, cw, 17, gap=20)
    x2 = M + cw + 40
    texto(c, "TRABAJO FUTURO", x2, 410, cw, 11, GOLD, "DV-B")
    y = 380
    for b in ("Validar respiración y pulso con una referencia real.",
              "Incorporar la fase corrigiendo los desfases de reloj.",
              "Reducir la latencia de la estimación.",
              "Añadir receptores para localizar a la persona."):
        y -= vinyeta(c, b, x2, y, cw, 17, gap=20)


@diapo
def gracias(c, n, total):
    fondo_oscuro(c)
    texto(c, "Gracias", M, 340, 600, 52, white, "DV-B")
    c.setStrokeColor(GOLD)
    c.setLineWidth(2)
    c.line(M, 260, M + 70, 260)
    texto(c, "¿Preguntas?", M, 240, 600, 22, HexColor("#b9c4d2"))
    texto(c, DATOS["repo"], M, 120, 600, 14, GOLD)
    texto(c, DATOS["autor"], M, 94, 600, 13, HexColor("#b9c4d2"))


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
