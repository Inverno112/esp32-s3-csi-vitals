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
    "autor": "[Nombre del alumno]",
    "asignatura": "[Asignatura]",
    "profesor": "[Nombre del profesor]",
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
  "segundo en modulación OFDM; la otra (RX) captura la respuesta en frecuencia del canal "
  "en 52 subportadoras para cada trama y la envía por puerto serie a un ordenador. Un "
  "programa en Python procesa la señal en tiempo real para (1) mostrar una representación "
  "2D subportadora×tiempo, (2) clasificar el entorno en <i>vacío</i>, <i>persona "
  "quieta</i> o <i>movimiento</i>, y (3) estimar la frecuencia respiratoria y, de forma "
  "experimental, la cardiaca.")
P("El procesado combina filtrado Butterworth, estadística robusta (mediana y MAD) para "
  "calibrar el nivel de referencia de la sala, análisis de componentes principales (PCA) "
  "para fusionar las subportadoras y análisis espectral con ventana de Hann. En pruebas "
  "con señal sintética el sistema estimó 15,0 rpm (valor real 15) y 71,4 lpm (valor real "
  "72), y detectó un movimiento de 0,6 s de duración aun con la interfaz refrescándose a "
  "0,6 fotogramas por segundo. En el montaje real con las dos placas el sistema detecta "
  "presencia y movimiento. El modelo físico desarrollado muestra que el latido produce una "
  "señal unas 24 veces menor en amplitud que la respiración, lo que explica por qué la "
  "estimación del pulso no es fiable con este hardware.")
P("<b>Palabras clave:</b> Wi-Fi sensing, CSI, OFDM, ESP32-S3, ESP-NOW, PCA, análisis "
  "espectral, signos vitales.")

# =================================================================== 1
H1("1. Introducción y objetivos")
P("Las redes Wi-Fi no solo transmiten datos: el receptor tiene que estimar cómo el canal "
  "distorsiona la señal para poder demodularla. Esa estimación, la CSI, depende de todos los "
  "caminos por los que viaja la onda, incluidos los que rebotan en las personas. Cuando "
  "alguien se mueve o simplemente respira, la CSI cambia de forma medible. Esto permite "
  "detectar presencia y signos vitales sin cámaras ni sensores en contacto con el cuerpo "
  "[3, 4, 5].")
P("Los trabajos de referencia usan tarjetas de red de PC (Intel 5300, Atheros) con varias "
  "antenas. El objetivo de este proyecto es comprobar qué se puede conseguir con hardware "
  "de muy bajo coste: dos ESP32-S3, cada uno con una sola antena. Los objetivos concretos "
  "son:")
P("• Programar una placa como transmisor y otra como receptor de CSI con ESP-IDF.<br/>"
  "• Leer los datos en tiempo real en un PC y representarlos como una textura 2D.<br/>"
  "• Detectar automáticamente si hay una persona y si se está moviendo.<br/>"
  "• Estimar la frecuencia respiratoria y evaluar la viabilidad de estimar el pulso.")

# =================================================================== 2
H1("2. Fundamentos teóricos")
H2("2.1 OFDM y estimación del canal")
P("El estándar 802.11n en 2,4 GHz con 20 MHz de ancho de banda divide el canal en 64 "
  "subportadoras separadas Δf = 312,5 kHz (OFDM). De ellas, 52 transportan señal "
  "(índices k = −26…−1, 1…26); la central (DC) y las de los bordes (guarda) van vacías. Al "
  "comienzo de cada trama se transmite una secuencia conocida, el <i>Legacy Long Training "
  "Field</i> (L-LTF), con símbolos X<sub>k</sub>. El receptor observa:")
EQ(r"Y_k = H_k\,X_k + N_k \quad\Rightarrow\quad \hat{H}_k = Y_k / X_k")
P("La CSI es el vector de números complejos Ĥ<sub>k</sub>. El ESP32 entrega su parte real "
  "R<sub>k</sub> e imaginaria I<sub>k</sub> con 8 bits cada una. En este trabajo se usa la "
  "amplitud:")
EQ(r"A_k = |\hat{H}_k| = \sqrt{R_k^2 + I_k^2}")
P("Se trabaja en el canal 11 (f<sub>c</sub> = 2462 MHz), cuya longitud de onda es "
  "λ = c/f<sub>c</sub> = 12,19 cm.")

