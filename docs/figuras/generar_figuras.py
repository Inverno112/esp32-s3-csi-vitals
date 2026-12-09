#!/usr/bin/env python3
"""Genera las figuras del informe a partir del código real del visor.

Uso (desde la raíz del repositorio):
    python docs/figuras/generar_figuras.py
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy import signal

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "csi_rx", "tools"))
import csi_viewer as cv  # noqa: E402

FS = 50.0


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(os.path.join(AQUI, nombre), dpi=110, bbox_inches="tight")
    plt.close(fig)
    print("ok", nombre)


# 2. Respuesta de los filtros
fig, ax = plt.subplots(figsize=(7, 3.6))
for (tipo, banda, orden, lab, c, ff) in (
        ("high", 2.0, 3, "movimiento: PA 2 Hz (causal)", "C3", False),
        ("band", [0.1, 0.5], 3, "respiración: PB 0,1–0,5 Hz (ida y vuelta)", "C0", True),
        ("band", [0.8, 2.0], 3, "pulso: PB 0,8–2,0 Hz (ida y vuelta)", "C1", True)):
    sos = signal.butter(orden, banda, btype=tipo, fs=FS, output="sos")
    w, h = signal.sosfreqz(sos, worN=8192, fs=FS)
    mag = np.abs(h) ** (2 if ff else 1)
    ax.semilogx(w[1:], 20 * np.log10(mag[1:] + 1e-12), c, label=lab)
ax.set_ylim(-60, 3)
ax.set_xlim(0.02, 25)
ax.set_xlabel("frecuencia (Hz)")
ax.set_ylabel("ganancia (dB)")
ax.set_title("Filtros Butterworth usados (fs = 50 Hz)")
ax.grid(True, which="both", alpha=0.3)
ax.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
guardar(fig, "fig2_filtros.png")

# 4. Espectro de respiración y pulso con exclusión de armónicos
N = 1500
t = np.arange(N) / FS
rng = np.random.default_rng(0)
base = 20 + 10 * rng.random(52)
gb = rng.uniform(0.5, 1.5, 52)
gh = rng.uniform(0.5, 1.5, 52)
A = (base + rng.normal(0, 0.15, (N, 52))
     + 0.8 * np.outer(np.sin(2 * np.pi * 0.25 * t), gb)
     + 0.08 * np.outer(np.sin(2 * np.pi * 1.1 * t), gh))
yb = cv.band_signal(A, FS, 0.1, 0.5)
yh = cv.band_signal(A, FS, 0.8, 2.0)
fb, qb = cv.dominant_freq(yb, FS, 0.1, 0.5)
fh, qh = cv.dominant_freq(yh, FS, 0.8, 2.0, exclude=[(k * fb, 0.06) for k in range(2, 9)])
nfft = 8192
fr = np.fft.rfftfreq(nfft, 1 / FS)
fig, axs = plt.subplots(1, 2, figsize=(8, 3.4))
for ax, yy, lo, hi, f0, q, unidad, mult in (
        (axs[0], yb, 0.1, 0.5, fb, qb, "rpm", 60),
        (axs[1], yh, 0.8, 2.0, fh, qh, "lpm", 60)):
    P = np.abs(np.fft.rfft(yy * np.hanning(len(yy)), nfft)) ** 2
    m = (fr >= lo * 0.5) & (fr <= hi * 1.3)
    ax.plot(fr[m], P[m] / P[m].max(), "k", lw=1)
    ax.axvspan(lo, hi, color="C0", alpha=0.08)
    ax.axvline(f0, color="C3", ls="--", lw=1)
    ax.set_title(f"pico {f0:.3f} Hz = {f0 * mult:.1f} {unidad}  (q={q:.2f})", fontsize=9)
    ax.set_xlabel("frecuencia (Hz)")
for k in range(2, 9):
    if 0.8 <= k * fb <= 2.0:
        axs[1].axvspan(k * fb - 0.06, k * fb + 0.06, color="gray", alpha=0.25)
axs[0].set_ylabel("potencia normalizada")
axs[1].text(0.62, 0.92, "gris: armónicos de la\nrespiración excluidos",
            transform=axs[1].transAxes, fontsize=7, va="top")
guardar(fig, "fig4_espectro.png")


# 5. Picos de la respiración y su supresión para medir el pulso (modelo físico)
#    Respiración no senoidal (inspiración 40 % del ciclo, espiración 60 %) con
#    D = 5 mm y latido senoidal de 0,1 mm a 66 lpm, aplicados al modelo
#    A(t) = |H_s + a_d·exp(-j(θ + 4πx(t)/λ))| de la sección 4.2.
FB5, FH5 = 0.25, 1.1
lam = 299792458 / 2462e6
t = np.arange(int(30 * FS)) / FS
rng = np.random.default_rng(3)
xb = 5e-3 * signal.sawtooth(2 * np.pi * FB5 * t, width=0.4) / 2
xh = 0.1e-3 * np.sin(2 * np.pi * FH5 * t)
amp = np.abs(1 + 0.3 * np.exp(-1j * (1.0 + 4 * np.pi * (xb + xh) / lam)))
amp = amp + rng.normal(0, 2e-4, t.size)
nfft = 8192
fr = np.fft.rfftfreq(nfft, 1 / FS)


def pdb(y):
    p = np.abs(np.fft.rfft((y - y.mean()) * np.hanning(len(y)), nfft)) ** 2
    return 10 * np.log10(p / p.max() + 1e-12)


sos = signal.butter(3, [0.8, 2.0], btype="band", fs=FS, output="sos")
yp = signal.sosfiltfilt(sos, signal.detrend(amp))
fb5, _ = cv.dominant_freq(signal.sosfiltfilt(
    signal.butter(3, [0.1, 0.5], btype="band", fs=FS, output="sos"),
    signal.detrend(amp)), FS, 0.1, 0.5)
fh5, _ = cv.dominant_freq(yp, FS, 0.8, 2.0, exclude=[(k * fb5, 0.06) for k in range(2, 9)])
fh_sin, _ = cv.dominant_freq(yp, FS, 0.8, 2.0)
plt.rcParams.update({"font.size": 11})
fig, (a1, a2) = plt.subplots(2, 1, figsize=(8.6, 6.2), sharex=True)
m = (fr > 0.05) & (fr <= 2.2)
a1.plot(fr[m] * 60, pdb(amp)[m], color="#13233a", lw=1.6)
for k in range(1, 9):
    f0 = k * FB5 * 60
    a1.text(f0, 4, f"{k}×", ha="center", fontsize=9, color="#c0463a" if k > 1 else "#13233a",
            fontweight="bold")
a1.axvspan(48, 120, color="#d4a24c", alpha=0.12)
a1.text(84, -78, "banda del pulso (48–120 lpm)", ha="center", fontsize=9, color="#8a6a20")
a1.annotate("latido", xy=(FH5 * 60, pdb(amp)[np.argmin(abs(fr - FH5))]), xytext=(72, -12),
            arrowprops=dict(arrowstyle="->"), fontsize=10, color="#c0463a", fontweight="bold")
a1.set_ylim(-85, 10)
a1.set_ylabel("potencia (dB)")
a1.set_title("Antes: la respiración (15 rpm) deja picos en 1×, 2×, 3×… su ritmo",
             loc="left", fontsize=11, fontweight="bold")
p2 = pdb(yp)
a2.plot(fr[m] * 60, p2[m], color="#13233a", lw=1.6)
for k in range(2, 9):
    f0 = k * fb5
    if 0.8 <= f0 <= 2.05:
        a2.axvspan((f0 - 0.06) * 60, (f0 + 0.06) * 60, color="gray", alpha=0.3, lw=0)
a2.axvspan(0, 48, color="gray", alpha=0.12, lw=0)
a2.text(24, -25, "quitado por el\npaso banda", ha="center", fontsize=9)
a2.axvline(fh5 * 60, color="#c0463a", ls="--", lw=1.2)
a2.text(fh5 * 60 + 2, -12, f"pulso: {fh5 * 60:.0f} lpm".replace(".", ","), color="#c0463a",
        fontsize=10, fontweight="bold")
if abs(fh_sin - fh5) > 0.03:
    a2.text(fh_sin * 60, 4, f"sin borrar ganaría\nel eco ({fh_sin * 60:.0f} lpm)", ha="center",
            fontsize=9, color="#555555")
a2.set_ylim(-85, 18)
a2.set_ylabel("potencia (dB)")
a2.set_xlabel("ritmo (por minuto)")
a2.set_title("Después: paso banda 0,8–2 Hz y borrado de ±0,06 Hz en cada múltiplo (gris)",
             loc="left", fontsize=11, fontweight="bold")
a2.set_xlim(0, 132)
guardar(fig, "fig5_armonicos.png")
print(f"   respiración {fb5*60:.1f} rpm; pulso con supresión {fh5*60:.1f} lpm, "
      f"sin supresión {fh_sin*60:.1f} lpm")

# 6. Respuesta de cada subportadora en la captura real (datos/captura1_*.csv)
import csv  # noqa: E402
import json  # noqa: E402

DAT = os.path.join(AQUI, "..", "..", "datos")
T, Aa = [], []
for ln in open(os.path.join(DAT, "captura1_csi.csv")):
    p = cv.parse_line(ln.strip())
    if p:
        T.append(p[0] * 1e-6)
        Aa.append(p[2])
T, Aa = np.array(T), np.array(Aa)
est = list(csv.DictReader(open(os.path.join(DAT, "captura1_estados.csv"))))
td = np.array([float(e["t_dispositivo"]) for e in est])
st = [e["estado"] for e in est]
K = np.where(cv.VALID_SC < 32, cv.VALID_SC, cv.VALID_SC - 64)   # índice k de cada columna


def tramos(nombre, minimo):
    r, ini = [], None
    for i, s in enumerate(st + [None]):
        tt = td[min(i, len(td) - 1)]
        if s == nombre and ini is None:
            ini = tt
        elif s != nombre and ini is not None:
            if tt - ini >= minimo:
                r.append((ini, tt))
            ini = None
    return r


def ventana(a, b):
    m = (T >= a) & (T <= b)
    return cv.resample(T[m], Aa[m], FS, b - a)


def var_banda(x, lo, hi):
    sos = signal.butter(3, [lo, hi], btype="band", fs=FS, output="sos")
    y = signal.sosfiltfilt(sos, signal.detrend(cv.hampel(x), axis=0), axis=0)
    return y.std(0) / x.mean(0)


def var_mov(x):
    sos = signal.butter(3, 2.0, btype="high", fs=FS, output="sos")
    h = signal.sosfilt(sos, x - x[0], axis=0)[int(2 * FS):]
    return h.std(0) / x.mean(0)


vac = [ventana(a, b) for a, b in tramos("VACÍO", 8)]
qui = [ventana(a, b) for a, b in tramos("PERSONA QUIETA", 15)]
mov = [ventana(a, min(b, a + 6)) for a, b in tramos("MOVIMIENTO", 2)]
r_resp = np.mean([var_banda(x, 0.1, 0.5) for x in qui], 0) / \
    np.mean([var_banda(x, 0.1, 0.5) for x in vac], 0)
r_mov = np.mean([var_mov(x) for x in mov], 0) / np.mean([var_mov(x) for x in vac], 0)
amp_media = Aa.mean(0)
o = np.argsort(K)
fig, axs = plt.subplots(3, 1, figsize=(8.6, 6.8), sharex=True)
for ax, v, tit, col in ((axs[0], amp_media, "amplitud media (sin unidades)", "#6b7683"),
                        (axs[1], r_resp, "respiración: variación con persona / sala vacía",
                         "#d4a24c"),
                        (axs[2], r_mov, "movimiento: variación con movimiento / sala vacía",
                         "#13233a")):
    ax.bar(K[o], v[o], color=col, width=0.8)
    ax.axvspan(-0.5, 0.5, color="#c0463a", alpha=0.15)
    ax.set_title(tit, loc="left", fontsize=10.5, fontweight="bold")
    for g in (-26.5, 26.5):
        ax.axvline(g, color="gray", lw=0.8, ls=":")
for ax in axs[1:]:
    ax.axhline(1, color="gray", lw=1, ls="--")
axs[0].text(0, amp_media.max() * 0.5, "DC\n(k=0)", ha="center", fontsize=8, color="#c0463a")
axs[2].set_xlabel("subportadora k  (52 útiles: −26…−1 y +1…+26)")
axs[2].set_xlim(-28, 28)
guardar(fig, "fig6_subportadoras.png")


def grupo(r, cond):
    return float(r[cond].mean())


ext = np.abs(K) >= 14
cen = np.abs(K) <= 9
res = {
    "n_tramas": int(len(T)),
    "duracion_s": float(T[-1] - T[0]),
    "tramas_s": float(len(T) / (T[-1] - T[0])),
    "amp_min_k": int(K[np.argmin(amp_media)]), "amp_min": float(amp_media.min()),
    "amp_max_k": int(K[np.argmax(amp_media)]), "amp_max": float(amp_media.max()),
    "resp_ext": grupo(r_resp, ext), "resp_cen": grupo(r_resp, cen),
    "resp_max_k": int(K[np.argmax(r_resp)]), "resp_max": float(r_resp.max()),
    "mov_ext": grupo(r_mov, ext), "mov_cen": grupo(r_mov, cen),
    "quieta_s": float(sum(b - a for a, b in tramos("PERSONA QUIETA", 15))),
    "vacio_s": float(sum(b - a for a, b in tramos("VACÍO", 8))),
    "n_mov": len(mov),
}
json.dump(res, open(os.path.join(AQUI, "subportadoras.json"), "w"), indent=1)
print("  ", {k: round(v, 2) if isinstance(v, float) else v for k, v in res.items()})
