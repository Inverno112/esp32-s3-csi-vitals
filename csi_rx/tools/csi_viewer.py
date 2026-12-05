#!/usr/bin/env python3
"""
Visor CSI en tiempo real para el par ESP32-S3 TX/RX.

Muestra:
  * Textura 2D (espectrograma tipo cascada): subportadora x tiempo, amplitud normalizada.
  * Índice de movimiento y estado de presencia (VACÍO / MOVIMIENTO / PERSONA QUIETA).
  * Línea de tiempo de estados de los últimos 60 s (no se pierden eventos cortos).
  * Respiración (rpm) y pulso (lpm) estimados cuando la persona está quieta.

La detección corre en su propio hilo a 10 Hz, independiente de la interfaz.
Aunque la página (WebAgg) se refresque lento o se salte cuadros, cada cambio de
estado se imprime en la terminal con la hora, y con --log se guarda todo en CSV.

Uso:
  python csi_viewer.py --port COM5                 # Windows
  python csi_viewer.py --port /dev/ttyACM1         # Linux
  python csi_viewer.py --port /dev/ttyACM1 --log eventos.csv --save sesion.csv
  python csi_viewer.py --replay sesion.csv         # reproducir una grabación
  python csi_viewer.py --simulate                  # datos sintéticos, sin hardware
  python csi_viewer.py --port /dev/ttyACM1 --backend TkAgg   # ventana nativa

  cd /home/adiosa/Wifi_Receiver
  source .venv/bin/activate
  python csi_viewer.py --port /dev/ttyACM1 --baud 115200

Los primeros --calib segundos se usan para aprender el "cuarto vacío":
sal de la zona entre las dos placas durante la calibración (o pulsa 'c' para
recalibrar más tarde).
"""
import argparse
import collections
import os
import threading
import time

# Las matrices son pequeñas (52 subportadoras): con BLAS multihilo cada
# operación tarda ~40x más por la sincronización entre hilos y además roba CPU
# a la interfaz. Medido: 150 ms -> 4 ms por cálculo de signos vitales.
# Debe fijarse ANTES de importar numpy.
for _v in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

import numpy as np
from scipy import signal

# Subportadoras válidas del L-LTF en HT20 (índices del buffer de 64):
# 0 = DC, 27..37 = guardas -> se descartan. Quedan 52.
VALID_SC = np.r_[1:27, 38:64]
N_SC = len(VALID_SC)

STATES = ["CALIBRANDO", "VACÍO", "PERSONA QUIETA", "MOVIMIENTO"]
STATE_COLORS = ["#9e9e9e", "#2e7d32", "#ff8f00", "#d32f2f"]


# --------------------------------------------------------------------------
# Lectura / parseo
# --------------------------------------------------------------------------
def parse_line(line):
    """Devuelve (timestamp_us, rssi, amplitudes[52]) o None."""
    if not line.startswith("CSI_DATA,"):
        return None
    try:
        head, data = line.split("[", 1)
        f = head.rstrip(",").split(",")
        rssi = int(f[2])
        ts_us = int(f[8])
        vals = np.array(data.strip().rstrip("]").split(), dtype=np.float32)
    except (ValueError, IndexError):
        return None
    if vals.size < 128:
        return None
    iq = vals[:128].reshape(64, 2)          # [imag, real] por subportadora
    amp = np.hypot(iq[:, 1], iq[:, 0])[VALID_SC]
    return ts_us, rssi, amp


class CsiBuffer:
    """Buffer circular thread-safe de muestras CSI."""

    def __init__(self, seconds, max_rate=200):
        n = int(seconds * max_rate)
        self.t = collections.deque(maxlen=n)
        self.a = collections.deque(maxlen=n)
        self.rssi = collections.deque(maxlen=n)
        self.lock = threading.Lock()
        self._last_ts = None
        self._wrap = 0
        self.count = 0

    def push(self, ts_us, rssi, amp):
        # El timestamp del ESP32 es uint32 en µs y da la vuelta cada ~71 min
        if self._last_ts is not None and ts_us < self._last_ts - 2**31:
            self._wrap += 2**32
        self._last_ts = ts_us
        t = (ts_us + self._wrap) * 1e-6
        with self.lock:
            if self.t and t <= self.t[-1]:
                return  # reinicio del RX o paquete fuera de orden
            self.t.append(t)
            self.a.append(amp)
            self.rssi.append(rssi)
            self.count += 1

    def snapshot(self, seconds=None, rate_hint=200):
        """Copia de las últimas `seconds` (o todo). Solo copia lo necesario."""
        with self.lock:
            if not self.t:
                return None, None, None
            n = len(self.t)
            k = n if seconds is None else min(n, int(seconds * rate_hint))
            t = list(self.t)[-k:]
            a = list(self.a)[-k:]
            r = self.rssi[-1]
        t = np.array(t)
        a = np.array(a)
        if seconds is not None:
            m = t >= t[-1] - seconds
            t, a = t[m], a[m]
        return t, a, r