H2("2.2 Modelo de multitrayecto")
P("La señal llega por L caminos con atenuación a<sub>l</sub> y retardo "
  "τ<sub>l</sub> = d<sub>l</sub>/c, de modo que la respuesta en frecuencia es:")
EQ(r"H(f) = \sum_{l=1}^{L} a_l\, e^{-j 2\pi f \tau_l}")
P("Separando los caminos estáticos (paredes, muebles, camino directo) del camino que "
  "rebota en el tórax, de longitud d(t):")
EQ(r"H_k(t) = H_{s,k} + a_d\, e^{-j 2\pi d(t)/\lambda_k}")
P("Si el tórax se desplaza x(t), el camino reflejado cambia aproximadamente 2x(t) (la onda "
  "va y vuelve). Como el término dinámico es mucho más débil que el estático "
  "(|a<sub>d</sub>| ≪ |H<sub>s,k</sub>|), la amplitud queda:")
EQ(r"A_k(t) \approx |H_{s,k}| + |a_d|\cos\theta_k(t), \qquad "
   r"\theta_k(t) = \theta_{k0} + \dfrac{4\pi\, x(t)}{\lambda}")
P("El ángulo inicial θ<sub>k0</sub> depende de la geometría y es distinto en cada "
  "subportadora, porque cada una tiene una longitud de onda ligeramente distinta.")

H2("2.3 Respiración, latido y armónicos")
P("Modelando la respiración como x(t) = D·sin(2πf<sub>b</sub>t) y aplicando la identidad "
  "de Jacobi–Anger, el término dinámico se descompone en funciones de Bessel "
  "J<sub>n</sub>:")
EQ(r"\cos(\theta_{k0} + \beta\sin\omega t) = \cos\theta_{k0}\left[J_0(\beta) + "
   r"2\sum_{m\geq1} J_{2m}(\beta)\cos 2m\omega t\right]", numerar=False)
EQ(r"\qquad\qquad -\; 2\sin\theta_{k0}\sum_{m\geq0} J_{2m+1}(\beta)\sin\,(2m+1)\omega t")
EQ(r"\beta = \dfrac{4\pi D}{\lambda}")
P("De este desarrollo se deducen tres hechos que condicionan todo el procesado:")
P("<b>a) Ganancia distinta por subportadora.</b> La componente fundamental va multiplicada "
  "por sin θ<sub>k0</sub>, que varía de una subportadora a otra e incluso cambia de signo. "
  "Algunas subportadoras son casi «ciegas» a la fundamental y solo muestran el segundo "
  "armónico. Por eso no basta con mirar una sola subportadora (sección 4.6).")
P("<b>b) Armónicos.</b> La respiración genera componentes en 2f<sub>b</sub>, "
  "3f<sub>b</sub>… Con 15 rpm (0,25 Hz), el quinto armónico cae en 1,25 Hz = 75 lpm, dentro "
  "de la banda del pulso.")
P("<b>c) El latido es muy débil.</b> La Tabla 1 y la Figura 1 comparan ambos fenómenos.")
TABLA([["Fenómeno", "D", "β (rad)", "|J₁| fundamental", "|J₂| 2.º armónico"],
       ["Respiración", "5 mm", "0,516", "0,249", "0,0325"],
       ["Latido", "0,2 mm", "0,021", "0,0103", "0,00005"]],
      [3, 2, 2.2, 3.5, 3.5],
      "Amplitud relativa de la fundamental y del segundo armónico (canal 11).")
P("La fundamental del latido es 0,249/0,0103 ≈ 24 veces más pequeña que la de la "
  "respiración, es decir, unos 28 dB menos en potencia.")
FIGURA("fig1_bessel.png", 13,
       "Amplitud de la fundamental y de los armónicos en función del desplazamiento del "
       "tórax. Las líneas punteadas marcan valores típicos de latido y respiración.")

