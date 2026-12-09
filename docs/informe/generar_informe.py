#!/usr/bin/env python3
"""Genera docs/informe/informe_csi_esp32.pdf.

Uso (desde la raíz del repositorio):
    pip install reportlab matplotlib numpy scipy
    python docs/figuras/generar_figuras.py
    python docs/informe/generar_informe.py

Edita el diccionario DATOS para poner nombre, docente, institución, fecha y contacto.
"""
import hashlib
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

DATOS = {
    "titulo": "Detección de presencia, movimiento y signos vitales "
              "mediante Wi-Fi CSI con dos ESP32-S3",
    "subtitulo": "Informe del proyecto final de curso",
    "autor": "Adrian Alberto Diosa Benavides",
    "asignatura": "Teoría de la información y las comunicaciones",
    "profesor": "Oswaldo Rojas Camacho",
    "institucion": "Universidad Nacional de Colombia",
    "fecha": "Diciembre de 2026",
    "contacto": "github.com/Inverno112",
    "repo": "https://github.com/Inverno112/esp32-s3-csi-vitals",
}

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
FIG = os.path.join(RAIZ, "docs", "figuras")
EQ_DIR = os.path.join(AQUI, "_ecuaciones")
SALIDA = os.path.join(AQUI, "informe_csi_esp32.pdf")
os.makedirs(EQ_DIR, exist_ok=True)

# Métricas compartidas con la presentación y el póster
import json  # noqa: E402
MC = json.load(open(os.path.join(RAIZ, "docs", "poster", "_fig", "metricas.json")))["mc"]
SUB = json.load(open(os.path.join(FIG, "subportadoras.json")))


