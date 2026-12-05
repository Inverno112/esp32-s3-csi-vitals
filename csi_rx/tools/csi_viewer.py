#!/usr/bin/env python3
"""
Visor CSI en tiempo real para el par ESP32-S3 TX/RX.

Muestra:
  * Textura 2D (espectrograma tipo cascada): subportadora x tiempo, amplitud normalizada.
  * Índice de movimiento y estado de presencia (VACÍO / MOVIMIENTO / PERSONA QUIETA).
  * Respiración (rpm) y pulso (lpm) estimados cuando la persona está quieta.

Uso:
  python csi_viewer.py --port COM5                 # Windows
  python csi_viewer.py --port /dev/ttyUSB0         # Linux
  python csi_viewer.py --port COM5 --save sesion.csv
  python csi_viewer.py --replay sesion.csv         # reproducir una grabación
  python csi_viewer.py --simulate                  # datos sintéticos, sin hardware

Los primeros --calib segundos se usan para aprender el "cuarto vacío":
sal de la zona entre las dos placas durante la calibración (o pulsa 'c' para
recalibrar más tarde).
"""
import argparse
import collections
import threading
import time

import numpy as np
from scipy import signal

# Subportadoras válidas del L-LTF en HT20 (índices del buffer de 64):
# 0 = DC, 27..37 = guardas -> se descartan. Quedan 52.
VALID_SC = np.r_[1:27, 38:64]
N_SC = len(VALID_SC)


# --------------------------------------------------------------------------
# Lectura / parseo
# --------------------------------------------------------------------------
def parse_line(line):
    """Devuelve (timestamp_s, rssi, amplitudes[52]) o None."""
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

    def snapshot(self):
        with self.lock:
            if not self.t:
                return None, None, None
            return np.array(self.t), np.array(self.a), np.array(self.rssi)

    def clear(self):
        with self.lock:
            self.t.clear(); self.a.clear(); self.rssi.clear()
        self._last_ts = None
        self._wrap = 0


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
    """Genera CSI sintética: 30 s vacío, luego persona quieta (15 rpm, 72 lpm),
    con un tramo de movimiento entre 60 y 67 s."""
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
        if 60 < t < 67:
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
    """Recorta picos (outliers) por subportadora usando mediana y MAD."""
    med = np.median(x, axis=0)
    mad = np.median(np.abs(x - med), axis=0) * 1.4826 + 1e-6
    return np.clip(x, med - k * mad, med + k * mad)


def motion_index(x, fs, win_s=1.0, hp_hz=2.0):
    """Energía relativa por encima de hp_hz en la última ventana.

    El paso alto elimina respiración (<0.5 Hz) y la deriva lenta del canal,
    así que el índice solo sube con movimiento corporal real."""
    n = int(win_s * fs)
    pre = int(2 * fs)  # margen para que el filtro se asiente
    if x.shape[0] < n + pre:
        return None
    seg = x[-(n + pre):]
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
    x = x - x.mean(axis=0)
    _, _, vt = np.linalg.svd(x, full_matrices=False)
    return x @ vt[0]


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
        if z is None:
            return "CALIBRANDO"
        if moving:
            self.last_presence_t = now
            return "MOVIMIENTO"
        zb = (bi - self.bbase_mu) / self.bbase_sd if bi is not None else 0.0
        if z > self.k_presence or zb > self.k_presence:
            self.last_presence_t = now
        if now - self.last_presence_t < hold_s:
            return "PERSONA QUIETA"
        return "VACÍO"