H2("2.4 Zonas de Fresnel")
P("Para un punto P del cuerpo, el exceso de camino es |TP| + |PR| − |TR|. Las elipses con "
  "focos en el TX y el RX en las que ese exceso vale n·λ/2 son las zonas de Fresnel. Cada "
  "vez que el tórax cruza una frontera (λ/2 ≈ 6,1 cm) el término dinámico pasa de sumarse a "
  "restarse con el estático. El efecto del cuerpo es máximo en la primera zona, alrededor de "
  "la línea TX–RX, y la sensibilidad a la respiración depende de la posición dentro de cada "
  "zona [3]. Esto justifica colocar a la persona entre las placas.")

H2("2.5 Por qué solo se usa la amplitud")
P("La fase medida incluye errores que cambian en cada trama porque TX y RX tienen relojes "
  "independientes: un desfase de temporización δ, que añade una pendiente lineal en k, y "
  "un desfase de portadora ε, que añade una constante:")
EQ(r"\varphi_{k}^{\mathrm{med}} = \varphi_{k} + 2\pi k\,\Delta f\,\delta + \varepsilon + n_k")
P("Ambos términos se pueden estimar ajustando una recta a la fase de las 52 subportadoras "
  "y restándola [5], pero esto no se ha implementado en esta versión. La amplitud no se ve "
  "afectada por δ ni por ε.")

# =================================================================== 3
H1("3. Diseño del sistema")
H2("3.1 Arquitectura")
CODE("  ┌──────────┐  ESP-NOW, 100 tramas/s   ┌──────────┐  USB serie  ┌────────────────┐\n"
     "  │ ESP32-S3 │ ))))  HT20 MCS0  )))) ── │ ESP32-S3 │ ──────────► │ PC: Python     │\n"
     "  │    TX    │      canal 11 2,4 GHz    │    RX    │ CSI_DATA,...│ csi_viewer.py  │\n"
     "  └──────────┘          ▲               └──────────┘             └────────────────┘\n"
     "                        │ persona entre las placas (1–3 m)")
P("Las dos placas se colocan a 1–3 m, a la altura del tórax, con línea de visión directa "
  "y sobre superficies no metálicas. El TX solo necesita alimentación; el RX va conectado "
  "al PC.")

H2("3.2 Firmware del transmisor")
P("El TX inicializa la radio en modo estación sin asociarse a ningún punto de acceso, en el "
  "canal 11, con 20 MHz de ancho de banda y con el ahorro de energía desactivado, ya que "
  "este duerme la radio y vuelve irregular la cadencia. Fija su dirección MAC a "
  "1a:00:00:00:00:01 para que el receptor pueda filtrar sus tramas, y envía en difusión "
  "(<i>broadcast</i>) un paquete de 8 bytes con un número de secuencia cada 10 ms, usando "
  "vTaskDelayUntil para no acumular deriva.")
P("La decisión de diseño más importante es forzar la tasa HT20 MCS0 con "
  "esp_now_set_peer_rate_config. Por defecto ESP-NOW transmite a 1 Mbps en 802.11b (DSSS), "
  "que no es OFDM y no contiene L-LTF, por lo que no produciría CSI útil.")

H2("3.3 Firmware del receptor")
P("El RX configura la radio igual que el TX, activa el modo promiscuo y habilita la "
  "captura de CSI solo del L-LTF (64 subportadoras × 2 bytes = 128 bytes por trama). La "
  "función de retrollamada se ejecuta dentro de la tarea del controlador Wi-Fi, así que "
  "solo descarta las tramas de otras MAC, copia los datos a una cola de 64 posiciones y "
  "retorna. Una tarea aparte vacía la cola y escribe una línea de texto por trama:")
CODE("CSI_DATA,<n>,<rssi>,<rate>,<sig_mode>,<mcs>,<cwb>,<ruido>,<t_us>,<seq>,<len>,[I0 R0 I1 R1 ...]")
P("La conversión de enteros a texto se hace con una función propia, porque 128 llamadas a "
  "printf por línea a 100 Hz saturan la CPU. Cada línea ocupa unos 600 bytes; a 100 Hz "
  "son ~60 kB/s, que caben en un UART a 921 600 baudios (~92 kB/s) o en el USB nativo del "
  "ESP32-S3.")

H2("3.4 Software en el PC")
P("El programa csi_viewer.py se organiza en tres hilos para que la detección no dependa "
  "del refresco de la pantalla (Tabla 2). En una primera versión la detección se "
  "calculaba al dibujar cada fotograma; con el backend de navegador (WebAgg) la pantalla "
  "se refrescaba con retraso y se perdían movimientos cortos. Separar la detección en su "
  "propio hilo resolvió el problema.")
