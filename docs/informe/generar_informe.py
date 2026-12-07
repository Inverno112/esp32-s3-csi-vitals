#!/usr/bin/env python3
"""Genera docs/informe/informe_csi_esp32.pdf.

Uso (desde la raíz del repositorio):
    pip install reportlab matplotlib numpy scipy
    python docs/figuras/generar_figuras.py
    python docs/informe/generar_informe.py

Edita el diccionario DATOS para poner tu nombre, asignatura y profesor.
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
    "titulo": "Detección de presencia, movimiento y signos vitales<br/>"
              "mediante Wi-Fi CSI con dos ESP32-S3",
    "subtitulo": "Informe técnico del proyecto",
    "autor": "Adrian Alberto Diosa Benavides",
    "asignatura": "Teoría de la información y las comunicaciones",
    "profesor": "Oswaldo Rojas Camacho",
    "fecha": "Diciembre de 2026",
    "repo": "https://github.com/Inverno112/esp32-s3-csi-vitals",
}

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.abspath(os.path.join(AQUI, "..", ".."))
FIG = os.path.join(RAIZ, "docs", "figuras")
EQ_DIR = os.path.join(AQUI, "_ecuaciones")
SALIDA = os.path.join(AQUI, "informe_csi_esp32.pdf")
os.makedirs(EQ_DIR, exist_ok=True)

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


# =================================================================== PORTADA
story += [Spacer(1, 4.5 * cm), Paragraph(DATOS["titulo"], S["tit"]), Spacer(1, 0.6 * cm),
          Paragraph(DATOS["subtitulo"], S["sub"]), Spacer(1, 4 * cm)]
for k, v in (("Autor", "autor"), ("Asignatura", "asignatura"),
             ("Profesor", "profesor"), ("Fecha", "fecha")):
    P(f"<b>{k}:</b> {DATOS[v]}", "port")
story += [Spacer(1, 3 * cm)]
P(f"Código fuente: <font color='#1f3a5f'>{DATOS['repo']}</font>", "port")
story.append(PageBreak())

# =================================================================== RESUMEN
H1("Resumen")
P("Este proyecto implementa un sistema de sensado sin contacto basado en la "
  "<i>Channel State Information</i> (CSI) de Wi-Fi, usando dos microcontroladores "
  "ESP32-S3-N16R8 programados con ESP-IDF. Una placa (TX) emite 100 tramas ESP-NOW por "
  "segundo en modulación OFDM; la otra (RX) captura la CSI de 52 subportadoras en cada "
  "trama y la envía por puerto serie a un ordenador. Un programa en Python procesa la "
  "señal en tiempo real para (1) mostrar una representación 2D subportadora×tiempo, "
  "(2) clasificar el entorno en <i>vacío</i>, <i>persona quieta</i> o <i>movimiento</i>, y "
  "(3) estimar la frecuencia respiratoria y, de forma experimental, la cardiaca.")
P("El procesado usa interpolación lineal, filtros Butterworth, estadística robusta "
  "(mediana y MAD) para calibrar el nivel de referencia de la sala, análisis de "
  "componentes principales (PCA) para combinar las subportadoras y la transformada "
  "rápida de Fourier (FFT) con ventana de Hann. Con señal sintética el sistema estimó "
  "15,0 rpm (valor real 15) y 71,4 lpm (valor real 72), y detectó un movimiento de 0,6 s "
  "con la interfaz refrescándose a 0,6 fotogramas por segundo. En el montaje real con las "
  "dos placas el sistema detecta presencia y movimiento.")
P("<b>Palabras clave:</b> Wi-Fi sensing, CSI, OFDM, ESP32-S3, ESP-NOW, PCA, FFT, "
  "signos vitales.")

# =================================================================== 1
H1("1. Introducción y objetivos")
P("Para demodular una trama Wi-Fi, el receptor estima cómo el canal ha distorsionado la "
  "señal. Esa estimación, la CSI, depende de todos los caminos por los que viaja la onda, "
  "incluidos los que rebotan en las personas. Cuando alguien se mueve o respira, la CSI "
  "cambia de forma medible, lo que permite detectar presencia y signos vitales sin "
  "cámaras ni sensores en contacto con el cuerpo [3, 4].")
P("Los trabajos de referencia usan tarjetas de red de PC con varias antenas [6]. El "
  "objetivo de este proyecto es comprobar qué se puede conseguir con dos ESP32-S3, cada "
  "uno con una sola antena. Los objetivos concretos son:")
P("• Programar una placa como transmisor y otra como receptor de CSI con ESP-IDF.<br/>"
  "• Leer los datos en tiempo real en un PC y representarlos como una textura 2D.<br/>"
  "• Detectar automáticamente si hay una persona y si se está moviendo.<br/>"
  "• Estimar la frecuencia respiratoria y evaluar si se puede estimar el pulso.")

# =================================================================== 2
H1("2. Fundamentos")
H2("2.1 OFDM y CSI")
P("En 802.11n a 2,4 GHz con 20 MHz de ancho de banda, el canal se divide en 64 "
  "subportadoras separadas Δf = 312,5 kHz (OFDM) [7]. Al comienzo de cada trama se "
  "transmite una secuencia conocida, el <i>Legacy Long Training Field</i> (L-LTF), con "
  "símbolos X<sub>k</sub>. El chip del receptor compara lo recibido con lo esperado:")
EQ(r"Y_k = H_k\,X_k + N_k \quad\Rightarrow\quad \hat{H}_k = Y_k / X_k")
P("La CSI es el vector Ĥ<sub>k</sub>: describe cómo el camino entre TX y RX ha atenuado y "
  "desfasado cada subportadora, independientemente de los datos enviados. El ESP32 entrega "
  "por trama 64 pares de enteros de 8 bits (parte imaginaria, parte real) en el orden de "
  "subportadoras 0…31, −32…−1 [1]. De esas 64 posiciones solo 52 llevan señal "
  "(k = ±1…±26); la central (DC) y las de guarda se descartan. Para cada subportadora se "
  "calcula la amplitud:")
EQ(r"A_k = |\hat{H}_k| = \sqrt{R_k^2 + I_k^2}")
P("Solo se usa la amplitud. La fase medida incluye desfases que cambian en cada trama "
  "porque los relojes del TX y del RX no están sincronizados. Los valores de A<sub>k</sub> "
  "no tienen unidades físicas (dependen de la potencia del TX y del control automático de "
  "ganancia del RX), por lo que todo el análisis trabaja con variaciones relativas.")

H2("2.2 Efecto del cuerpo sobre la amplitud")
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
  "y algunas en contrafase. Por eso se combinan las 52 con PCA (sección 4.6) en lugar de "
  "usar una sola o su media.")
P("<b>b) Aparecen armónicos.</b> Si la respiración es x(t) = D·sin(2πf<sub>b</sub>t), el "
  "coseno de una señal senoidal no es senoidal: la amplitud contiene componentes en "
  "f<sub>b</sub>, 2f<sub>b</sub>, 3f<sub>b</sub>… Con 15 rpm (0,25 Hz), el quinto armónico "
  "cae en 1,25 Hz = 75 lpm, dentro de la banda del pulso. Por eso se excluyen al buscar el "
  "pulso (sección 4.7).")
P("<b>c) El latido es muy débil.</b> La variación del ángulo es β = 4πD/λ. Para β pequeño, "
  "la componente fundamental es proporcional a β, es decir, al desplazamiento D:")
TABLA([["Fenómeno", "D", "β = 4πD/λ (rad)"],
       ["Respiración", "≈ 5 mm", "0,516"],
       ["Latido", "≈ 0,2 mm", "0,021"]],
      [4, 3, 5], "Variación del ángulo del camino reflejado (canal 11).")
P("La señal del latido es unas 24 veces menor en amplitud que la de la respiración "
  "(unos 28 dB menos en potencia). Esto explica por qué la estimación del pulso es "
  "experimental.")

# =================================================================== 3
H1("3. Diseño del sistema")
H2("3.1 Arquitectura")
CODE("  ┌──────────┐  ESP-NOW, 100 tramas/s   ┌──────────┐  USB serie  ┌────────────────┐\n"
     "  │ ESP32-S3 │ ))))  HT20 MCS0  )))) ── │ ESP32-S3 │ ──────────► │ PC: Python     │\n"
     "  │    TX    │      canal 11 2,4 GHz    │    RX    │ CSI_DATA,...│ csi_viewer.py  │\n"
     "  └──────────┘          ▲               └──────────┘             └────────────────┘\n"
     "                        │ persona entre las placas (1–3 m)")
P("Las placas se colocan a 1–3 m, a la altura del tórax, con línea de visión directa. La "
  "persona se sitúa entre ellas, que es donde su cuerpo más altera el camino de la señal. "
  "El TX solo necesita alimentación; el RX va conectado al PC.")

H2("3.2 Firmware del transmisor")
P("El TX inicializa la radio en modo estación sin asociarse a ningún punto de acceso, en el "
  "canal 11, con 20 MHz de ancho de banda y sin ahorro de energía, que dormiría la radio y "
  "volvería irregular la cadencia. Fija su MAC a 1a:00:00:00:00:01 para que el RX pueda "
  "filtrar sus tramas, y envía en difusión un paquete de 8 bytes cada 10 ms con "
  "vTaskDelayUntil, que mantiene el periodo sin acumular deriva.")
P("Se fuerza la tasa HT20 MCS0 con esp_now_set_peer_rate_config [1]. Por defecto ESP-NOW "
  "transmite a 1 Mbps en 802.11b, que no es OFDM y no contiene L-LTF, por lo que no "
  "produciría CSI útil.")

H2("3.3 Firmware del receptor")
P("El RX configura la radio igual que el TX, activa el modo promiscuo y habilita la "
  "captura de CSI solo del L-LTF (64 subportadoras × 2 bytes = 128 bytes por trama) [1, 2]. "
  "La función de retrollamada descarta las tramas de otras MAC, copia los datos a una cola "
  "de 64 posiciones y retorna. Una tarea aparte vacía la cola y escribe una línea por "
  "trama:")
CODE("CSI_DATA,<n>,<rssi>,<rate>,<sig_mode>,<mcs>,<cwb>,<ruido>,<t_us>,<seq>,<len>,[I0 R0 I1 R1 ...]")
P("Cada línea ocupa unos 600 bytes; a 100 Hz son ~60 kB/s, que caben en un UART a "
  "921 600 baudios (~92 kB/s). La conversión de enteros a texto usa una función propia "
  "porque 128 llamadas a printf por línea saturan la CPU.")

H2("3.4 Software en el PC")
P("El programa csi_viewer.py se organiza en tres hilos para que la detección no dependa "
  "del refresco de la pantalla (Tabla 2). En una primera versión la detección se calculaba "
  "al dibujar cada fotograma y, con la interfaz en el navegador (WebAgg), se perdían "
  "movimientos cortos.")
TABLA([["Hilo", "Función", "Frecuencia"],
       ["Lector", "Lee el puerto serie, calcula A<sub>k</sub> y lo guarda en un buffer "
        "circular de 40 s", "100 tramas/s"],
       ["Procesador", "Rápido: índice de movimiento y estado. Lento: índice respiratorio, "
        "respiración y pulso", "10 Hz / 1 Hz"],
       ["Interfaz", "Solo dibuja los resultados", "2 Hz"]],
      [2.6, 9.8, 3.4], "Hilos del programa del PC.")
P("Cada cambio de estado se imprime en la terminal con la hora y, opcionalmente, se "
  "registran índice y estado cada 0,1 s en un CSV.")

# =================================================================== 4
H1("4. Procesado de señal")
pendiente.append(Paragraph("La Tabla 3 resume la cadena de procesado; las secciones "
                           "siguientes detallan cada paso.", S["body"]))
TABLA([["Paso", "Entrada", "Salida"],
       ["Remuestreo (4.1)", "tramas irregulares × 52", "N × 52 a 50 Hz"],
       ["Índice de movimiento (4.3)", "últimos 3 s (150 × 52)", "M (un número)"],
       ["Índice respiratorio (4.3)", "últimos 12 s (600 × 52)", "B (un número)"],
       ["Calibración y z-score (4.4)", "M, B", "z<sub>mov</sub>, z<sub>resp</sub>"],
       ["Estados (4.5)", "z<sub>mov</sub>, z<sub>resp</sub>", "VACÍO / QUIETA / MOVIMIENTO"],
       ["PCA (4.6)", "últimos 30 s filtrados (1500 × 52)", "una curva de 1500 puntos"],
       ["Espectro (4.7)", "curva de 1500 puntos", "rpm, lpm y calidad q"]],
      [4.6, 5.8, 5.4], "Cadena de procesado.")

H2("4.1 Remuestreo")
P("Las tramas no llegan exactamente cada 10 ms (pérdidas y variación del retardo). Los "
  "filtros y la FFT requieren muestras equiespaciadas, así que cada subportadora se "
  "interpola linealmente sobre una rejilla de f<sub>s</sub> = 50 Hz:")
EQ(r"A(t_g) = A_i + (A_{i+1} - A_i)\,\dfrac{t_g - t_i}{t_{i+1} - t_i}")
P("La frecuencia de Nyquist resultante, 25 Hz, supera con margen la componente más rápida "
  "de interés (2 Hz). La marca de tiempo del ESP32 es un entero de 32 bits en µs que se "
  "desborda cada ~71 min; se corrige sumando 2³² cuando el tiempo retrocede más de 2³¹ µs.")

H2("4.2 Filtros")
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

H2("4.3 Índices de movimiento y de respiración")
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

H2("4.4 Calibración y z-score")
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

H2("4.5 Clasificación de estados")
TABLA([["Estado", "Condición", "Persistencia"],
       ["CALIBRANDO", "aún no hay referencia", "hasta terminar la calibración"],
       ["MOVIMIENTO", "z<sub>mov</sub> > 15", "2 s tras el último disparo"],
       ["PERSONA QUIETA", "z<sub>mov</sub> > 4 o z<sub>resp</sub> > 4", "5 s"],
       ["VACÍO", "ninguna de las anteriores", "—"]],
      [3.5, 6.5, 5.8], "Reglas de decisión, evaluadas en este orden cada 0,1 s.")
P("La persistencia evita que el estado oscile durante las pausas naturales de la "
  "respiración o del movimiento. Por el término 0,05·μ<sub>0</sub>, el umbral "
  "z<sub>mov</sub> > 15 exige que M supere al menos 1,75·μ<sub>0</sub>. Los umbrales son "
  "empíricos y configurables.")

H2("4.6 Combinación de subportadoras con PCA")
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
  "(sección 2.2a); una media simple las sumaría con signo opuesto y se cancelarían. En "
  "el código el cálculo se hace con numpy.linalg.eigh sobre la matriz 52 × 52.")

H2("4.7 Estimación de la frecuencia")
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
P("<b>Armónicos.</b> Para el pulso se excluyen las frecuencias que cumplen "
  "|f − k·f<sub>b</sub>| < 0,06 Hz para k = 2…8, donde f<sub>b</sub> es la respiración "
  "estimada. Con 15 rpm esto elimina el 46 % de la banda del pulso.")
P("<b>Valor mostrado.</b> Es la mediana de las últimas 7 medidas aceptadas, una por "
  "segundo.")
FIGURA("fig4_espectro.png", 15, "Espectros de la señal respiratoria y cardiaca obtenidos "
       "con el código del visor (simulación con 15 rpm y 72 lpm). En gris, los armónicos "
       "excluidos.")

# =================================================================== 5
H1("5. Validación y resultados")
H2("5.1 Validación con señal sintética")
P("El visor incluye un generador sintético (opción --simulate): 52 subportadoras con nivel "
  "base aleatorio, ruido gaussiano (σ = 0,15), respiración de 0,25 Hz (15 rpm) y latido de "
  "1,2 Hz (72 lpm) con ganancias distintas por subportadora, y ráfagas de ruido (σ = 2,5) "
  "como movimiento. El guion fue: 0–30 s vacío, persona quieta desde 30 s, movimiento corto "
  "(0,6 s) en 45 s y largo entre 60 y 67 s. La interfaz se forzó a 0,6 fotogramas por "
  "segundo para comprobar que la detección no depende de ella.")
TABLA([["Magnitud", "Valor real", "Resultado"],
       ["Respiración", "15 rpm", "15,0 rpm (q = 0,58)"],
       ["Pulso", "72 lpm", "71,4 lpm"],
       ["Paso a PERSONA QUIETA", "30 s", "detectado al aparecer la respiración"],
       ["Movimiento corto (0,6 s)", "45,0–45,6 s", "MOVIMIENTO 45,0–48,5 s*"],
       ["Movimiento largo", "60–67 s", "MOVIMIENTO 60,0–69,8 s*"],
       ["Registros de estado", "10 por segundo", "741 en ~76 s (sin huecos)"],
       ["Tramas recibidas", "100 /s", "100,0 /s"]],
      [4.6, 3.4, 7.8], "Resultados con señal sintética.")
P("* La duración incluye la ventana de 1 s del índice y los 2 s de persistencia.")
P("El error de 0,6 lpm en el pulso está dentro de la resolución espectral de la sección "
  "4.7. La Figura 3 muestra la interfaz al final de la prueba.")
FIGURA(os.path.join(RAIZ, "csi_rx", "tools", "preview_simulado.png"), 15.5,
       "Interfaz en tiempo real: textura 2D (arriba), franja de estados de 60 s, índice de "
       "movimiento con umbrales, panel de estado y señales de respiración y pulso.")

H2("5.2 Rendimiento")
P("Inicialmente cada cálculo de signos vitales tardaba unos 150 ms, porque la biblioteca "
  "de álgebra lineal (BLAS) repartía matrices de 52 × 52 entre 8 hilos y la sincronización "
  "costaba más que el cálculo. Limitando BLAS a un hilo bajó a 4 ms. Además, la PCA se "
  "calcula con los autovectores de la matriz 52 × 52 en lugar de una descomposición en "
  "valores singulares de la matriz 1500 × 52. Un ciclo completo de procesado tarda unos "
  "20 ms, frente a los 100 ms disponibles.")

H2("5.3 Prueba con el hardware")
P("Con las dos placas desplegadas y el RX conectado al PC, el sistema recibió las tramas "
  "del TX y detectó la presencia y el movimiento de una persona entre las placas, que "
  "también se apreciaban en la textura 2D. No se ha realizado todavía una medición "
  "cuantitativa de la respiración y el pulso frente a una referencia (contando "
  "respiraciones o con un pulsioxímetro); queda como trabajo pendiente.")

# =================================================================== 6
H1("6. Limitaciones")
P("• <b>Sin localización.</b> Un único enlace TX–RX indica si algo altera el canal, no "
  "dónde. Para localizar a una persona harían falta tres o más enlaces.<br/>"
  "• <b>Pulso.</b> La señal cardiaca es ~24 veces menor que la respiratoria (sección 2.2c) "
  "y el ESP32 cuantiza la CSI con 8 bits. El valor de pulso es experimental y no tiene "
  "validez médica.<br/>"
  "• <b>Una sola persona.</b> Con varias personas las respiraciones se mezclan.<br/>"
  "• <b>Calibración.</b> Mover una placa o un mueble cambia los caminos estáticos y obliga "
  "a recalibrar.<br/>"
  "• <b>Latencia.</b> La ventana de 30 s implica entre 15 y 30 s de retraso en los signos "
  "vitales.<br/>"
  "• <b>PCA con ruido alto.</b> Si la respiración es débil frente al ruido (persona lejos de "
  "la línea TX–RX), la dirección de máxima varianza puede corresponder al ruido.")

# =================================================================== 7
H1("7. Conclusiones y trabajo futuro")
P("Se ha construido un sistema completo de sensado Wi-Fi con dos ESP32-S3: firmware de "
  "transmisión y captura de CSI, y un programa de procesado en tiempo real. La detección "
  "de movimiento y presencia funciona con el hardware real, y el procesado recupera con "
  "precisión la respiración en simulación. El modelo de la sección 2.2 explica por qué hay "
  "que combinar subportadoras, por qué se excluyen los armónicos y por qué el pulso es "
  "difícil de medir.")
P("Como trabajo futuro se proponen: (1) validar la respiración y el pulso con una "
  "referencia real; (2) incorporar la fase tras corregir los desfases de reloj [5]; "
  "(3) reducir la latencia de la estimación; y (4) añadir más receptores para localizar a "
  "la persona.")

# =================================================================== REFS
H1("Referencias")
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
):
    P(r, "ref")

# =================================================================== ANEXO
H1("Anexo A. Parámetros configurables")
TABLA([["Parámetro", "Dónde", "Valor", "Efecto"],
       ["CSI_CHANNEL", "firmware TX y RX", "11", "canal Wi-Fi; debe coincidir"],
       ["CSI_SEND_HZ", "firmware TX", "100", "tramas por segundo"],
       ["--fs", "visor", "50 Hz", "frecuencia de remuestreo"],
       ["--calib", "visor", "10 s", "duración de la calibración"],
       ["--k-motion", "visor", "15", "umbral z de movimiento"],
       ["--k-presence", "visor", "4", "umbral z de presencia"],
       ["--vital-window", "visor", "30 s", "ventana de respiración y pulso"],
       ["--waterfall", "visor", "15 s", "duración visible de la textura 2D"],
       ["--log / --save", "visor", "—", "registro de estados / datos crudos"]],
      [3.3, 3.5, 2, 7], "Parámetros principales.")
H1("Anexo B. Reproducibilidad")
P(f"El código fuente, las figuras y este informe se encuentran en {DATOS['repo']}. "
  "Las figuras se regeneran con <font name='DVM'>docs/figuras/generar_figuras.py</font> y "
  "el informe con <font name='DVM'>docs/informe/generar_informe.py</font>. La simulación "
  "se ejecuta con <font name='DVM'>python csi_viewer.py --simulate</font>.", "left")


# ---------------------------------------------------------------- páginas
def pie(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(2 * cm, 1.2 * cm, "Wi-Fi CSI con ESP32-S3 – Informe técnico")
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