def serial_reader(port, baud, buf, save_path, stop):
    import serial
    out = open(save_path, "w") if save_path else None
    with serial.Serial(port, baud, timeout=1) as ser:
        ser.reset_input_buffer()
        while not stop.is_set():
            raw = ser.readline()
            if not raw:
                continue
            line = raw.decode("ascii", errors="ignore").strip()
            p = parse_line(line)
            if p is None:
                continue
            if out:
                out.write(line + "\n")
            buf.push(*p)
    if out:
        out.close()


def replay_reader(path, buf, stop, speed=1.0):
    t0_wall = None
    t0_dev = None
    with open(path) as f:
        for line in f:
            if stop.is_set():
                return
            p = parse_line(line.strip())
            if p is None:
                continue
            if t0_wall is None:
                t0_wall, t0_dev = time.time(), p[0]
            wait = (p[0] - t0_dev) * 1e-6 / speed - (time.time() - t0_wall)
            if wait > 0:
                time.sleep(wait)
            buf.push(*p)


def simulate_reader(buf, stop, fs=100.0):
    """CSI sintética: 30 s vacío; persona quieta (15 rpm, 72 lpm) desde 30 s;
    movimiento corto (0.6 s) en 45 s y movimiento largo entre 60 y 67 s."""
    rng = np.random.default_rng(0)
    base = 20 + 10 * rng.random(N_SC)
    gain_b = rng.uniform(0.5, 1.5, N_SC)
    gain_h = rng.uniform(0.5, 1.5, N_SC)
    t0 = time.time()
    k = 0
    while not stop.is_set():
        t = k / fs
        amp = base + rng.normal(0, 0.15, N_SC)
        if t > 30:
            amp = amp + 0.8 * gain_b * np.sin(2 * np.pi * 0.25 * t)
            amp = amp + 0.08 * gain_h * np.sin(2 * np.pi * 1.2 * t)
        if 45 < t < 45.6 or 60 < t < 67:
            amp = amp + rng.normal(0, 2.5, N_SC)
        buf.push(int(t * 1e6), -45, amp.astype(np.float32))
        k += 1
        wait = t0 + k / fs - time.time()
        if wait > 0:
            time.sleep(wait)


# --------------------------------------------------------------------------
# Procesado
# --------------------------------------------------------------------------
def resample(t, a, fs, seconds):
    """Interpola a una rejilla uniforme (se pierden paquetes y llegan con jitter)."""
    t_end = t[-1]
    t_start = max(t[0], t_end - seconds)
    n = int((t_end - t_start) * fs)
    if n < 4:
        return None
    tg = t_end - (np.arange(n)[::-1] / fs)
    out = np.empty((n, a.shape[1]), dtype=np.float32)
    for j in range(a.shape[1]):
        out[:, j] = np.interp(tg, t, a[:, j])
    return out


def hampel(x, k=3.0):
    """Recorta picos (outliers) por subportadora usando mediana y MAD.
    Solo para signos vitales: si se aplicara al índice de movimiento,
    recortaría justo el movimiento que queremos detectar."""
    med = np.median(x, axis=0)
    mad = np.median(np.abs(x - med), axis=0) * 1.4826 + 1e-6
    return np.clip(x, med - k * mad, med + k * mad)