TABLA([["Hilo", "Función", "Frecuencia"],
       ["Lector", "Lee el puerto serie, calcula A<sub>k</sub> y la guarda en un buffer "
        "circular de ~40 s", "100 tramas/s"],
       ["Procesador", "Índice de movimiento y estado (rápido); respiración, pulso e "
        "índice respiratorio (lento)", "10 Hz / 1 Hz"],
       ["Interfaz", "Solo dibuja los resultados; no toma decisiones", "2 Hz (configurable)"]],
      [2.6, 9.8, 3.4], "Hilos del programa del PC.")
P("Cada cambio de estado se escribe en la terminal con la hora, y opcionalmente se "
  "registran índice y estado cada 0,1 s en un CSV, lo que permite analizar las sesiones "
  "a posteriori.")

# =================================================================== 4
H1("4. Procesado de señal")
H2("4.1 Preprocesado y remuestreo")
P("De las 64 posiciones se descartan la DC y las de guarda, y quedan 52 amplitudes por "
  "trama. Las tramas no llegan exactamente cada 10 ms (pérdidas y variación del retardo), "
  "así que se interpolan linealmente a una rejilla uniforme de f<sub>s</sub> = 50 Hz:")
EQ(r"A(t_g) = A_i + (A_{i+1} - A_i)\,\dfrac{t_g - t_i}{t_{i+1} - t_i}")
P("La frecuencia de Nyquist resultante, 25 Hz, supera con mucho la componente más rápida "
  "de interés (2 Hz). La marca de tiempo del ESP32 es un entero de 32 bits en µs que se "
  "desborda cada ~71 min; el programa detecta y corrige ese salto.")

H2("4.2 Filtros")
P("Se usan filtros Butterworth, de respuesta máximamente plana en la banda de paso:")
EQ(r"|H(f)|^2 = \dfrac{1}{1 + (f/f_c)^{2N}}")
P("Se implementan como secciones de segundo orden (SOS): con f<sub>s</sub> = 50 Hz, el "
  "corte de 0,1 Hz equivale a una frecuencia normalizada de 0,004 y la forma polinómica "
  "directa sería numéricamente inestable. Para el movimiento se usa filtrado causal, "
  "válido en tiempo real; para los signos vitales, filtrado de ida y vuelta (filtfilt), "
  "que tiene fase cero y una magnitud equivalente a |H(f)|². Antes de filtrar se resta la "
  "tendencia lineal por mínimos cuadrados.")
FIGURA("fig2_filtros.png", 13, "Respuesta en magnitud de los filtros usados.")

H2("4.3 Índice de movimiento")
P("Cada 0,1 s se toma la última ventana de 1 s (n = 50 muestras) y, por subportadora, se "
  "aplica una mediana de 3 muestras (elimina errores de una sola trama), un paso alto de "
  "2 Hz (elimina respiración y deriva) y se calcula el coeficiente de variación. El índice "
  "es la media sobre las subportadoras:")
EQ(r"M = \dfrac{1}{52}\sum_{k} \dfrac{\sigma(h_k)}{\mu(\tilde{a}_k)}")
P("Dividir por la media hace el índice independiente de la potencia de cada "
  "subportadora y del control automático de ganancia. Como las ventanas de 1 s se "
  "evalúan cada 0,1 s, se solapan un 90 % y ningún instante queda sin analizar. El índice "
  "respiratorio B se define igual, pero con un paso banda de 0,1–0,6 Hz sobre 12 s.")

H2("4.4 Calibración robusta")
P("Durante los primeros 10 s, con la sala vacía, se acumulan valores de M y se estima su "
  "nivel normal con estadísticos robustos, que apenas cambian si algún valor es anómalo:")
EQ(r"\mu_0 = \mathrm{med}(M_i), \qquad "
   r"\sigma_0 = 1.4826\cdot\mathrm{med}(|M_i - \mu_0|) + 0.05\,\mu_0")