# --------------------------------------------------------------------------
# Interfaz
# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Visor CSI ESP32-S3")
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--port", help="puerto serie del RX (COM5, /dev/ttyUSB0...)")
    src.add_argument("--replay", help="reproducir archivo grabado con --save")
    src.add_argument("--simulate", action="store_true", help="datos sintéticos")
    ap.add_argument("--baud", type=int, default=921600)
    ap.add_argument("--save", help="guardar líneas CSI crudas en este archivo")
    ap.add_argument("--fs", type=float, default=50.0, help="frecuencia de remuestreo (Hz)")
    ap.add_argument("--waterfall", type=float, default=15.0, help="segundos en la textura 2D")
    ap.add_argument("--vital-window", type=float, default=30.0, help="ventana para respiración/pulso (s)")
    ap.add_argument("--calib", type=float, default=10.0, help="segundos de calibración en vacío")
    ap.add_argument("--k-presence", type=float, default=4.0, help="umbral presencia (desv. sobre base)")
    ap.add_argument("--k-motion", type=float, default=15.0, help="umbral movimiento (desv. sobre base)")
    args = ap.parse_args()

    import matplotlib.pyplot as plt
    from matplotlib.animation import FuncAnimation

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

    fs = args.fs
    det = Detector(fs, args.calib, args.k_presence, args.k_motion)
    n_wf = int(args.waterfall * fs)
    mi_hist = collections.deque(maxlen=int(60 * 5))  # ~60 s a 5 actualizaciones/s
    mi_time = collections.deque(maxlen=mi_hist.maxlen)

    fig = plt.figure(figsize=(13, 8))
    fig.canvas.manager.set_window_title("CSI ESP32-S3 - presencia y signos vitales")
    gs = fig.add_gridspec(3, 2, height_ratios=[1.4, 1, 1])
    ax_wf = fig.add_subplot(gs[0, :])
    ax_mi = fig.add_subplot(gs[1, 0])
    ax_txt = fig.add_subplot(gs[1, 1])
    ax_br = fig.add_subplot(gs[2, 0])
    ax_hr = fig.add_subplot(gs[2, 1])

    img = ax_wf.imshow(np.zeros((N_SC, n_wf)), aspect="auto", origin="lower",
                       cmap="jet", vmin=-3, vmax=3,
                       extent=[-args.waterfall, 0, 0, N_SC])
    ax_wf.set_title("Textura 2D CSI (amplitud normalizada por subportadora)")
    ax_wf.set_xlabel("tiempo (s)")
    ax_wf.set_ylabel("subportadora")
    fig.colorbar(img, ax=ax_wf, pad=0.01, label="z-score")

    (ln_mi,) = ax_mi.plot([], [], "k-", lw=1)
    ln_thr_p = ax_mi.axhline(np.nan, color="orange", ls="--", lw=1, label="presencia")
    ln_thr_m = ax_mi.axhline(np.nan, color="red", ls="--", lw=1, label="movimiento")
    ax_mi.set_title("Índice de movimiento")
    ax_mi.set_xlabel("tiempo (s)")
    ax_mi.legend(loc="upper left", fontsize=8)

    ax_txt.axis("off")
    txt = ax_txt.text(0.02, 0.95, "", va="top", family="monospace", fontsize=12)

    (ln_br,) = ax_br.plot([], [], "b-", lw=1)
    ax_br.set_title("Respiración (0.1-0.5 Hz)")
    ax_br.set_xlabel("tiempo (s)")
    (ln_hr,) = ax_hr.plot([], [], "r-", lw=1)
    ax_hr.set_title("Pulso (0.8-2.0 Hz) - experimental")
    ax_hr.set_xlabel("tiempo (s)")
    fig.tight_layout()

    last_count = [0, time.time(), 0.0]

    def on_key(ev):
        if ev.key == "c":
            det.reset()
            mi_hist.clear(); mi_time.clear()
    fig.canvas.mpl_connect("key_press_event", on_key)

    def update(_):
        t, a, rssi = buf.snapshot()
        now_wall = time.time()
        if now_wall - last_count[1] >= 1.0:
            last_count[2] = (buf.count - last_count[0]) / (now_wall - last_count[1])
            last_count[0], last_count[1] = buf.count, now_wall
        if t is None or len(t) < 20:
            txt.set_text("Esperando datos CSI...\n\n¿TX encendido?\n¿Mismo canal?\n¿Puerto/baudios correctos?")
            return

        x = resample(t, a, fs, keep_s)
        if x is None:
            return
        x = hampel(x)

        # --- textura 2D ---
        wf = x[-n_wf:]
        z = (wf - wf.mean(axis=0)) / (wf.std(axis=0) + 1e-6)
        if z.shape[0] < n_wf:
            z = np.vstack([np.zeros((n_wf - z.shape[0], N_SC)), z])
        img.set_data(z.T)

        # --- movimiento / presencia ---
        mi = motion_index(x, fs)
        bi = breath_index(x, fs)
        det.update_calibration(t[-1], mi, bi)
        if mi is not None:
            mi_hist.append(mi); mi_time.append(t[-1])
        if mi_time:
            tt = np.array(mi_time) - mi_time[-1]
            ln_mi.set_data(tt, np.array(mi_hist))
            ax_mi.set_xlim(min(tt[0], -1), 0)
            ax_mi.set_ylim(0, max(np.max(mi_hist) * 1.2, 1e-3))
        if det.calibrated:
            ln_thr_p.set_ydata([det.base_mu + args.k_presence * det.base_sd] * 2)
            ln_thr_m.set_ydata([det.base_mu + args.k_motion * det.base_sd] * 2)

        # --- signos vitales ---
        nv = int(args.vital_window * fs)
        br_txt, hr_txt, br_q = "--", "--", 0.0
        moving = det.is_moving(t[-1], mi)
        if x.shape[0] >= nv * 0.5:
            v = x[-nv:]
            tv = (np.arange(v.shape[0]) - v.shape[0]) / fs
            yb = band_signal(v, fs, 0.1, 0.5)
            yh = band_signal(v, fs, 0.8, 2.0)
            ln_br.set_data(tv, yb); ax_br.set_xlim(tv[0], 0)
            ax_br.set_ylim(*(np.array([-1, 1]) * (np.abs(yb).max() * 1.1 + 1e-6)))
            ln_hr.set_data(tv, yh); ax_hr.set_xlim(tv[0], 0)
            ax_hr.set_ylim(*(np.array([-1, 1]) * (np.abs(yh).max() * 1.1 + 1e-6)))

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

        st = det.state(t[-1], mi, bi, moving)
        if st in ("VACÍO", "CALIBRANDO"):
            det.br_hist.clear(); det.hr_hist.clear()
            br_txt = hr_txt = "--"
        color = {"VACÍO": "green", "MOVIMIENTO": "red",
                 "PERSONA QUIETA": "darkorange"}.get(st, "gray")
        txt.set_color(color)
        calib_left = ""
        if not det.calibrated and det.calib_start is not None:
            calib_left = f"  ({max(0, args.calib - (t[-1] - det.calib_start)):.0f} s)"
        txt.set_text(
            f"Estado:      {st}{calib_left}\n\n"
            f"Respiración: {br_txt}\n"
            f"Pulso:       {hr_txt}\n\n"
            f"Paquetes/s:  {last_count[2]:5.1f}\n"
            f"RSSI:        {rssi[-1]} dBm\n"
            f"Índice mov.: {mi if mi is not None else 0:.4f}\n\n"
            f"[c] recalibrar (sal de la zona)"
        )

    anim = FuncAnimation(fig, update, interval=200, cache_frame_data=False)  # noqa: F841
    try:
        plt.show()
    finally:
        stop.set()


if __name__ == "__main__":
    main()