def motion_index(x, fs, win_s=1.0, hp_hz=2.0):
    """Energía relativa por encima de hp_hz en la última ventana.

    Una mediana de 3 muestras quita picos de un solo paquete (falsos positivos);
    el paso alto elimina respiración y deriva lenta del canal."""
    n = int(win_s * fs)
    pre = int(2 * fs)  # margen para que el filtro se asiente
    if x.shape[0] < n + pre:
        return None
    seg = signal.medfilt(x[-(n + pre):], kernel_size=(3, 1))
    sos = signal.butter(3, hp_hz, btype="high", fs=fs, output="sos")
    hp = signal.sosfilt(sos, seg - seg[0], axis=0)[-n:]
    return float(np.mean(np.std(hp, axis=0) / (np.mean(seg[-n:], axis=0) + 1e-6)))


def breath_index(x, fs, win_s=12.0):
    """Energía relativa en la banda respiratoria (0.1-0.6 Hz) en los últimos win_s.
    Sube cuando hay una persona quieta respirando entre las antenas."""
    n = int(win_s * fs)
    if x.shape[0] < n:
        return None
    w = x[-n:]
    sos = signal.butter(2, [0.1, 0.6], btype="band", fs=fs, output="sos")
    y = signal.sosfiltfilt(sos, signal.detrend(w, axis=0), axis=0)
    return float(np.mean(np.std(y, axis=0) / (np.mean(w, axis=0) + 1e-6)))


def first_pc(x):
    """Primera componente principal (combina las subportadoras en una señal)."""
    # Autovector de la covarianza 52x52: mismo resultado que la SVD y
    # mucho más rápido (la SVD de 1500x52 tardaba >100 ms por llamada).
    x = np.asarray(x, dtype=np.float64)
    x = x - x.mean(axis=0)
    _, vecs = np.linalg.eigh(x.T @ x)
    return x @ vecs[:, -1]


def band_signal(x, fs, lo, hi, order=3):
    sos = signal.butter(order, [lo, hi], btype="band", fs=fs, output="sos")
    y = signal.sosfiltfilt(sos, signal.detrend(x, axis=0), axis=0)
    return first_pc(y)


def dominant_freq(y, fs, lo, hi, exclude=()):
    """Pico espectral en [lo, hi] Hz. Devuelve (freq, calidad 0..1)."""
    nfft = max(4096, 1 << int(np.ceil(np.log2(len(y) * 4))))
    win = np.hanning(len(y))
    spec = np.abs(np.fft.rfft(y * win, nfft)) ** 2
    freqs = np.fft.rfftfreq(nfft, 1 / fs)
    m = (freqs >= lo) & (freqs <= hi)
    for f0, bw in exclude:
        m &= np.abs(freqs - f0) > bw
    if not m.any():
        return None, 0.0
    sb, fb = spec[m], freqs[m]
    i = int(np.argmax(sb))
    peak = sb[max(0, i - 2): i + 3].sum()
    quality = float(peak / (sb.sum() + 1e-12))
    return float(fb[i]), quality


class Detector:
    def __init__(self, fs, calib_s, k_presence, k_motion):
        self.fs = fs
        self.calib_s = calib_s
        self.k_presence = k_presence
        self.k_motion = k_motion
        self.reset()

    def reset(self):
        self.calib_vals = []
        self.calib_bvals = []
        self.calib_start = None
        self.base_mu = None
        self.base_sd = None
        self.bbase_mu = None
        self.bbase_sd = None
        self.br_hist = collections.deque(maxlen=7)
        self.hr_hist = collections.deque(maxlen=7)
        self.last_motion_t = -1e9
        self.last_presence_t = -1e9
        self.z = None
        self.zb = None

    @property
    def calibrated(self):
        return self.base_mu is not None

    def zscore(self, mi):
        if not self.calibrated or mi is None:
            return None
        return (mi - self.base_mu) / self.base_sd

    def is_moving(self, now, mi, hold_s=2.0):
        z = self.zscore(mi)
        if z is not None and z > self.k_motion:
            self.last_motion_t = now
        return now - self.last_motion_t < hold_s

    @staticmethod
    def _robust(v):
        v = np.array(v)
        mu = float(np.median(v))
        return mu, float(np.median(np.abs(v - mu)) * 1.4826 + 0.05 * mu + 1e-6)

    def update_calibration(self, now, mi, bi):
        if self.calibrated or mi is None or bi is None:
            return
        if self.calib_start is None:
            self.calib_start = now
        self.calib_vals.append(mi)
        self.calib_bvals.append(bi)
        if now - self.calib_start >= self.calib_s and len(self.calib_vals) > 5:
            self.base_mu, self.base_sd = self._robust(self.calib_vals)
            self.bbase_mu, self.bbase_sd = self._robust(self.calib_bvals)

    def state(self, now, mi, bi, moving, hold_s=5.0):
        z = self.zscore(mi)
        self.z = z
        if z is None:
            self.zb = None
            return "CALIBRANDO"
        zb = (bi - self.bbase_mu) / self.bbase_sd if bi is not None else 0.0
        self.zb = zb
        if moving:
            self.last_presence_t = now
            return "MOVIMIENTO"
        if z > self.k_presence or zb > self.k_presence:
            self.last_presence_t = now
        if now - self.last_presence_t < hold_s:
            return "PERSONA QUIETA"
        return "VACÍO"