P("El factor 1,4826 = 1/Φ⁻¹(0,75) hace que la MAD estime la desviación típica si los datos "
  "son gaussianos. El término 0,05·μ<sub>0</sub> evita que σ<sub>0</sub> sea casi nula en "
  "una sala muy estable. Cada medida se convierte después en un z-score:")
EQ(r"z_{\mathrm{mov}} = \dfrac{M - \mu_0}{\sigma_0}, \qquad "
   r"z_{\mathrm{resp}} = \dfrac{B - \mu_B}{\sigma_B}")

H2("4.5 Clasificación de estados")
TABLA([["Estado", "Condición", "Persistencia"],
       ["CALIBRANDO", "aún no hay referencia", "hasta terminar la calibración"],
       ["MOVIMIENTO", "z<sub>mov</sub> > 15", "2 s tras el último disparo"],
       ["PERSONA QUIETA", "z<sub>mov</sub> > 4 o z<sub>resp</sub> > 4", "5 s"],
       ["VACÍO", "ninguna de las anteriores", "—"]],
      [3.5, 6.5, 5.8], "Reglas de la máquina de estados.")
P("La persistencia evita oscilaciones entre estados durante las pausas naturales de la "
  "respiración o del movimiento. Los umbrales son empíricos: el índice no es gaussiano y "
  "las ventanas solapadas están correlacionadas, por lo que no se pueden derivar de una "
  "probabilidad de falsa alarma teórica.")

H2("4.6 Fusión de subportadoras mediante PCA")
P("Sea X la matriz N×52 ya filtrada y centrada. Se busca el vector de pesos w de norma "
  "unidad que maximiza la varianza de la señal combinada y = Xw. Aplicando multiplicadores "
  "de Lagrange:")
EQ(r"\max_{\|w\|=1}\; w^{T}Cw, \quad C = X^{T}X \;\;\Rightarrow\;\; Cw = \lambda w")
P("La solución es el autovector de C con mayor autovalor (primera componente principal). "
  "Según la sección 2.3, cada subportadora es la misma señal s(t) con una ganancia "
  "g<sub>k</sub> ∝ −sin θ<sub>k0</sub> más ruido, de modo que:")
EQ(r"C \approx \sigma_s^2\, g\,g^{T} + \sigma_n^2 I \;\;\Rightarrow\;\; "
   r"w = g/\|g\|, \qquad \mathrm{SNR}_y = \sum_k \mathrm{SNR}_k")
P("PCA estima por sí sola la ganancia y el signo de cada subportadora y las suma "
  "alineadas; es el mismo principio que la combinación de máxima razón en comunicaciones. "
  "Una media simple, en cambio, suma subportadoras de signo opuesto que se cancelan "
  "parcialmente.")
P("Para comprobarlo se simuló el modelo de la ecuación (5) con θ<sub>k0</sub> aleatorio, "
  "D = 5 mm y ruido gaussiano de desviación σ por subportadora (Figura 3). Con σ = 0,3, "
  "una subportadora «ciega» tiene correlación 0,19 con la respiración real, la media "
  "simple 0,65 y la PCA 0,98. El barrido de la derecha muestra además una limitación: "
  "por encima de σ ≈ 0,45 la PCA cae bruscamente y a partir de σ = 0,6 queda por debajo "
  "de la mejor subportadora individual. La causa es que, tras el paso banda de 0,4 Hz, "
  "30 s de señal solo contienen unas 2·B·T ≈ 24 muestras independientes, menos que las 52 "
  "dimensiones. Con tan pocas muestras, la covarianza del ruido estimada tiene autovalores "
  "grandes por puro azar (ley de Marchenko–Pastur) y la PCA termina eligiendo una "
  "dirección de ruido. La relación SNR<sub>y</sub> = ΣSNR<sub>k</sub> solo se cumple "
  "con SNR moderada o ventanas largas.")
FIGURA("fig3_pca.png", 15.5, "Izquierda: respiración recuperada con una subportadora "
       "ciega, con la media simple y con PCA (σ = 0,3). Derecha: correlación con la señal "
       "real frente al ruido; la «mejor subportadora» supone conocer θ<sub>k0</sub>, algo "
       "que en la práctica no se sabe.")