def dec(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")

# ---------------------------------------------------------------- fuentes
TTF = os.path.join(matplotlib.get_data_path(), "fonts", "ttf")
pdfmetrics.registerFont(TTFont("DV", os.path.join(TTF, "DejaVuSans.ttf")))
pdfmetrics.registerFont(TTFont("DV-B", os.path.join(TTF, "DejaVuSans-Bold.ttf")))
pdfmetrics.registerFont(TTFont("DV-I", os.path.join(TTF, "DejaVuSans-Oblique.ttf")))
pdfmetrics.registerFont(TTFont("DV-BI", os.path.join(TTF, "DejaVuSans-BoldOblique.ttf")))
pdfmetrics.registerFont(TTFont("DVM", os.path.join(TTF, "DejaVuSansMono.ttf")))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-BI")

AZUL = colors.HexColor("#1f3a5f")
S = {
    "body": ParagraphStyle("body", fontName="DV", fontSize=9.6, leading=14,
                           alignment=TA_JUSTIFY, spaceAfter=6),
    "h1": ParagraphStyle("h1", fontName="DV-B", fontSize=14, leading=18,
                         textColor=AZUL, spaceBefore=12, spaceAfter=8, keepWithNext=1),
    "h2": ParagraphStyle("h2", fontName="DV-B", fontSize=11, leading=15,
                         textColor=AZUL, spaceBefore=8, spaceAfter=4, keepWithNext=1),
    "left": ParagraphStyle("left", fontName="DV", fontSize=9.6, leading=14, spaceAfter=6),
    "cap": ParagraphStyle("cap", fontName="DV-I", fontSize=8.3, leading=11,
                          alignment=TA_CENTER, textColor=colors.HexColor("#444444"),
                          spaceBefore=2, spaceAfter=10),
    "code": ParagraphStyle("code", fontName="DVM", fontSize=7.8, leading=10.5,
                           backColor=colors.HexColor("#f3f3f3"), borderPadding=5,
                           spaceBefore=4, spaceAfter=10),
    "cell": ParagraphStyle("cell", fontName="DV", fontSize=8.3, leading=11),
    "cellb": ParagraphStyle("cellb", fontName="DV-B", fontSize=8.3, leading=11,
                            textColor=colors.white),
    "ref": ParagraphStyle("ref", fontName="DV", fontSize=8.6, leading=12,
                          leftIndent=18, firstLineIndent=-18, spaceAfter=4),
    "tit": ParagraphStyle("tit", fontName="DV-B", fontSize=21, leading=28,
                          alignment=TA_CENTER, textColor=AZUL),
    "sub": ParagraphStyle("sub", fontName="DV", fontSize=13, leading=18,
                          alignment=TA_CENTER, textColor=colors.HexColor("#555555")),
    "port": ParagraphStyle("port", fontName="DV", fontSize=11, leading=17,
                           alignment=TA_CENTER),
}

story = []
pendiente = []  # títulos que deben ir en la misma página que lo siguiente
n_fig = [0]
n_tab = [0]
n_eq = [0]


def add(flow):
    """Añade un bloque; si hay títulos pendientes, los une a él."""
    global pendiente
    if pendiente:
        story.append(KeepTogether(pendiente + [flow]))
        pendiente = []
    else:
        story.append(flow)


def P(txt, st="body"):
    add(Paragraph(txt, S[st]))


def H1(txt):
    pendiente.append(Paragraph(txt, S["h1"]))


def H2(txt):
    pendiente.append(Paragraph(txt, S["h2"]))


def CODE(txt):
    txt = (txt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
           .replace(" ", "&nbsp;").replace("\n", "<br/>"))
    add(Paragraph(txt, S["code"]))


def FIGURA(nombre, ancho_cm, pie):
    n_fig[0] += 1
    ruta = os.path.join(FIG, nombre) if not os.path.isabs(nombre) else nombre
    img = Image(ruta)
    k = ancho_cm * cm / img.imageWidth
    img.drawWidth, img.drawHeight = img.imageWidth * k, img.imageHeight * k
    add(KeepTogether([img, Paragraph(f"Figura {n_fig[0]}. {pie}", S["cap"])]))
    return n_fig[0]


def TABLA(filas, anchos_cm, pie):
    n_tab[0] += 1
    data = [[Paragraph(str(c), S["cellb"] if i == 0 else S["cell"]) for c in f]
            for i, f in enumerate(filas)]
    t = Table(data, colWidths=[a * cm for a in anchos_cm], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f7")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b0b8c4")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    add(KeepTogether([Paragraph(f"Tabla {n_tab[0]}. {pie}", S["cap"]), t,
                      Spacer(1, 8)]))
    return n_tab[0]


def EQ(latex, size=12, numerar=True):
    """Renderiza una ecuación con mathtext y la añade (numerada por defecto)."""
    if numerar:
        n_eq[0] += 1
    h = hashlib.md5(f"{latex}{size}".encode()).hexdigest()[:10]
    ruta = os.path.join(EQ_DIR, f"eq_{h}.png")
    if not os.path.exists(ruta):
        fig = plt.figure(figsize=(0.01, 0.01))
        fig.text(0, 0, f"${latex}$", fontsize=size)
        fig.savefig(ruta, dpi=300, bbox_inches="tight", pad_inches=0.03,
                    transparent=True)
        plt.close(fig)
    img = Image(ruta)
    k = 72 / 300
    img.drawWidth, img.drawHeight = img.imageWidth * k, img.imageHeight * k
    num = Paragraph(f"({n_eq[0]})" if numerar else "", ParagraphStyle("n", parent=S["body"],
                                                   alignment=2))
    t = Table([["", img, num]], colWidths=[1.5 * cm, 13 * cm, 1.5 * cm])
    t.setStyle(TableStyle([("ALIGN", (1, 0), (1, 0), "CENTER"),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 1),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    add(t)
    return n_eq[0]


# =================================================================== 1. PORTADA
story += [Spacer(1, 3.5 * cm), Paragraph(DATOS["titulo"], S["tit"]), Spacer(1, 0.6 * cm),
          Paragraph(DATOS["subtitulo"], S["sub"]), Spacer(1, 3.5 * cm)]
for k, v in (("Autor", "autor"), ("Docente", "profesor"), ("Asignatura", "asignatura"),
             ("Institución", "institucion"), ("Fecha", "fecha")):
    P(f"<b>{k}:</b> {DATOS[v]}", "port")
story += [Spacer(1, 2.5 * cm)]
P(f"Código fuente: <font color='#1f3a5f'>{DATOS['repo']}</font>", "port")
story.append(PageBreak())

# =================================================================== ÍNDICE
H1("Contenido")
P("1. Introducción y contexto<br/>"
  "2. Planteamiento del problema<br/>"
  "3. Objetivos<br/>"
  "4. Marco teórico y antecedentes<br/>"
  "5. Metodología y desarrollo<br/>"
  "6. Resultados<br/>"
  "7. Análisis y discusión<br/>"
  "8. Conclusiones y recomendaciones<br/>"
  "9. Agradecimientos y contacto<br/>"
  "10. Bibliografía", "left")

# =================================================================== 2. INTRODUCCIÓN
H1("1. Introducción y contexto")
P("Para demodular una trama Wi-Fi, el receptor estima cómo el canal ha distorsionado la "
  "señal. Esa estimación se llama <i>Channel State Information</i> (CSI) y depende de "
  "todos los caminos por los que viaja la onda, incluidos los que rebotan en las personas. "
  "Cuando alguien se mueve o respira, la CSI cambia de forma medible. Esto permite detectar "
  "presencia y estimar la respiración sin cámaras y sin sensores en contacto con el "
  "cuerpo [3, 4].")
P("El tema es actual por tres razones. Primero, los routers y dispositivos Wi-Fi ya están "
  "instalados en casi todos los edificios, así que el sensado puede reutilizar una "
  "infraestructura existente. Segundo, el IEEE publicó en 2025 la enmienda 802.11bf, que "
  "define el sensado WLAN dentro del propio estándar Wi-Fi [8]. Tercero, hay aplicaciones "
  "donde una cámara no es aceptable por privacidad, como la detección de presencia en "
  "domótica o la vigilancia del sueño y de personas mayores.")
P("En este proyecto se construyó un sistema de este tipo con dos microcontroladores "
  "ESP32-S3-N16R8, programados con ESP-IDF, y un programa en Python que procesa la señal "
  "en tiempo real.")

# =================================================================== 3. PROBLEMA
H1("2. Planteamiento del problema")
P("Los trabajos de referencia en sensado con CSI usan tarjetas de red de PC con varias "
  "antenas y herramientas de captura específicas [6]. Ese equipo es más caro y menos "
  "accesible que un microcontrolador. El ESP32-S3 sí entrega CSI, pero con limitaciones: "
  "una sola antena, valores cuantizados a 8 bits, relojes de TX y RX sin sincronizar y "
  "una conexión al PC por puerto serie.")
P("Además, por defecto ESP-NOW (el protocolo de Espressif para enviar tramas sin punto de "
  "acceso) transmite a 1 Mbps en 802.11b, que no es OFDM y no produce CSI útil.")
P("La pregunta que guía el proyecto es: <b>¿se puede, con dos ESP32-S3 de una antena, "
  "detectar en tiempo real la presencia y el movimiento de una persona y estimar su "
  "frecuencia respiratoria y su pulso a partir de la amplitud de la CSI?</b>")

# =================================================================== 4. OBJETIVOS
H1("3. Objetivos")
H2("3.1 Objetivo general")
P("Desarrollar un sistema con dos ESP32-S3 (transmisor y receptor) y un programa en PC que, "
  "a partir de la amplitud de la CSI de Wi-Fi, detecte en tiempo real la presencia y el "
  "movimiento de una persona y estime su frecuencia respiratoria y cardiaca.")
H2("3.2 Objetivos específicos")
TABLA([["#", "Objetivo específico", "Indicador medible"],
       ["OE1", "Programar el TX para emitir tramas OFDM y el RX para capturar su CSI y "
        "enviarla al PC.", "100 tramas/s con 52 subportadoras útiles por trama."],
       ["OE2", "Representar la CSI en tiempo real como una textura 2D "
        "(subportadora × tiempo).", "52 subportadoras × 15 s, refresco de 2 Hz."],
       ["OE3", "Clasificar automáticamente el entorno en VACÍO, PERSONA QUIETA o "
        "MOVIMIENTO.", "Una decisión cada 0,1 s; detectar movimientos de 0,6 s "
        "independientemente del refresco de la pantalla."],
       ["OE4", "Estimar la frecuencia respiratoria y evaluar si se puede estimar el "
        "pulso.", "Error menor que la resolución espectral (≈ 2 rpm) con señal de "
        "referencia conocida."]],
      [1.2, 8, 6.6], "Objetivos específicos e indicadores.")

# =================================================================== 5. MARCO TEÓRICO
H1("4. Marco teórico y antecedentes")
H2("4.1 OFDM y CSI")
P("En 802.11n a 2,4 GHz con 20 MHz de ancho de banda, el canal se divide en 64 "
  "subportadoras separadas Δf = 312,5 kHz (OFDM) [7]. Al comienzo de cada trama se "
  "transmite una secuencia conocida, el <i>Legacy Long Training Field</i> (L-LTF), con "
  "símbolos X<sub>k</sub>. El chip del receptor compara lo recibido con lo esperado:")
EQ(r"Y_k = H_k\,X_k + N_k \quad\Rightarrow\quad \hat{H}_k = Y_k / X_k")
P("La CSI es el vector Ĥ<sub>k</sub>: describe cómo el camino entre TX y RX ha atenuado y "
  "desfasado cada subportadora, independientemente de los datos enviados. El ESP32 entrega "
  "por trama 64 pares de enteros de 8 bits (parte imaginaria, parte real) en el orden de "
  "subportadoras 0…31, −32…−1 [1]. De esas 64 posiciones solo 52 llevan señal:")
TABLA([["Subportadoras k", "Posición en el búfer del ESP32", "Uso"],
       ["+1 … +26", "1 … 26", "se usan (26)"],
       ["−26 … −1", "38 … 63", "se usan (26)"],
       ["0 (DC, centro del canal)", "0", "descartada: no lleva señal"],
       ["+27 … +31 y −32 … −27 (guardas)", "27 … 37", "descartadas: no llevan señal"]],
      [5.2, 5.4, 5.2], "Subportadoras del L-LTF en 20 MHz. En el código: "
      "VALID_SC = np.r_[1:27, 38:64].")
P("Las 52 útiles cubren 52 × 312,5 kHz ≈ 16,25 MHz alrededor de 2462 MHz. Para cada una se "
  "calcula la amplitud:")
EQ(r"A_k = |\hat{H}_k| = \sqrt{R_k^2 + I_k^2}")
P("Solo se usa la amplitud. La fase medida incluye desfases que cambian en cada trama "
  "porque los relojes del TX y del RX no están sincronizados. Los valores de A<sub>k</sub> "
  "no tienen unidades físicas (dependen de la potencia del TX y del control automático de "
  "ganancia del RX), por lo que todo el análisis trabaja con variaciones relativas.")

H2("4.2 Efecto del cuerpo sobre la amplitud")
P("La señal llega por varios caminos. Separando los estáticos (paredes, muebles, camino "
  "directo) del que se refleja en el tórax, de longitud d(t):")
EQ(r"H_k(t) = H_{s,k} + a_d\, e^{-j 2\pi d(t)/\lambda}")
P("En el canal 11 (2462 MHz), λ = 12,19 cm. Si el tórax se desplaza x(t), el camino "
  "reflejado cambia unos 2x(t) (ida y vuelta). Como el término reflejado es mucho más "
  "débil que el estático, la amplitud queda aproximadamente:")
EQ(r"A_k(t) \approx |H_{s,k}| + |a_d|\cos\left(\theta_{k0} + \dfrac{4\pi\, x(t)}{\lambda}\right)")
P("De esta expresión salen las tres ideas que guían el procesado:")
P("<b>a) Cada subportadora responde distinto.</b> El ángulo inicial θ<sub>k0</sub> es "
  "diferente en cada subportadora, así que unas ven la respiración con más fuerza que otras "
  "y algunas en contrafase. Por eso se combinan las 52 con PCA (sección 5.10) en lugar de "
  "usar una sola o su media.")
P("<b>b) La respiración produce varios picos, no uno.</b> En el espectro de A<sub>k</sub>(t) "
  "la respiración aparece en su frecuencia f<sub>b</sub> (la fundamental) y también en sus "
  "múltiplos 2f<sub>b</sub>, 3f<sub>b</sub>, 4f<sub>b</sub>… (armónicos). Hay dos causas: "
  "(1) el coseno de la ecuación (4) es no lineal, así que aunque x(t) fuera senoidal la "
  "amplitud no lo es; (2) la respiración real no es senoidal: la inspiración suele ser más "
  "corta que la espiración. Con 15 rpm (0,25 Hz) los múltiplos caen en:")
TABLA([["Múltiplo", "1×", "2×", "3×", "4×", "5×", "6×", "7×", "8×"],
       ["Hz", "0,25", "0,50", "0,75", "1,00", "1,25", "1,50", "1,75", "2,00"],
       ["por minuto", "15", "30", "45", "60", "75", "90", "105", "120"]],
      [2.6] + [1.65] * 8, "Picos que genera una respiración de 15 rpm: del 4× al 8× caen dentro de la banda del pulso (0,8–2,0 Hz = 48–120 lpm).")
P("Del 4× en adelante, los picos de la respiración están dentro de la banda donde se busca "
  "el pulso y se confundirían con un latido de 60, 75, 90… lpm. Por eso, para medir el "
  "pulso se suprime todo lo que genera la respiración (sección 5.12).")
P("<b>c) El latido es muy débil.</b> La variación del ángulo es β = 4πD/λ. Para β pequeño, "
  "la componente fundamental es proporcional a β, es decir, al desplazamiento D:")
TABLA([["Fenómeno", "D", "β = 4πD/λ (rad)"],
       ["Respiración", "≈ 5 mm", "0,516"],
       ["Latido", "≈ 0,2 mm", "0,021"]],
      [4, 3, 5], "Variación del ángulo del camino reflejado (canal 11).")
P("La señal del latido es unas 24 veces menor en amplitud que la de la respiración "
  "(unos 28 dB menos en potencia). Esto explica por qué la estimación del pulso es "
  "experimental.")

H2("4.3 Antecedentes")
P("Halperin et al. publicaron en 2011 una herramienta para obtener CSI de tarjetas Intel "
  "5300, que hizo posible gran parte de la investigación posterior [6]. Liu et al. "
  "siguieron la respiración y el ritmo cardiaco durante el sueño con equipos Wi-Fi "
  "comerciales [4], y Wang et al. estudiaron cómo la posición y la orientación de la "
  "persona afectan la detección de la respiración [3]. Wang, Yang y Mao usaron además la "
  "fase de la CSI, previa corrección de los desfases [5]. Espressif documenta la captura "
  "de CSI en el ESP32 y publica ejemplos en su repositorio ESP-CSI [1, 2]. Este proyecto "
  "adapta esas ideas al ESP32-S3 usando solo la amplitud.")

# =================================================================== 6. METODOLOGÍA
H1("5. Metodología y desarrollo")
H2("5.1 Materiales y herramientas")
TABLA([["Tipo", "Elemento", "Uso"],
       ["Hardware", "2 × ESP32-S3-N16R8", "Una placa como TX y otra como RX"],
       ["Hardware", "Cable USB y PC con Linux", "Alimentación, programación y lectura "
        "del RX"],
       ["Firmware", "ESP-IDF en Visual Studio Code", "Compilar y grabar el TX y el RX "
        "(lenguaje C)"],
       ["Software", "Python 3 con NumPy, SciPy, Matplotlib y pySerial [9, 10]",
        "Lectura del puerto serie, procesado y visualización"],
       ["Control", "Git y GitHub", "Versionado del código y la documentación"]],
      [2.4, 6.4, 7], "Materiales y herramientas.")

H2("5.2 Fases del desarrollo")
TABLA([["Fase", "Actividad", "Resultado"],
       ["1", "Estudio de OFDM, CSI y del API de CSI del ESP32", "Elección de ESP-NOW "
        "a HT20 MCS0 y captura solo del L-LTF"],
       ["2", "Firmware del transmisor", "100 tramas/s en el canal 11"],
       ["3", "Firmware del receptor", "Línea CSI_DATA por cada trama del TX"],
       ["4", "Programa del PC y generador de señal sintética", "Procesado verificable "
        "con valores conocidos"],
       ["5", "Pruebas con las dos placas", "Detección de presencia y movimiento"],
       ["6", "Corrección de la pérdida de movimientos en la interfaz", "Detección en "
        "un hilo propio a 10 Hz"],
       ["7", "Documentación", "Repositorio, informe y presentación"]],
      [1.2, 7.8, 6.8], "Fases seguidas.")

H2("5.3 Arquitectura")
CODE("  ┌──────────┐  ESP-NOW, 100 tramas/s   ┌──────────┐  USB serie  ┌────────────────┐\n"
     "  │ ESP32-S3 │ ))))  HT20 MCS0  )))) ── │ ESP32-S3 │ ──────────► │ PC: Python     │\n"
     "  │    TX    │      canal 11 2,4 GHz    │    RX    │ CSI_DATA,...│ csi_viewer.py  │\n"
     "  └──────────┘          ▲               └──────────┘             └────────────────┘\n"
     "                        │ persona entre las placas (1–3 m)")
P("Las placas se colocan a 1–3 m, a la altura del tórax, con línea de visión directa. La "
  "persona se sitúa entre ellas, que es donde su cuerpo más altera el camino de la señal. "
  "El TX solo necesita alimentación; el RX va conectado al PC.")

H2("5.4 Firmware del transmisor")
P("El TX inicializa la radio en modo estación sin asociarse a ningún punto de acceso, en el "
  "canal 11, con 20 MHz de ancho de banda y sin ahorro de energía, que dormiría la radio y "
  "volvería irregular la cadencia. Fija su MAC a 1a:00:00:00:00:01 para que el RX pueda "
  "filtrar sus tramas, y envía en difusión un paquete de 8 bytes cada 10 ms con "
  "vTaskDelayUntil, que mantiene el periodo sin acumular deriva. La tasa HT20 MCS0 se "
  "fuerza con esp_now_set_peer_rate_config [1].")

H2("5.5 Firmware del receptor")
P("El RX configura la radio igual que el TX, se pone a escuchar todas las tramas Wi-Fi del canal, aunque no vayan dirigidas a él (lo que se llama «modo promiscuo»), y habilita la "
  "captura de CSI solo del L-LTF (64 subportadoras × 2 bytes = 128 bytes por trama) [1, 2]. "
  "La función de retrollamada descarta las tramas de otras MAC, copia los datos a una cola "
  "de 64 posiciones y retorna. Una tarea aparte vacía la cola y escribe una línea por "
  "trama:")
CODE("CSI_DATA,<n>,<rssi>,<rate>,<sig_mode>,<mcs>,<cwb>,<ruido>,<t_us>,<seq>,<len>,[I0 R0 I1 R1 ...]")
P("Cada línea ocupa unos 600 bytes; a 100 tramas/s son unos 60 kB/s. La conversión de enteros a texto usa una función propia "
  "porque 128 llamadas a printf por línea saturan la CPU.")

H2("5.6 Programa del PC")
P("El programa csi_viewer.py se organiza en tres hilos para que la detección no dependa "
  "del refresco de la pantalla:")
TABLA([["Hilo", "Función", "Frecuencia"],
       ["Lector", "Lee el puerto serie, calcula A<sub>k</sub> y lo guarda en un buffer "
        "circular de 40 s", "100 tramas/s"],
       ["Procesador", "Rápido: índice de movimiento y estado. Lento: índice respiratorio, "
        "respiración y pulso", "10 Hz / 1 Hz"],
       ["Interfaz", "Solo dibuja los resultados", "2 Hz"]],
      [2.6, 9.8, 3.4], "Hilos del programa del PC.")
P("Cada cambio de estado se imprime en la terminal con la hora y, opcionalmente, se "
  "registran índice y estado cada 0,1 s en un CSV. La cadena de procesado completa es:")
TABLA([["Paso", "Entrada", "Salida"],
       ["Remuestreo (5.7)", "tramas irregulares × 52", "N × 52 a 50 Hz"],
       ["Índice de movimiento (5.8)", "últimos 3 s (150 × 52)", "M (un número)"],
       ["Índice respiratorio (5.8)", "últimos 12 s (600 × 52)", "B (un número)"],
       ["Calibración y z-score (5.9)", "M, B", "z<sub>mov</sub>, z<sub>resp</sub>"],
       ["Estados (5.9)", "z<sub>mov</sub>, z<sub>resp</sub>", "VACÍO / QUIETA / MOVIMIENTO"],
       ["PCA (5.10)", "últimos 30 s filtrados (1500 × 52)", "una curva de 1500 puntos"],
       ["Espectro (5.11)", "curva de 1500 puntos", "rpm, lpm y calidad q"]],
      [4.6, 5.8, 5.4], "Cadena de procesado.")

H2("5.7 Remuestreo y filtros")
P("Las tramas no llegan exactamente cada 10 ms (pérdidas y variación del retardo). Los "
  "filtros y la FFT requieren muestras equiespaciadas, así que cada subportadora se "
  "interpola linealmente sobre una rejilla de f<sub>s</sub> = 50 Hz:")
EQ(r"A(t_g) = A_i + (A_{i+1} - A_i)\,\dfrac{t_g - t_i}{t_{i+1} - t_i}")
P("La frecuencia de Nyquist resultante, 25 Hz, supera con margen la componente más rápida "
  "de interés (2 Hz). La marca de tiempo del ESP32 es un entero de 32 bits en µs que se "
  "desborda cada ~71 min; se corrige sumando 2³² cuando el tiempo retrocede más de 2³¹ µs.")
P("Se usan filtros Butterworth, cuya respuesta en magnitud es:")
EQ(r"|H(f)|^2 = \dfrac{1}{1 + (f/f_c)^{2N}}")
P("Se implementan como secciones de segundo orden (SOS), necesarias por estabilidad "
  "numérica: el corte de 0,1 Hz con f<sub>s</sub> = 50 Hz equivale a una frecuencia "
  "normalizada de 0,004. El filtro del movimiento es causal (sosfilt), válido en tiempo "
  "real; los de signos vitales se aplican hacia delante y hacia atrás (sosfiltfilt), con "
  "fase cero. Antes de los filtros paso banda se resta la tendencia lineal ajustada por "
  "mínimos cuadrados (detrend).")
TABLA([["Uso", "Tipo", "Banda", "Orden", "Aplicación"],
       ["Movimiento", "paso alto", "> 2 Hz", "3", "causal"],
       ["Índice respiratorio", "paso banda", "0,1–0,6 Hz", "2", "ida y vuelta"],
       ["Respiración", "paso banda", "0,1–0,5 Hz", "3", "ida y vuelta"],
       ["Pulso", "paso banda", "0,8–2,0 Hz", "3", "ida y vuelta"]],
      [3.6, 2.6, 2.8, 1.6, 3.2], "Filtros usados.")
FIGURA("fig2_filtros.png", 13, "Respuesta en magnitud de los filtros usados "
       "(los de ida y vuelta se muestran como |H(f)|²).")

H2("5.8 Índices de movimiento y de respiración")
P("Cada 0,1 s se toman los últimos 3 s y, por subportadora, se aplica primero una "
  "mediana de 3 muestras, que elimina errores de una sola trama sin borrar cambios que "
  "duran varias muestras:")
EQ(r"\tilde{a}_k[n] = \mathrm{med}\left(a_k[n-1],\, a_k[n],\, a_k[n+1]\right)")
P("Después se aplica el paso alto de 2 Hz, que elimina la respiración y las derivas "
  "lentas, y se descartan los 2 primeros segundos mientras el filtro se estabiliza. Sobre "
  "el último segundo (n = 50 muestras) se calcula el coeficiente de variación de cada "
  "subportadora y se promedia:")
EQ(r"M = \dfrac{1}{52}\sum_{k} \dfrac{\sigma(h_k)}{\mu(\tilde{a}_k)}")
P("Dividir por la media hace el índice independiente de la potencia de cada subportadora. "
  "Como las ventanas de 1 s se evalúan cada 0,1 s, se solapan un 90 % y ningún instante "
  "queda sin analizar.")
P("El índice respiratorio B se calcula cada 1 s con la misma fórmula, pero sobre los "
  "últimos 12 s, sin mediana y con el paso banda de 0,1–0,6 Hz en lugar del paso alto. "
  "Mide cuánta energía hay en el ritmo de la respiración.")

H2("5.9 Calibración, z-score y estados")
P("Durante los primeros 10 s, con la sala vacía, se acumulan valores de M y se estima su "
  "nivel normal con la mediana y la MAD (desviación absoluta mediana), que no se ven "
  "afectadas por valores aislados:")
EQ(r"\mu_0 = \mathrm{med}(M_i), \qquad "
   r"\sigma_0 = 1.4826\cdot\mathrm{med}(|M_i - \mu_0|) + 0.05\,\mu_0")
P("El factor 1,4826 hace que la MAD equivalga a la desviación típica si los datos son "
  "gaussianos. El término 0,05·μ<sub>0</sub> evita que σ<sub>0</sub> sea casi nula en una "
  "sala muy estable. Con B se calculan del mismo modo μ<sub>B</sub> y σ<sub>B</sub>. Cada "
  "medida posterior se convierte en un z-score, un único número para las 52 "
  "subportadoras:")
EQ(r"z_{\mathrm{mov}} = \dfrac{M - \mu_0}{\sigma_0}, \qquad "
   r"z_{\mathrm{resp}} = \dfrac{B - \mu_B}{\sigma_B}")
TABLA([["Estado", "Condición", "Persistencia"],
       ["CALIBRANDO", "aún no hay referencia", "hasta terminar la calibración"],
       ["MOVIMIENTO", "z<sub>mov</sub> > 15", "2 s tras el último disparo"],
       ["PERSONA QUIETA", "z<sub>mov</sub> > 4 o z<sub>resp</sub> > 4", "5 s"],
       ["VACÍO", "ninguna de las anteriores", "—"]],
      [3.5, 6.5, 5.8], "Reglas de decisión, evaluadas en este orden cada 0,1 s.")
P("La persistencia evita que el estado oscile durante las pausas naturales de la "
  "respiración o del movimiento. Por el término 0,05·μ<sub>0</sub>, el umbral "
  "z<sub>mov</sub> > 15 exige que M supere al menos 1,75·μ<sub>0</sub>. Los umbrales son "
  "empíricos y configurables (--k-motion, --k-presence, --calib).")

H2("5.10 Combinación de subportadoras con PCA")
P("Para los signos vitales se toman los últimos 30 s (N = 1500 muestras), se recortan los "
  "valores extremos de cada subportadora con un filtro de Hampel:")
EQ(r"a_k \leftarrow \mathrm{clip}\left(a_k,\; \mathrm{med}_k - 3\cdot 1.4826\cdot "
   r"\mathrm{MAD}_k,\; \mathrm{med}_k + 3\cdot 1.4826\cdot \mathrm{MAD}_k\right)")
P("y se filtran en la banda correspondiente. Sea X la matriz resultante, de N × 52, con "
  "cada columna centrada en cero. Se busca una combinación y = Xw de las 52 subportadoras. "
  "La primera componente principal es la combinación con pesos de norma unidad "
  "(‖w‖ = 1) que tiene la mayor varianza, y se obtiene como el autovector de la matriz "
  "C = XᵀX (52 × 52) con mayor autovalor:")
EQ(r"C = X^{T}X, \qquad C\,w = \lambda_{\max}\, w, \qquad y = X\,w")
P("La respiración está presente en todas las subportadoras a la vez y el ruido no, así que "
  "la dirección de máxima varianza es la que alinea la respiración. Los pesos obtenidos "
  "pueden ser negativos, lo que da la vuelta a las subportadoras en contrafase "
  "(sección 4.2a); una media simple las sumaría con signo opuesto y se cancelarían. En "
  "el código el cálculo se hace con numpy.linalg.eigh sobre la matriz 52 × 52.")

H2("5.11 Estimación de la frecuencia")
P("Sobre la curva y se calcula el espectro de potencia con ventana de Hann y FFT de "
  "8192 puntos (rellenando con ceros):")
EQ(r"P(f) = \left|\sum_{n=0}^{N-1} y[n]\,w[n]\,e^{-j2\pi f n/f_s}\right|^2, "
   r"\qquad w[n] = \dfrac{1}{2}\left(1-\cos\dfrac{2\pi n}{N-1}\right)")
P("La ventana de Hann reduce la fuga espectral (lóbulos laterales de −31 dB frente a "
  "−13 dB sin ventana), que de otro modo llevaría energía de la respiración a la banda "
  "del pulso. La frecuencia estimada es la del máximo de P(f) en la banda, y se pasa a "
  "minutos multiplicando por 60:")
EQ(r"f^{*} = \arg\max_{f \in [f_1,\, f_2]} P(f), \qquad \mathrm{rpm} = 60\, f^{*}")
P("Con T = 30 s la resolución en frecuencia es del orden de 1/T = 0,033 Hz (2 rpm). El "
  "relleno con ceros da un punto cada 0,0061 Hz, lo que permite localizar mejor la cima "
  "del pico pero no aumenta esa resolución.")
P("<b>Calidad.</b> Se mide qué parte de la energía de la banda está en el pico "
  "(5 puntos alrededor de f*):")
EQ(r"q = \dfrac{\sum_{|i - i^*| \leq 2} P(f_i)}{\sum_{f_i \in \mathrm{banda}} P(f_i)}")
P("Un tono puro da q = 0,56. Se aceptan medidas con q > 0,25 (respiración) y q > 0,12 "
  "(pulso), y solo si no hay movimiento.")
P("<b>Valor mostrado.</b> Es la mediana de las últimas 7 medidas aceptadas, una por "
  "segundo.")

H2("5.12 Supresión de la respiración para medir el pulso")
P("<b>Para evaluar el pulso se suprime expresamente todo lo que genera la respiración.</b> "
  "Se hace en tres pasos, en cada ciclo de 1 s:")
P("1. <b>Se mide primero la respiración</b> f<sub>b</sub> en su banda (0,1–0,5 Hz), con el "
  "método de la sección 5.11.<br/>"
  "2. <b>Se quita la fundamental:</b> el filtro paso banda del pulso (0,8–2,0 Hz) elimina "
  "f<sub>b</sub>, sus primeros múltiplos (2× y 3×, por debajo de 0,8 Hz) y las derivas "
  "lentas.<br/>"
  "3. <b>Se borran los múltiplos que quedan dentro de la banda:</b> al buscar el máximo de "
  "P(f) se ignoran las frecuencias que cumplen |f − k·f<sub>b</sub>| < 0,06 Hz "
  "(±3,6 lpm) para k = 2…8. Con 15 rpm esto deja fuera el 46 % de la banda del pulso.", "left")
P("El pulso es el pico más alto de lo que queda, y solo se acepta si su calidad es "
  "q > 0,12 y no hay movimiento. La Figura 2 muestra el efecto con el modelo físico de la "
  "sección 4.2: sin el paso 3, el pico más alto de la banda sería el eco 4× de la "
  "respiración (60 lpm) y no el latido (66 lpm).")
FIGURA("fig5_armonicos.png", 12.5, "Arriba: espectro de la amplitud de una subportadora con "
       "respiración de 15 rpm (inspiración 40 % del ciclo, D = 5 mm) y latido de 66 lpm "
       "(0,1 mm), según el modelo de la sección 4.2. Abajo: el mismo espectro tras el paso "
       "banda y el borrado de los múltiplos (gris). Ilustración con el modelo, no medida.")
P("El coste de esta supresión es que, si el pulso real cae a menos de 0,06 Hz de un "
  "múltiplo, también se borra y el visor elige otro pico. La sección 6.2 mide cuánto "
  "ocurre.")

H2("5.13 Qué subportadoras se usan en cada cálculo")
TABLA([["Cálculo", "Subportadoras", "Cómo se combinan"],
       ["Movimiento (M)", "las 52 (k = ±1…±26)", "promedio con el mismo peso del "
        "coeficiente de variación de cada una (ecuación de M)"],
       ["Respiración", "las 52", "PCA en la banda 0,1–0,5 Hz: cada subportadora recibe un "
        "peso w<sub>k</sub> según cuánto ve la respiración"],
       ["Pulso", "las 52", "PCA en la banda 0,8–2,0 Hz, con sus propios pesos"]],
      [3, 4, 8.8], "Uso de las subportadoras.")
P("El código no elige subportadoras a mano. Cuáles aportan más depende de la geometría de "
  "la sala: el término θ<sub>k0</sub> de la ecuación (4) cambia con la frecuencia de cada "
  "subportadora y con la longitud de los caminos, así que cambia si se mueve una placa. "
  "Por eso la PCA calcula los pesos en cada ventana. Como las 52 están muy juntas "
  "(16,25 MHz en total), subportadoras vecinas se comportan parecido y la sensibilidad "
  "cambia por zonas, no de una a otra. La sección 6.5 muestra qué zonas respondieron más "
  "en la captura real.")

# =================================================================== 7. RESULTADOS
H1("6. Resultados")
H2("6.1 Detección de estados con señal sintética")
P("Para comprobar el procesado con valores conocidos, el visor incluye un generador "
  "sintético (opción --simulate): 52 subportadoras con nivel base aleatorio, ruido "
  "gaussiano (σ = 0,15), respiración de 0,25 Hz (15 rpm) y latido de 1,2 Hz (72 lpm) con "
  "ganancias distintas por subportadora, y ráfagas de ruido (σ = 2,5) como movimiento. El "
  "guion fue: 0–30 s vacío, persona quieta desde 30 s, movimiento corto (0,6 s) en 45 s y "
  "largo entre 60 y 67 s. La interfaz se forzó a 0,6 fotogramas por segundo para comprobar "
  "que la detección no depende de ella.")
TABLA([["Magnitud", "Valor real", "Resultado"],
       ["Paso a PERSONA QUIETA", "30 s", "detectado al aparecer la respiración"],
       ["Movimiento corto (0,6 s)", "45,0–45,6 s", "MOVIMIENTO 45,0–48,5 s*"],
       ["Movimiento largo", "60–67 s", "MOVIMIENTO 60,0–69,8 s*"],
       ["Registros de estado", "10 por segundo", "741 en ~76 s (sin huecos)"],
       ["Tramas recibidas", "100 /s", "100,0 /s"]],
      [4.6, 3.4, 7.8], "Detección de estados con señal sintética.")
P("* La duración incluye la ventana de 1 s del índice y los 2 s de persistencia.")

H2("6.2 Respiración y pulso: prueba de Monte Carlo")
P(f"Un solo caso puede salir bien por casualidad. Por eso se repitió la estimación "
  f"{MC['n']} veces con valores al azar (método de Monte Carlo). En cada caso se generaron "
  "30 s de las 52 subportadoras con el mismo modelo que el simulador del visor, con una "
  "respiración al azar entre 12 y 20 rpm, un pulso al azar entre 60 y 96 lpm, ganancias "
  "por subportadora y ruido al azar. Cada caso se procesó con las mismas funciones del "
  "visor (hampel, band_signal y dominant_freq, con la supresión de la sección 5.12).")
TABLA([["Métrica", "Resultado"],
       ["Respiración: error medio (máximo)", f"{dec(MC['resp_err_medio'], 2)} rpm "
        f"({dec(MC['resp_err_max'], 2)} rpm)"],
       ["Respiración con error ≤ 1 rpm", f"{MC['resp_ok1']:.0f} % de los casos"],
       ["Pulso con error ≤ 3 lpm", f"{MC['pulso_ok3']:.0f} % de los casos"],
       ["· pulso lejos de un múltiplo de la respiración", f"{MC['pulso_ok3_lejos']:.0f} %"],
       ["· pulso a menos de 0,06 Hz de un múltiplo", f"{MC['pulso_ok3_cerca']:.0f} % "
        f"({MC['frac_cerca']:.0f} % de los casos estaban así)"]],
      [9, 6.8], f"Resultados de la prueba de Monte Carlo ({MC['n']} casos).")
P("Todos los fallos del pulso ocurren cuando cae cerca de un múltiplo de la respiración: "
  "la supresión de la sección 5.12 borra también el pulso verdadero. En esta simulación "
  "el latido es 10 veces menor que la respiración, más favorable que la relación de 24 "
  "del modelo físico (sección 4.2c), y la respiración es senoidal, así que no genera "
  "múltiplos; los resultados del pulso son por tanto un límite optimista.")
FIGURA("fig4_espectro.png", 15, "Espectros de la señal respiratoria y cardiaca obtenidos "
       "con el código del visor (un caso simulado con 15 rpm y 66 lpm). En gris, los "
       "múltiplos de la respiración suprimidos al buscar el pulso.")

H2("6.3 Prototipo: interfaz en tiempo real")
FIGURA(os.path.join(RAIZ, "csi_rx", "tools", "preview_simulado.png"), 15.5,
       "Interfaz en tiempo real: textura 2D (arriba), franja de estados de 60 s, índice de "
       "movimiento con umbrales, panel de estado y señales de respiración y pulso.")

H2("6.4 Rendimiento")
P("Un ciclo completo de procesado tarda unos 20 ms, frente a los 100 ms disponibles entre "
  "dos decisiones. El cálculo de signos vitales tarda unos 4 ms (sección 7.2).")

H2("6.5 Prueba con el hardware")
P("Con las dos placas desplegadas, una medición de 15 s dio: el TX envió 99,9 tramas/s "
  "(según el número de secuencia 802.11), al PC llegaron 75,9 líneas/s y solo 9 de 1148 "
  "se perdieron en el puerto serie. El 24 % restante se pierde antes, casi seguro por "
  "radio (interferencias en el canal 11). El sistema detectó la presencia y el movimiento "
  "de una persona entre las placas, que también se apreciaban en la textura 2D.")
P(f"Para ver qué subportadoras responden más se analizó una captura real anterior "
  f"(datos/captura1_*.csv, {dec(SUB['duracion_s'], 0)} s, {dec(SUB['tramas_s'])} tramas/s "
  f"por una configuración serie previa). Se compararon {dec(SUB['quieta_s'], 0)} s con "
  f"una persona quieta y {SUB['n_mov']} movimientos frente a {dec(SUB['vacio_s'], 0)} s "
  "de sala vacía. Para cada subportadora se calculó cuántas veces aumenta su variación "
  "relativa (σ/μ) en la banda de la respiración y por encima de 2 Hz (Figura 5).")
FIGURA("fig6_subportadoras.png", 15, "Captura real. Arriba: amplitud media de cada "
       "subportadora. Centro: variación en la banda respiratoria con persona quieta / sala "
       "vacía. Abajo: variación por encima de 2 Hz con movimiento / sala vacía. La línea "
       "discontinua (1) significa «igual que la sala vacía».")
TABLA([["Zona", "Respiración (× sala vacía)", "Movimiento (× sala vacía)"],
       ["Exteriores |k| = 14…26", f"{dec(SUB['resp_ext'])}", f"{dec(SUB['mov_ext'])}"],
       ["Centrales |k| = 1…9", f"{dec(SUB['resp_cen'])}", f"{dec(SUB['mov_cen'])}"]],
      [5.6, 5.1, 5.1], "Respuesta media por zona de subportadoras en la captura real.")
P(f"En este montaje las subportadoras exteriores, sobre todo las de k positivo, fueron las "
  f"más útiles para la respiración (hasta {dec(SUB['resp_max'])} veces en k = "
  f"{SUB['resp_max_k']:+d}) y para el movimiento; las centrales (|k| ≤ 9) respondieron "
  "menos. Las exteriores no son las de más amplitud (k = +26 es la más débil), así que no "
  "basta con elegir las más fuertes. Este reparto es propio de esta posición de las placas. "
  "Para el pulso no hay referencia real con la que comparar; el modelo indica que deberían "
  "servir las mismas que para la respiración, porque ambos son desplazamientos del tórax. "
  "Todavía no se ha medido la respiración ni el pulso frente a una referencia (contando "
  "respiraciones o con un pulsioxímetro).")

# =================================================================== 8. ANÁLISIS
H1("7. Análisis y discusión")
H2("7.1 Interpretación de los resultados")
P(f"En la prueba de Monte Carlo la respiración tuvo un error medio de "
  f"{dec(MC['resp_err_medio'], 2)} rpm y nunca superó {dec(MC['resp_err_max'], 2)} rpm, "
  f"muy por debajo de la resolución espectral de 2 rpm (sección 5.11). El pulso acertó "
  f"(±3 lpm) en el {MC['pulso_ok3']:.0f} % de los casos; todos los fallos se deben a la "
  "supresión de los múltiplos de la respiración (sección 5.12). Esto "
  "confirma que el procesado (remuestreo, filtros, PCA y FFT) funciona cuando la señal "
  "sigue el modelo de la sección 4.2. No demuestra que funcione igual con una persona "
  "real, porque la señal sintética no reproduce todos los efectos del entorno.")
P("El movimiento de 0,6 s se detectó aunque la pantalla se refrescaba solo 0,6 veces por "
  "segundo, y se registraron 10 estados por segundo sin huecos. Por tanto, la decisión es "
  "independiente de la interfaz. En el hardware, la detección de presencia y movimiento "
  "concuerda con el modelo: el movimiento cambia mucho los caminos reflejados y produce "
  "variaciones grandes y fáciles de distinguir del nivel de la sala vacía.")
P("En la captura real, las subportadoras exteriores respondieron más que las centrales "
  "tanto a la respiración como al movimiento (sección 6.5). Como la PCA asigna los pesos "
  "sola, el sistema aprovecha esas diferencias sin configurarlas a mano, y se adapta si "
  "cambia el montaje.")
P("El pulso es el resultado menos fiable. El modelo predice una señal unas 24 veces menor "
  "que la respiratoria, el ESP32 cuantiza la CSI con 8 bits, y una respiración real deja "
  "múltiplos en la banda del pulso; en el hardware es probable que quede por debajo del "
  "ruido.")

H2("7.2 Dificultades encontradas y soluciones")
TABLA([["Dificultad", "Causa", "Solución"],
       ["CSI sin información útil", "ESP-NOW transmite por defecto a 1 Mbps en 802.11b, "
        "que no es OFDM", "Forzar HT20 MCS0 con esp_now_set_peer_rate_config"],
       ["Tramas ajenas en el RX", "El RX escucha todas las tramas Wi-Fi del canal, también las de routers y móviles cercanos",
        "MAC fija en el TX y filtro por MAC en el RX"],
       ["CPU del RX saturada", "128 llamadas a printf por línea", "Conversión propia de "
        "enteros a texto"],
       ["Se perdían movimientos cortos", "La detección se calculaba al dibujar, y la "
        "interfaz web (WebAgg) refresca de forma irregular", "Hilo de procesado propio a "
        "10 Hz, independiente de la interfaz"],
       ["El filtro de valores atípicos borraba el movimiento", "Hampel recortaba los "
        "picos, que son justamente el movimiento", "Mediana de 3 muestras en el índice "
        "de movimiento"],
       ["Procesado lento (150 ms)", "BLAS repartía matrices de 52 × 52 entre 8 hilos",
        "Limitar BLAS a 1 hilo y calcular la PCA con eigh de XᵀX: 4 ms"],
       ["Picos de la respiración en la banda del pulso", "No linealidad del coseno y "
        "respiración no senoidal (sección 4.2b)", "Suprimir la respiración: paso banda y "
        "borrado de k·f<sub>b</sub> (k = 2…8) al buscar el pulso (sección 5.12)"]],
      [4, 5.6, 6.2], "Dificultades y cómo se resolvieron.")

H2("7.3 Limitaciones")
P("• <b>Sin localización.</b> Un único enlace TX–RX indica si algo altera el canal, no "
  "dónde. Para localizar a una persona harían falta tres o más enlaces.<br/>"
  "• <b>Pulso.</b> El valor de pulso es experimental y no tiene validez médica.<br/>"
  "• <b>Una sola persona.</b> Con varias personas las respiraciones se mezclan.<br/>"
  "• <b>Calibración.</b> Mover una placa o un mueble cambia los caminos estáticos y obliga "
  "a recalibrar.<br/>"
  "• <b>Latencia.</b> La ventana de 30 s implica entre 15 y 30 s de retraso en los signos "
  "vitales.<br/>"
  "• <b>PCA con ruido alto.</b> Si la respiración es débil frente al ruido (persona lejos de "
  "la línea TX–RX), la dirección de máxima varianza puede corresponder al ruido.")

# =================================================================== 9. CONCLUSIONES
H1("8. Conclusiones y recomendaciones")
H2("8.1 Respuesta a los objetivos")
TABLA([["Objetivo", "Resultado", "Estado"],
       ["OE1. TX y RX de CSI", "TX: 99,9 tramas/s medidas; al PC llegan 75,9/s con 52 "
        "subportadoras (24 % perdido por radio)", "Cumplido"],
       ["OE2. Textura 2D", "52 subportadoras × 15 s, refresco de 2 Hz", "Cumplido"],
       ["OE3. Clasificación de estados", "Decisión cada 0,1 s; movimiento de 0,6 s "
        "detectado en simulación; presencia y movimiento detectados con el hardware",
        "Cumplido"],
       ["OE4. Respiración y pulso", f"Monte Carlo ({MC['n']} casos): respiración con "
        f"error medio de {dec(MC['resp_err_medio'], 2)} rpm; pulso ±3 lpm en el "
        f"{MC['pulso_ok3']:.0f} %. Sin validar con una persona real", "Parcial"]],
      [4, 9, 2.8], "Cumplimiento de los objetivos específicos.")
P("Respecto a la pregunta del planteamiento: con dos ESP32-S3 de una antena sí se pueden "
  "detectar en tiempo real la presencia y el movimiento de una persona usando solo la "
  "amplitud de la CSI. La estimación de la respiración funciona en simulación y queda por "
  "confirmar con el hardware. La del pulso es experimental, y el modelo físico explica por "
  "qué es difícil.")
H2("8.2 Recomendaciones y trabajo futuro")
P("• Validar la respiración contando respiraciones y el pulso con un pulsioxímetro, "
  "registrando ambos a la vez que la CSI (opciones --save y --log).<br/>"
  "• Incorporar la fase de la CSI tras corregir los desfases de reloj [5].<br/>"
  "• Reducir la latencia de la estimación con ventanas más cortas o solapadas.<br/>"
  "• Añadir más receptores para localizar a la persona.")

# =================================================================== 10. CIERRE
H1("9. Agradecimientos y contacto")
P(f"Agradezco al docente {DATOS['profesor']} su orientación durante el curso de "
  f"{DATOS['asignatura']}.")
P(f"<b>Autor:</b> {DATOS['autor']}<br/>"
  f"<b>Contacto:</b> {DATOS['contacto']}<br/>"
  f"<b>Repositorio:</b> {DATOS['repo']}", "left")

# =================================================================== 11. BIBLIOGRAFÍA
H1("10. Bibliografía")
for r in (
    "[1] Espressif Systems. <i>ESP-IDF Programming Guide: Wi-Fi Driver – Wi-Fi Channel "
    "State Information</i>. https://docs.espressif.com/projects/esp-idf/",
    "[2] Espressif Systems. <i>ESP-CSI</i> (repositorio de ejemplos de CSI). "
    "https://github.com/espressif/esp-csi",
    "[3] H. Wang, D. Zhang, J. Ma, Y. Wang, Y. Wang, D. Wu, T. Gu, B. Xie. «Human "
    "respiration detection with commodity WiFi devices: do user location and body "
    "orientation matter?». <i>ACM UbiComp</i>, 2016.",
    "[4] J. Liu, Y. Wang, Y. Chen, J. Yang, X. Chen, J. Cheng. «Tracking vital signs during "
    "sleep leveraging off-the-shelf WiFi». <i>ACM MobiHoc</i>, 2015.",
    "[5] X. Wang, C. Yang, S. Mao. «PhaseBeat: Exploiting CSI phase data for vital sign "
    "monitoring with commodity WiFi devices». <i>IEEE ICDCS</i>, 2017.",
    "[6] D. Halperin, W. Hu, A. Sheth, D. Wetherall. «Tool release: gathering 802.11n "
    "traces with channel state information». <i>ACM SIGCOMM CCR</i>, 41(1), 2011.",
    "[7] IEEE Std 802.11-2020. <i>Wireless LAN Medium Access Control (MAC) and Physical "
    "Layer (PHY) Specifications</i>.",
    "[8] IEEE Std 802.11bf-2025. <i>Amendment: Enhancements for Wireless "
    "LAN Sensing</i>. https://standards.ieee.org/ieee/802.11bf/11574/",
    "[9] C. R. Harris et al. «Array programming with NumPy». <i>Nature</i>, 585, "
    "357–362, 2020.",
    "[10] P. Virtanen et al. «SciPy 1.0: fundamental algorithms for scientific computing "
    "in Python». <i>Nature Methods</i>, 17, 261–272, 2020.",
):
    P(r, "ref")


# ---------------------------------------------------------------- páginas
def pie(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(2 * cm, 1.2 * cm, "Wi-Fi CSI con ESP32-S3 – Informe del proyecto final")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"{doc.page}")
    canvas.setStrokeColor(colors.HexColor("#cccccc"))
    canvas.line(2 * cm, 1.5 * cm, A4[0] - 2 * cm, 1.5 * cm)
    canvas.restoreState()


doc = SimpleDocTemplate(SALIDA, pagesize=A4, leftMargin=2.2 * cm, rightMargin=2.2 * cm,
                        topMargin=2 * cm, bottomMargin=2 * cm,
                        title="Detección de presencia y signos vitales con Wi-Fi CSI",
                        author=DATOS["autor"])
doc.build(story, onFirstPage=pie, onLaterPages=pie)
print("PDF:", SALIDA)