class Processor(threading.Thread):
    """Hilo de detección, independiente de la interfaz.

    * Rápido (cada 0.1 s): índice de movimiento con ventana de 1 s -> las
      ventanas se solapan y no queda ningún hueco sin analizar.
    * Lento (cada 1 s): índice respiratorio, respiración y pulso.
    """

    FAST_DT = 0.1
    SLOW_DT = 1.0

    def __init__(self, buf, args, stop):
        super().__init__(daemon=True)
        self.buf = buf
        self.args = args
        self.stop = stop
        self.fs = args.fs
        self.keep_s = max(args.vital_window, args.waterfall) + 10
        self.det = Detector(self.fs, args.calib, args.k_presence, args.k_motion)
        self.recalib = threading.Event()
        self.lock = threading.Lock()
        n_hist = int(60 / self.FAST_DT)
        self.h_t = collections.deque(maxlen=n_hist)
        self.h_mi = collections.deque(maxlen=n_hist)
        self.h_state = collections.deque(maxlen=n_hist)
        self.res = {"state": "CALIBRANDO", "mi": None, "bi": None, "rssi": None,
                    "br_txt": "--", "hr_txt": "--", "yb": None, "yh": None,
                    "pkt_rate": 0.0, "proc_ms": 0.0, "n_events": 0,
                    "last_motion_wall": None, "calib_left": None, "has_data": False}
        self._bi = None
        self._br_q = 0.0
        self._last_state = None
        self._log = open(args.log, "w") if args.log else None
        if self._log:
            self._log.write("hora,t_dispositivo,indice_mov,z_mov,indice_resp,z_resp,estado\n")

    def _fast(self):
        t, a, rssi = self.buf.snapshot(seconds=4)
        if t is None or len(t) < 20:
            return
        x = resample(t, a, self.fs, 4)
        if x is None:
            return
        det = self.det
        now = t[-1]
        mi = motion_index(x, self.fs)
        det.update_calibration(now, mi, self._bi)
        moving = det.is_moving(now, mi)
        st = det.state(now, mi, self._bi, moving)
        if st in ("VACÍO", "CALIBRANDO"):
            det.br_hist.clear()
            det.hr_hist.clear()

        wall = time.time()
        if st != self._last_state:
            zt = f"{det.z:6.1f}" if det.z is not None else "   --"
            zbt = f"{det.zb:6.1f}" if det.zb is not None else "   --"
            print(f"[{time.strftime('%H:%M:%S')}] {st:15s} z_mov={zt}  z_resp={zbt}",
                  flush=True)
            if st == "MOVIMIENTO":
                self.res["n_events"] += 1
            self._last_state = st
        if self._log and mi is not None:
            self._log.write(f"{wall:.2f},{now:.3f},{mi:.6f},{det.z if det.z is not None else ''},"
                            f"{self._bi if self._bi is not None else ''},"
                            f"{det.zb if det.zb is not None else ''},{st}\n")

        calib_left = None
        if not det.calibrated:
            calib_left = (self.args.calib - (now - det.calib_start)
                          if det.calib_start is not None else self.args.calib)
        with self.lock:
            if mi is not None:
                self.h_t.append(now)
                self.h_mi.append(mi)
                self.h_state.append(STATES.index(st))
            self.res.update(state=st, mi=mi, rssi=rssi, moving=moving,
                            calib_left=calib_left, has_data=True,
                            thr_p=(det.base_mu + self.args.k_presence * det.base_sd)
                            if det.calibrated else None,
                            thr_m=(det.base_mu + self.args.k_motion * det.base_sd)
                            if det.calibrated else None)
            if moving:
                self.res["last_motion_wall"] = wall

    def _slow(self):
        t, a, _ = self.buf.snapshot(seconds=self.keep_s)
        if t is None or len(t) < 20:
            return
        x = resample(t, a, self.fs, self.keep_s)
        if x is None:
            return
        x = hampel(x)
        self._bi = breath_index(x, self.fs)

        fs = self.fs
        det = self.det
        nv = int(self.args.vital_window * fs)
        moving = self.res.get("moving", False)
        br_txt = hr_txt = "--"
        yb = yh = None
        if x.shape[0] >= nv * 0.5:
            v = x[-nv:]
            yb = band_signal(v, fs, 0.1, 0.5)
            yh = band_signal(v, fs, 0.8, 2.0)
            fb, br_q = dominant_freq(yb, fs, 0.1, 0.5)
            excl = [(k * fb, 0.06) for k in range(2, 9)] if fb else []
            fh, hr_q = dominant_freq(yh, fs, 0.8, 2.0, exclude=excl)
            if not moving and fb and br_q > 0.25:
                det.br_hist.append(fb * 60)
            if not moving and fh and hr_q > 0.12:
                det.hr_hist.append(fh * 60)
            if moving:
                br_txt = hr_txt = "movimiento"
            else:
                if det.br_hist:
                    br_txt = f"{np.median(det.br_hist):5.1f} rpm  (q={br_q:.2f})"
                if det.hr_hist:
                    hr_txt = f"{np.median(det.hr_hist):5.1f} lpm  (q={hr_q:.2f})"
        with self.lock:
            self.res.update(bi=self._bi, br_txt=br_txt, hr_txt=hr_txt, yb=yb, yh=yh)

    def run(self):
        next_fast = next_slow = time.monotonic()
        last_cnt, last_cnt_t = self.buf.count, time.monotonic()
        warned = False
        while not self.stop.is_set():
            if self.recalib.is_set():
                self.recalib.clear()
                self.det.reset()
                self._last_state = None
                with self.lock:
                    self.h_t.clear(); self.h_mi.clear(); self.h_state.clear()
                print(f"[{time.strftime('%H:%M:%S')}] recalibrando...", flush=True)

            t0 = time.monotonic()
            try:
                self._fast()
                if t0 >= next_slow:
                    self._slow()
                    next_slow = t0 + self.SLOW_DT
            except Exception as e:  # no matar el hilo por un paquete raro
                print(f"[procesado] error: {e!r}", flush=True)
            dt = time.monotonic() - t0

            if t0 - last_cnt_t >= 1.0:
                rate = (self.buf.count - last_cnt) / (t0 - last_cnt_t)
                last_cnt, last_cnt_t = self.buf.count, t0
                with self.lock:
                    self.res["pkt_rate"] = rate
                    self.res["proc_ms"] = dt * 1000
                if 0 < rate < 50 and not warned and self.buf.count > 200:
                    print(f"AVISO: solo {rate:.0f} paquetes/s (el TX manda 100). "
                          "Revisa que --baud coincida con el firmware.", flush=True)
                    warned = True

            next_fast += self.FAST_DT
            sleep = next_fast - time.monotonic()
            if sleep > 0:
                time.sleep(sleep)
            else:
                next_fast = time.monotonic()  # vamos tarde: no acumular retraso
        if self._log:
            self._log.close()

    def view(self):
        """Copia de los resultados para la interfaz."""
        with self.lock:
            return (dict(self.res), np.array(self.h_t), np.array(self.h_mi),
                    np.array(self.h_state, dtype=float))