P("Antes de la PCA se aplica un filtro de Hampel (recorte a la mediana ± 3·1,4826·MAD) "
  "para limitar valores extremos. Solo se usa en los signos vitales; aplicado al índice de "
  "movimiento recortaría precisamente lo que se quiere detectar.")

H2("4.7 Estimación espectral")
P("Sobre los últimos 30 s se calcula el espectro de potencia con ventana de Hann:")
EQ(r"P(f) = \left|\sum_{n=0}^{N-1} y[n]\,w[n]\,e^{-j2\pi f n/f_s}\right|^2, "
   r"\qquad w[n] = \dfrac{1}{2}\left(1-\cos\dfrac{2\pi n}{N-1}\right)")
P("La ventana de Hann baja los lóbulos laterales de −13 dB (rectangular) a −31 dB, lo que "
  "impide que la energía de la respiración contamine la banda del pulso. La frecuencia "
  "estimada es la del máximo de P(f) en la banda: 0,1–0,5 Hz para la respiración y "
  "0,8–2,0 Hz para el pulso.")
P("<b>Resolución.</b> Con T = 30 s la resolución es del orden de 1/T = 0,033 Hz "
  "(2 rpm), y el lóbulo principal de Hann mide 4/T = 0,133 Hz. Se rellena con ceros hasta "
  "8192 puntos (paso de 0,0061 Hz) para localizar mejor la cima del pico, pero esto no "
  "aumenta la resolución real. La contrapartida de una ventana larga es la latencia: un "
  "cambio de ritmo tarda entre 15 y 30 s en reflejarse.")
P("<b>Calidad.</b> Se define q como la energía de los 5 puntos alrededor del pico dividida "
  "entre la energía de la banda. Como esos 5 puntos son más estrechos que el lóbulo "
  "principal, un tono puro da q = 0,56, no 1. Se aceptan medidas con q > 0,25 "
  "(respiración) y q > 0,12 (pulso).")
P("<b>Armónicos.</b> Para el pulso se excluyen las frecuencias a menos de 0,06 Hz de "
  "k·f<sub>b</sub>, k = 2…8. Con 15 rpm esto elimina el 46 % de la banda del pulso, de modo "
  "que si el pulso coincide con un armónico no se puede detectar. El valor mostrado es la "
  "mediana de las últimas 7 medidas aceptadas.")
FIGURA("fig4_espectro.png", 15, "Espectros de la señal respiratoria y cardiaca "
       "(simulación con 15 rpm y 72 lpm). En gris, armónicos excluidos.")

# =================================================================== 5
H1("5. Validación y resultados")
H2("5.1 Validación con señal sintética")
P("Para verificar el procesado de forma controlada se incluyó un generador sintético "
  "(opción --simulate) basado en el modelo de la sección 2: 52 subportadoras con nivel "
  "base aleatorio, ruido gaussiano (σ = 0,15), respiración de 0,25 Hz (15 rpm) y latido de "
  "1,2 Hz (72 lpm) con ganancias distintas por subportadora, y ráfagas de ruido fuerte "
  "(σ = 2,5) como movimiento. El guion fue: 0–30 s vacío, persona quieta desde 30 s, "
  "movimiento corto (0,6 s) en 45 s y largo entre 60 y 67 s. La interfaz se forzó a 0,6 "
  "fotogramas por segundo para comprobar que la detección no depende de ella.")
TABLA([["Magnitud", "Valor real", "Resultado"],
       ["Respiración", "15 rpm", "15,0 rpm (q = 0,58)"],
       ["Pulso", "72 lpm", "71,4 lpm"],
       ["Paso a PERSONA QUIETA", "30 s", "detectado al entrar la respiración"],
       ["Movimiento corto (0,6 s)", "45,0–45,6 s", "MOVIMIENTO 45,0–48,5 s*"],
       ["Movimiento largo", "60–67 s", "MOVIMIENTO 60,0–69,8 s*"],
       ["Registros de estado", "10 por segundo", "741 en ~76 s (sin huecos)"],
       ["Tramas recibidas", "100 /s", "100,0 /s"]],
      [4.6, 3.4, 7.8], "Resultados con señal sintética.")
P("* La duración incluye la ventana de 1 s del índice y los 2 s de persistencia.")
P("El error de 0,6 lpm en el pulso coincide con el orden de la resolución espectral "
  "descrita en la sección 4.7. La Figura 5 muestra la interfaz al final de la prueba.")
