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
from scipy.special import jv

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "csi_rx", "tools"))
import csi_viewer as cv  # noqa: E402

FS = 50.0
LAM = 3e8 / 2.462e9  # canal 11


def guardar(fig, nombre):
    fig.tight_layout()
    fig.savefig(os.path.join(AQUI, nombre), dpi=110, bbox_inches="tight")
    plt.close(fig)
    print("ok", nombre)


# 1. Amplitud de la fundamental y armónicos frente al desplazamiento
D = np.linspace(0, 12e-3, 400)
beta = 4 * np.pi * D / LAM
fig, ax = plt.subplots(figsize=(7, 3.6))
for n, c in ((1, "C0"), (2, "C1"), (3, "C2")):
    ax.plot(D * 1e3, np.abs(jv(n, beta)), c, label=f"|J{n}(β)|  ({n}·f)")
for d, txt in ((0.2e-3, "latido\n0,2 mm"), (5e-3, "respiración\n5 mm")):
    ax.axvline(d * 1e3, color="gray", ls=":")
    ax.text(d * 1e3 + 0.15, 0.36, txt, fontsize=8, color="gray")
ax.set_xlabel("desplazamiento del pecho D (mm)")
ax.set_ylabel("amplitud relativa")
ax.set_title("Fundamental y armónicos en la amplitud CSI (canal 11, λ = 12,19 cm)")
ax.legend(fontsize=8)
guardar(fig, "fig1_bessel.png")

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

# 3. PCA: modelo físico de la sección 2 (θk0 aleatorio por subportadora)
N = 1500
t = np.arange(N) / FS
s = np.sin(2 * np.pi * 0.25 * t)
BETA = 4 * np.pi * 5e-3 / LAM
SOS_B = signal.butter(3, [0.1, 0.5], btype="band", fs=FS, output="sos")


def corr(v):
    return abs(np.corrcoef(v, s)[0, 1])


def escenario(seed, sigma):
    r = np.random.default_rng(seed)
    th = r.uniform(0, 2 * np.pi, 52)
    A = 1 + 0.3 * np.cos(th[None, :] + BETA * s[:, None]) + r.normal(0, sigma, (N, 52))
    return th, signal.sosfiltfilt(SOS_B, signal.detrend(A, axis=0), axis=0)


th, Xf = escenario(3, 0.3)
kc = int(np.argmin(np.abs(np.sin(th))))
trazas = (("subportadora «ciega» (k=%d)" % kc, Xf[:, kc], "C1"),
          ("media simple de las 52", Xf.mean(axis=1), "C0"),
          ("primera componente principal", cv.first_pc(Xf), "C2"))
sigmas = [0.05, 0.1, 0.2, 0.3, 0.45, 0.6, 0.8, 1.0, 1.5]
curvas = {"mejor subportadora (oráculo)": [], "media simple": [], "PCA": []}
for sg in sigmas:
    vals = []
    for seed in range(20):
        th_s, X_s = escenario(seed, sg)
        vals.append((corr(X_s[:, int(np.argmax(np.abs(np.sin(th_s))))]),
                     corr(X_s.mean(axis=1)), corr(cv.first_pc(X_s))))
    for (k, _), v in zip(curvas.items(), np.median(vals, axis=0)):
        curvas[k].append(v)

fig = plt.figure(figsize=(9, 4.4))
gsp = fig.add_gridspec(3, 2, width_ratios=[1.6, 1])
for i, (lab, y, c) in enumerate(trazas):
    ax = fig.add_subplot(gsp[i, 0])
    y = y * np.sign(np.corrcoef(y, s)[0, 1] or 1)
    ax.plot(t, y / (np.std(y) + 1e-12), c, lw=0.8)
    ax.plot(t, s * np.sqrt(2), "k--", lw=0.6)
    ax.set_yticks([])
    ax.set_title(f"{lab}: correlación {corr(y):.2f}", fontsize=8, loc="left")
    if i < 2:
        ax.set_xticklabels([])
ax.set_xlabel("tiempo (s)   (línea discontinua: respiración real)")
ax = fig.add_subplot(gsp[:, 1])
for (k, v), c in zip(curvas.items(), ("C1", "C0", "C2")):
    ax.plot(sigmas, v, "o-", color=c, ms=3, label=k)
ax.set_xscale("log")
ax.set_xlabel("ruido por subportadora σ")
ax.set_ylabel("correlación con la señal real")
ax.set_ylim(0, 1.02)
ax.axvline(0.3, color="gray", ls=":")
ax.legend(fontsize=7, loc="lower left")
ax.set_title("Mediana de 20 escenarios", fontsize=9)
guardar(fig, "fig3_pca.png")
print("PCA: ciega=%.2f media=%.2f pca=%.2f" % tuple(corr(y) for _, y, _ in trazas))
for k, v in curvas.items():
    print(k, " ".join(f"{sg}:{x:.2f}" for sg, x in zip(sigmas, v)))

# 4. Espectro de respiración y pulso con exclusión de armónicos
rng = np.random.default_rng(0)
base = 20 + 10 * rng.random(52)
gb = rng.uniform(0.5, 1.5, 52)
gh = rng.uniform(0.5, 1.5, 52)
A = (base + rng.normal(0, 0.15, (N, 52))
     + 0.8 * np.outer(np.sin(2 * np.pi * 0.25 * t), gb)
     + 0.08 * np.outer(np.sin(2 * np.pi * 1.2 * t), gh))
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