# --------------------------------------------------------------------------
# Interfaz (solo dibuja; no decide nada)
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Visor CSI ESP32-S3")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--port", help="puerto serie del RX (COM5, /dev/ttyACM1...)")
    src.add_argument("--replay", help="reproducir archivo grabado con --save")
    src.add_argument("--simulate", action="store_true", help="datos sintéticos")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--save", help="guardar líneas CSI crudas en este archivo")
    ap.add_argument("--log", help="guardar índice/estado cada 0.1 s en este CSV")
    ap.add_argument("--backend", default="WebAgg",
                    help="backend de matplotlib: WebAgg (navegador), TkAgg, QtAgg...")
    ap.add_argument("--gui-interval", type=int, default=500,
                    help="ms entre refrescos de pantalla (la detección no depende de esto)")
    ap.add_argument("--fs", type=float, default=50.0, help="frecuencia de remuestreo (Hz)")
    ap.add_argument("--waterfall", type=float, default=15.0, help="segundos en la textura 2D")
    ap.add_argument("--vital-window", type=float, default=30.0, help="ventana para respiración/pulso (s)")
    ap.add_argument("--calib", type=float, default=10.0, help="segundos de calibración en vacío")
    ap.add_argument("--k-presence", type=float, default=4.0, help="umbral presencia (desv. sobre base)")
    ap.add_argument("--k-motion", type=float, default=15.0, help="umbral movimiento (desv. sobre base)")
    args = ap.parse_args()

    import matplotlib
    matplotlib.use(args.backend)
    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation
    from matplotlib.colors import ListedColormap

    keep_s = max(args.vital_window, args.waterfall) + 10
    buf = CsiBuffer(keep_s)
    stop = threading.Event()
    if args.port:
        th = threading.Thread(target=serial_reader,
                              args=(args.port, args.baud, buf, args.save, stop), daemon=True)
    elif args.replay:
        th = threading.Thread(target=replay_reader, args=(args.replay, buf, stop), daemon=True)
    else:
        th = threading.Thread(target=simulate_reader, args=(buf, stop), daemon=True)
    th.start()

    proc = Processor(buf, args, stop)
    proc.start()

    # La textura 2D se dibuja a 20 columnas/s: suficiente para verla y mucho
    # más barato de enviar al navegador que 50 columnas/s.
    wf_fs = 20.0
    n_wf = int(args.waterfall * wf_fs)

    fig = plt.figure(figsize=(13, 8.5), dpi=80)
    fig.canvas.manager.set_window_title("CSI ESP32-S3 - presencia y signos vitales")
    gs = fig.add_gridspec(4, 2, height_ratios=[1.4, 0.18, 1, 1])
    ax_wf = fig.add_subplot(gs[0, :])
    ax_st = fig.add_subplot(gs[1, :])
    ax_mi = fig.add_subplot(gs[2, 0])
    ax_txt = fig.add_subplot(gs[2, 1])
    ax_br = fig.add_subplot(gs[3, 0])
    ax_hr = fig.add_subplot(gs[3, 1])

    img = ax_wf.imshow(np.zeros((N_SC, n_wf)), aspect="auto", origin="lower",
                       cmap="jet", vmin=-3, vmax=3, interpolation="nearest",
                       extent=[-args.waterfall, 0, 0, N_SC])
    ax_wf.set_title("Textura 2D CSI (amplitud normalizada por subportadora)")
    ax_wf.set_xlabel("tiempo (s)")
    ax_wf.set_ylabel("subportadora")
    fig.colorbar(img, ax=ax_wf, pad=0.01, label="z-score")

    n_st = int(60 / Processor.FAST_DT)
    st_img = ax_st.imshow(np.zeros((1, n_st)), aspect="auto", origin="lower",
                          cmap=ListedColormap(STATE_COLORS), vmin=-0.5, vmax=3.5,
                          interpolation="nearest", extent=[-60, 0, 0, 1])
    ax_st.set_yticks([])
    ax_st.set_title("Estados últimos 60 s  (gris=calibrando, verde=vacío, "
                    "naranja=persona quieta, rojo=movimiento)", fontsize=9)

    (ln_mi,) = ax_mi.plot([], [], "k-", lw=1)
    ln_thr_p = ax_mi.axhline(np.nan, color="orange", ls="--", lw=1, label="presencia")
    ln_thr_m = ax_mi.axhline(np.nan, color="red", ls="--", lw=1, label="movimiento")
    ax_mi.set_title("Índice de movimiento (cada 0.1 s)")
    ax_mi.set_xlabel("tiempo (s)")
    ax_mi.set_xlim(-60, 0)
    ax_mi.legend(loc="upper left", fontsize=8)

    ax_txt.axis("off")
    txt = ax_txt.text(0.02, 0.97, "", va="top", family="monospace", fontsize=11)

    (ln_br,) = ax_br.plot([], [], "b-", lw=1)
    ax_br.set_title("Respiración (0.1-0.5 Hz)")
    ax_br.set_xlabel("tiempo (s)")
    (ln_hr,) = ax_hr.plot([], [], "r-", lw=1)
    ax_hr.set_title("Pulso (0.8-2.0 Hz) - experimental")
    ax_hr.set_xlabel("tiempo (s)")
    fig.tight_layout()

    gui = {"last": time.monotonic(), "fps": 0.0}

    def on_key(ev):
        if ev.key == "c":
            proc.recalib.set()
    fig.canvas.mpl_connect("key_press_event", on_key)

    def sym_ylim(ax, y):
        m = float(np.abs(y).max()) * 1.1 + 1e-6
        ax.set_ylim(-m, m)

    def update(_):
        now = time.monotonic()
        dt = now - gui["last"]
        gui["last"] = now
        gui["fps"] = 0.8 * gui["fps"] + 0.2 * (1.0 / dt if dt > 0 else 0)

        res, h_t, h_mi, h_st = proc.view()
        if not res["has_data"]:
            txt.set_color("gray")
            txt.set_text("Esperando datos CSI...\n\n¿TX encendido?\n¿Mismo canal?\n"
                         f"¿Puerto/baudios correctos? (--baud {args.baud})")
            return

        # --- textura 2D (datos crudos, sin recortar picos) ---
        t, a, _ = buf.snapshot(seconds=args.waterfall)
        if t is not None and len(t) > 20:
            wf = resample(t, a, wf_fs, args.waterfall)
            if wf is not None:
                z = (wf - wf.mean(axis=0)) / (wf.std(axis=0) + 1e-6)
                if z.shape[0] < n_wf:
                    z = np.vstack([np.zeros((n_wf - z.shape[0], N_SC)), z])
                img.set_data(z[-n_wf:].T)

        # --- historial completo de la detección (no depende de los fps) ---
        if len(h_t):
            tt = h_t - h_t[-1]
            ln_mi.set_data(tt, h_mi)
            ax_mi.set_ylim(0, max(float(h_mi.max()) * 1.2, 1e-3))
            strip = np.full(n_st, np.nan)
            strip[-len(h_st):] = h_st[-n_st:]
            st_img.set_data(strip[None, :])
        if res.get("thr_p") is not None:
            ln_thr_p.set_ydata([res["thr_p"]] * 2)
            ln_thr_m.set_ydata([res["thr_m"]] * 2)

        # --- signos vitales ---
        for ln, ax, y in ((ln_br, ax_br, res["yb"]), (ln_hr, ax_hr, res["yh"])):
            if y is not None and len(y):
                tv = (np.arange(len(y)) - len(y)) / args.fs
                ln.set_data(tv, y)
                ax.set_xlim(tv[0], 0)
                sym_ylim(ax, y)

        st = res["state"]
        txt.set_color(STATE_COLORS[STATES.index(st)])
        calib = ""
        if res["calib_left"] is not None:
            calib = f"  ({max(0.0, res['calib_left']):.0f} s)"
        lm = res["last_motion_wall"]
        lm_txt = f"hace {time.time() - lm:.0f} s" if lm else "--"
        mi = res["mi"]
        txt.set_text(
            f"Estado:      {st}{calib}\n\n"
            f"Respiración: {res['br_txt']}\n"
            f"Pulso:       {res['hr_txt']}\n\n"
            f"Movimientos: {res['n_events']}  (último {lm_txt})\n"
            f"Índice mov.: {mi if mi is not None else 0:.4f}\n"
            f"Paquetes/s:  {res['pkt_rate']:5.1f}   RSSI: {res['rssi']} dBm\n"
            f"Pantalla:    {gui['fps']:4.1f} fps  proceso: {res['proc_ms']:.0f} ms\n"
            f"[c] recalibrar (sal de la zona)"
        )

    anim = FuncAnimation(fig, update, interval=args.gui_interval,  # noqa: F841
                         cache_frame_data=False)
    try:
        plt.show()
    finally:
        stop.set()


if __name__ == "__main__":
    main()