FIGURA(os.path.join(RAIZ, "csi_rx", "tools", "preview_simulado.png"), 15.5,
       "Interfaz en tiempo real: textura 2D (arriba), franja de estados de 60 s, índice de "
       "movimiento con umbrales, panel de estado y señales de respiración y pulso.")

H2("5.2 Rendimiento computacional")
P("Una medición inicial mostró que cada cálculo de signos vitales tardaba unos 150 ms. La "
  "causa era la biblioteca de álgebra lineal (BLAS), que repartía matrices de solo 52×52 "
  "entre 8 hilos: la sincronización costaba más que el cálculo. Limitando BLAS a un hilo "
  "el tiempo bajó a 4 ms, y sustituyendo la SVD de la matriz N×52 por la descomposición "
  "en autovalores de la matriz 52×52 se redujo aún más el coste de la PCA. Un ciclo "
  "completo de procesado tarda unos 20 ms, muy por debajo de los 100 ms disponibles.")

H2("5.3 Prueba con el hardware")
P("Con las dos placas ESP32-S3 desplegadas y el RX conectado al PC por USB, el sistema "
  "recibió las tramas del TX y detectó la presencia y el movimiento de una persona entre "
  "las placas, que también se apreciaban a simple vista en la textura 2D. No se ha "
  "realizado todavía una medición cuantitativa de la respiración y el pulso frente a una "
  "referencia (por ejemplo, contando respiraciones y usando un pulsioxímetro); queda como "
  "trabajo pendiente.")

# =================================================================== 6
H1("6. Limitaciones")
P("• <b>Sin localización.</b> Un único enlace TX–RX indica si algo altera el canal, no "
  "dónde. Para localizar a una persona en el plano harían falta tres o más enlaces.<br/>"
  "• <b>Pulso.</b> La señal cardiaca es ~28 dB más débil que la respiratoria, el ESP32 "
  "cuantiza la CSI con 8 bits y solo se usa la amplitud. El valor de pulso debe "
  "considerarse experimental y no tiene validez médica.<br/>"
  "• <b>Dependencia de la posición.</b> Por las zonas de Fresnel, la sensibilidad depende "
  "de dónde y cómo esté orientada la persona.<br/>"
  "• <b>Una sola persona.</b> Con varias personas las respiraciones se mezclan y el "
  "movimiento de una tapa la respiración de otra.<br/>"
  "• <b>Calibración.</b> Mover una placa o un mueble cambia los caminos estáticos y "
  "obliga a recalibrar.<br/>"
  "• <b>Latencia.</b> La ventana de 30 s implica entre 15 y 30 s de retraso en los signos "
  "vitales.<br/>"
  "• <b>PCA con SNR baja.</b> Si la respiración es débil frente al ruido (persona lejos "
  "de la línea TX–RX), la PCA puede elegir una dirección de ruido (sección 4.6).")

# =================================================================== 7
H1("7. Conclusiones y trabajo futuro")
P("Se ha construido un sistema completo de sensado Wi-Fi con dos ESP32-S3 de bajo coste: "
  "firmware de transmisión y captura de CSI, y un programa de procesado en tiempo real. El "
  "modelo de multitrayecto con funciones de Bessel explica las observaciones: la "
  "respiración modula las subportadoras con ganancias de distinto signo, lo que justifica "
  "fusionarlas con PCA, y el latido produce una señal 24 veces menor, lo que explica la "
  "baja fiabilidad del pulso. La detección de movimiento y presencia funciona con el "
  "hardware real, y el procesado recupera con precisión la respiración en simulación.")
P("Como trabajo futuro se proponen: (1) validar la respiración y el pulso con una "
  "referencia real; (2) incorporar la fase tras corregir los desfases de reloj [5]; "
  "(3) usar métodos de estimación con menor latencia (Welch o modelos paramétricos); "
  "(4) restar la respiración con un filtro adaptativo antes de buscar el pulso, en lugar "
  "de excluir media banda; (5) hacer la PCA más robusta con SNR baja, por ejemplo "
  "preseleccionando las subportadoras con más energía en la banda respiratoria; y "
  "(6) añadir más receptores para localizar a la persona.")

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
