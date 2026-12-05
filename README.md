# Detección de presencia, respiración y pulso con Wi-Fi CSI (2x ESP32-S3-N16R8)

```
 [ESP32-S3 TX] ))) ESP-NOW 100 Hz, canal 11, HT20 MCS0 ))) [ESP32-S3 RX] --USB/UART 921600--> PC (csi_viewer.py)
```

- `csi_tx/`: firmware emisor. Envía 100 paquetes/s con MAC fija `1a:00:00:00:00:01`.
- `csi_rx/`: firmware receptor. Captura la CSI (64 subportadoras L-LTF) solo de esa MAC y la imprime como líneas `CSI_DATA,...`.
- `csi_rx/tools/csi_viewer.py`: visor en tiempo real (se ejecuta en el PC, no en la placa) con la textura 2D, el estado de presencia, la respiración y el pulso.

## 1. Compilar y flashear (ESP-IDF 5.x o 6.x + VS Code)

En VS Code abre **cada carpeta por separado** (`csi_tx` y luego `csi_rx`) como proyecto ESP-IDF:

1. `ESP-IDF: Set Espressif Device Target` → `esp32s3`.
2. `ESP-IDF: Full Clean` (para que se aplique `sdkconfig.defaults`; si ya existe un `sdkconfig`, bórralo).
3. Selecciona el puerto de esa placa, luego **Build, Flash and Monitor**.

Desde terminal es equivalente:

```bash
cd csi_tx && idf.py set-target esp32s3 && idf.py -p COM4 flash monitor
cd csi_rx && idf.py set-target esp32s3 && idf.py -p COM5 flash monitor
```

En el monitor del RX tienen que aparecer ~100 líneas/s `CSI_DATA,...`. Cierra el monitor antes de abrir el visor, porque el puerto no se puede compartir.

**Puerto USB:** las placas S3 suelen tener dos USB-C. Conecta el RX por el puerto **"COM"/"UART"** (chip CH343/CP2102), que es la consola UART0 a 921600 baudios. El TX se puede alimentar por cualquiera de los dos.

## 2. Visor

```bash
cd csi_rx/tools
pip install -r requirements.txt
python csi_viewer.py --port COM5                       # Windows
python csi_viewer.py --port /dev/ttyUSB0               # Linux (/dev/cu.usbserial-* en macOS)
python csi_viewer.py --port COM5 --save sesion.csv     # además graba los datos
python csi_viewer.py --replay sesion.csv               # reproduce una grabación
python csi_viewer.py --simulate                        # prueba sin hardware
```

**La detección no depende de la pantalla.** Corre en su propio hilo cada 0,1 s. Cada cambio de estado se imprime en la terminal con la hora, por ejemplo `[12:03:04] MOVIMIENTO z_mov= 30.3`. Con `--log eventos.csv` se guardan el índice y el estado cada 0,1 s. La franja de colores bajo la textura 2D muestra los estados de los últimos 60 s, así que aunque la página se refresque lento no se pierde ningún evento. Por defecto usa el navegador (WebAgg); con `--backend TkAgg` abre una ventana nativa, que suele ir más fluida.

**Calibración:** al arrancar, el visor espera unos 12 s a tener datos y después aprende el "cuarto vacío" durante `--calib` segundos (10 por defecto). Durante ese tiempo no debe haber nadie entre las placas. Pulsa `c` para recalibrar.

Paneles del visor:
- **Textura 2D:** amplitud de cada subportadora (eje Y) en el tiempo (eje X), normalizada. Las franjas verticales lentas corresponden a la respiración y el ruido desordenado a movimiento.
- **Estado:** `VACÍO`, `MOVIMIENTO` (energía por encima de 2 Hz) o `PERSONA QUIETA` (energía en la banda respiratoria por encima de la línea base).
- **Respiración:** banda de 0,1 a 0,5 Hz (6–30 rpm). Se toma la componente principal de las 52 subportadoras y se busca el pico espectral en una ventana de 30 s.
- **Pulso:** banda de 0,8 a 2,0 Hz (48–120 lpm), excluyendo los armónicos de la respiración. Es **experimental**.

## 3. Colocación y consejos

- Pon las placas a 1–3 m, a la altura del pecho, con la persona sentada o tumbada **entre ellas** o muy cerca de la línea que las une.
- Los signos vitales solo se estiman con la persona quieta. Si se mueve, el visor muestra "movimiento".
- Elige un canal poco usado. Si lo cambias, cambia `CSI_CHANNEL` en **los dos** `main.c`.
- Si salen menos de ~90 paquetes/s, baja `CSI_SEND_HZ` a 50 en el TX y usa `--fs 25` en el visor.
- Ajusta la sensibilidad con `--k-presence` (4 por defecto) y `--k-motion` (15 por defecto).

## Limitaciones (importante)

- **Un único enlace TX→RX no da posición X-Y.** Detecta presencia y movimiento en la zona del enlace. Para un mapa 2D de dónde está la persona harían falta 3 o más RX (o TX) repartidos por la sala, con triangulación o un modelo entrenado.
- **Pulso:** el latido mueve el pecho menos de 1 mm. Con la CSI de amplitud de un ESP32 solo se puede medir a corta distancia y con la persona inmóvil, y aun así no es fiable. Contrástalo con un pulsioxímetro. **No es un dispositivo médico.**
- La respiración suele funcionar bien con la persona quieta a menos de unos 3 m.
