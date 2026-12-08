#!/usr/bin/env python3
"""Figuras y métricas del póster, calculadas con las funciones reales del visor.

Genera en docs/poster/_fig/:
  linea_tiempo.png  textura 2D + z-scores + estados (80 s simulados)
  espectros.png     espectro de respiración y de pulso
  metricas.json     resultados de la prueba de Monte Carlo
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "..", "csi_rx", "tools"))
import csi_viewer as cv  # noqa: E402

SAL = os.path.join(AQUI, "_fig")
os.makedirs(SAL, exist_ok=True)

NAVY, GOLD, GRAY, LIGHT = "#13233a", "#c8902e", "#6b7683", "#d9dee5"
FS = 50.0
N_SC = cv.N_SC
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 24, "axes.titlesize": 26,
    "axes.labelsize": 24, "xtick.labelsize": 22, "ytick.labelsize": 22,
    "legend.fontsize": 22, "axes.linewidth": 2, "xtick.major.width": 2,
    "ytick.major.width": 2, "xtick.major.size": 8, "ytick.major.size": 8,
    "axes.edgecolor": "#55606c", "axes.labelcolor": "#2a3440",
    "xtick.color": "#2a3440", "ytick.color": "#2a3440",
})


def guardar(fig, nombre):
    fig.savefig(os.path.join(SAL, nombre), dpi=300, facecolor="white")
    plt.close(fig)


def modelo(t, fb, fh, rng, base, gb, gh, persona=True):
    """Mismo modelo de señal que el simulador del visor (--simulate)."""
    a = base + rng.normal(0, 0.15, (t.size, N_SC))
    if persona is True:
        persona = np.ones(t.size, bool)
    a += np.outer(persona * 0.8 * np.sin(2 * np.pi * fb * t), gb)
    a += np.outer(persona * 0.08 * np.sin(2 * np.pi * fh * t), gh)
    return a


# ------------------------------------------------------------------ 1. línea de tiempo
def linea_tiempo():
    fs_raw, T = 100.0, 80.0
    rng = np.random.default_rng(0)
    base = 20 + 10 * rng.random(N_SC)
    gb, gh = rng.uniform(0.5, 1.5, N_SC), rng.uniform(0.5, 1.5, N_SC)
    t = np.arange(int(T * fs_raw)) / fs_raw
    a = modelo(t, 0.25, 1.2, rng, base, gb, gh, persona=t > 30)
    mov = ((t > 45) & (t < 45.6)) | ((t > 60) & (t < 67))
    a[mov] += rng.normal(0, 2.5, (mov.sum(), N_SC))

    # Repetición fuera de línea del hilo Processor: rápido cada 0,1 s, lento cada 1 s
    det = cv.Detector(FS, 10, 4, 15)
    bi = None
    reg = []
    for k in range(1, int(T * 10) + 1):
        now = k / 10
        fin = np.searchsorted(t, now, side="right")
        if k % 10 == 0:
            ini = np.searchsorted(t, now - 40)
            x = cv.resample(t[ini:fin], a[ini:fin], FS, 40)
            bi = cv.breath_index(cv.hampel(x), FS) if x is not None else None
        ini = np.searchsorted(t, now - 4)
        x = cv.resample(t[ini:fin], a[ini:fin], FS, 4)
        mi = cv.motion_index(x, FS) if x is not None else None
        det.update_calibration(now, mi, bi)
        moving = det.is_moving(now, mi)
        st = det.state(now, mi, bi, moving)
        reg.append((now, det.z, det.zb, st))

    tt = np.array([r[0] for r in reg])
    zm = np.array([np.nan if r[1] is None else r[1] for r in reg])
    zr = np.array([np.nan if r[2] is None else r[2] for r in reg])
    est = [r[3] for r in reg]

    # tramos de estado
    tramos = []
    for i, s in enumerate(est):
        if not tramos or tramos[-1][2] != s:
            tramos.append([tt[i] - 0.1, tt[i], s])
        tramos[-1][1] = tt[i]

    col = {"CALIBRANDO": "#ffffff", "VACÍO": LIGHT, "PERSONA QUIETA": GOLD,
           "MOVIMIENTO": NAVY}
    fig = plt.figure(figsize=(17.4, 11.0))
    gs = fig.add_gridspec(3, 1, height_ratios=[1.1, 1.2, 0.3], hspace=0.13,
                          left=0.10, right=0.985, top=0.95, bottom=0.19)
    ax1 = fig.add_subplot(gs[0])
    ax2 = fig.add_subplot(gs[1], sharex=ax1)
    ax3 = fig.add_subplot(gs[2], sharex=ax1)

    d = a[::10] - np.median(a[(t > 15) & (t < 30)], axis=0)
    cmap = LinearSegmentedColormap.from_list("p", [NAVY, "#ffffff", GOLD])
    ax1.imshow(d.T, aspect="auto", cmap=cmap, vmin=-2, vmax=2, origin="lower",
               extent=[0, T, 0, N_SC], interpolation="nearest")
    ax1.set_ylabel("subportadora")
    ax1.set_yticks([0, 26, 52])
    ax1.set_title("Textura 2D: cambio de amplitud de las 52 subportadoras",
                  loc="left", fontweight="bold", color=NAVY, pad=14)

    ax2.semilogy(tt, np.clip(zm, 0.3, None), color=NAVY, lw=3.5, label="z de movimiento")
    ax2.semilogy(tt, np.clip(zr, 0.3, None), color=GOLD, lw=3.5, label="z de respiración")
    ax2.axhline(15, color=NAVY, ls="--", lw=2.5)
    ax2.axhline(4, color=GOLD, ls="--", lw=2.5)
    ax2.text(1, 17.5, "umbral de movimiento = 15", color=NAVY, fontsize=20)
    ax2.text(1, 4.6, "umbral de presencia = 4", color=GOLD, fontsize=20)
    ax2.set_ylim(0.3, 3000)
    ax2.set_ylabel("z (veces sobre\nla sala vacía)")
    ax2.legend(loc="upper left", frameon=False, ncol=2, bbox_to_anchor=(0, 1.02))
    ax2.grid(True, which="major", alpha=0.3, lw=1.2)

    for t0, t1, s in tramos:
        ax3.axvspan(t0, t1, color=col[s], lw=0)
    ax3.set_yticks([])
    ax3.set_xlim(0, T)
    ax3.set_xlabel("tiempo (s)")
    for ax in (ax1, ax2):
        plt.setp(ax.get_xticklabels(), visible=False)
    fig.legend(handles=[Patch(facecolor=col[s], edgecolor="#9aa3ad", label=s.capitalize()
                              if s != "VACÍO" else "Vacío")
                        for s in ("CALIBRANDO", "VACÍO", "PERSONA QUIETA", "MOVIMIENTO")],
               loc="lower center", ncol=4, frameon=False, bbox_to_anchor=(0.54, 0.0),
               handlelength=1.6, handleheight=1.1, title="Estado decidido cada 0,1 s",
               title_fontsize=22)
    guardar(fig, "linea_tiempo.png")

    def tramo(cond):
        r = [(t0, t1) for t0, t1, s in tramos if cond(s, t0, t1)]
        return r
    return {
        "mov_corto": tramo(lambda s, a_, b_: s == "MOVIMIENTO" and 44 < a_ < 50),
        "mov_largo": tramo(lambda s, a_, b_: s == "MOVIMIENTO" and 58 < a_ < 70),
        "quieta": tramo(lambda s, a_, b_: s == "PERSONA QUIETA" and a_ < 45),
        "fin_calib": tramo(lambda s, a_, b_: s == "CALIBRANDO"),
        "registros": len(reg),
    }


# ------------------------------------------------------------------ 2. Monte Carlo
def montecarlo(n=300):
    rng = np.random.default_rng(1)
    t = np.arange(int(30 * FS)) / FS
    err_b, ok_h, cerca_eco = [], [], []
    for _ in range(n):
        fb, fh = rng.uniform(0.2, 1 / 3), rng.uniform(1.0, 1.6)
        base = 20 + 10 * rng.random(N_SC)
        gb, gh = rng.uniform(0.5, 1.5, N_SC), rng.uniform(0.5, 1.5, N_SC)
        x = cv.hampel(modelo(t, fb, fh, rng, base, gb, gh))
        eb, _ = cv.dominant_freq(cv.band_signal(x, FS, 0.1, 0.5), FS, 0.1, 0.5)
        exc = [(k * eb, 0.06) for k in range(2, 9)]
        eh, _ = cv.dominant_freq(cv.band_signal(x, FS, 0.8, 2.0), FS, 0.8, 2.0, exc)
        err_b.append(abs(eb - fb) * 60)
        ok_h.append(eh is not None and abs(eh - fh) * 60 <= 3)
        cerca_eco.append(min(abs(fh - k * fb) for k in range(2, 9)) < 0.06)
    err_b, ok_h, cerca_eco = map(np.array, (err_b, ok_h, cerca_eco))
    return {
        "n": n,
        "resp_err_medio": float(err_b.mean()),
        "resp_err_max": float(err_b.max()),
        "resp_ok1": float(np.mean(err_b <= 1) * 100),
        "pulso_ok3": float(ok_h.mean() * 100),
        "pulso_ok3_lejos": float(ok_h[~cerca_eco].mean() * 100),
        "pulso_ok3_cerca": float(ok_h[cerca_eco].mean() * 100),
        "frac_cerca": float(cerca_eco.mean() * 100),
    }


# ------------------------------------------------------------------ 3. espectros
def espectros():
    rng = np.random.default_rng(0)
    t = np.arange(int(30 * FS)) / FS
    base = 20 + 10 * rng.random(N_SC)
    gb, gh = rng.uniform(0.5, 1.5, N_SC), rng.uniform(0.5, 1.5, N_SC)
    x = cv.hampel(modelo(t, 0.25, 1.1, rng, base, gb, gh))
    yb = cv.band_signal(x, FS, 0.1, 0.5)
    yh = cv.band_signal(x, FS, 0.8, 2.0)
    fb, _ = cv.dominant_freq(yb, FS, 0.1, 0.5)
    fh, _ = cv.dominant_freq(yh, FS, 0.8, 2.0, [(k * fb, 0.06) for k in range(2, 9)])
    nfft = 8192
    fr = np.fft.rfftfreq(nfft, 1 / FS)

    def P(y):
        p = np.abs(np.fft.rfft(y * np.hanning(len(y)), nfft)) ** 2
        return p / p.max()

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(17.4, 5.6),
                                 gridspec_kw={"width_ratios": [1, 1.35], "wspace": 0.18})
    fig.subplots_adjust(left=0.06, right=0.99, top=0.88, bottom=0.22)
    m = (fr >= 0.05) & (fr <= 0.6)
    a1.fill_between(fr[m] * 60, P(yb)[m], color=NAVY, alpha=0.12)
    a1.plot(fr[m] * 60, P(yb)[m], color=NAVY, lw=4)
    a1.axvline(fb * 60, color=GOLD, ls="--", lw=3)
    a1.text(fb * 60 + 1.5, 0.82, f"{fb * 60:.0f} rpm", color=GOLD, fontsize=26,
            fontweight="bold")
    a1.set_title("Respiración", loc="left", fontweight="bold", color=NAVY)
    a1.set_xlabel("respiraciones por minuto")
    a1.set_ylabel("energía (norm.)")

    m = (fr >= 0.75) & (fr <= 2.05)
    a2.axvspan(48, 120, color="#eef1f5", lw=0)
    for k in range(2, 9):
        f0 = k * fb
        if 0.8 <= f0 <= 2.0:
            a2.axvspan((f0 - 0.06) * 60, (f0 + 0.06) * 60, color="#c9ced5", lw=0)
            a2.text(f0 * 60, 1.04, f"{k}×", ha="center", color=GRAY, fontsize=22,
                    fontweight="bold")
    a2.plot(fr[m] * 60, P(yh)[m], color=NAVY, lw=4)
    a2.axvline(fh * 60, color=GOLD, ls="--", lw=3)
    a2.text(fh * 60 + 7, 0.62, f"pulso: {fh * 60:.0f} lpm".replace(".", ","),
            color=GOLD, fontsize=26, fontweight="bold")
    a2.set_title("Pulso", loc="left",
                 fontweight="bold", color=NAVY)
    a2.set_xlabel("latidos por minuto")
    a2.set_xlim(45, 123)
    for ax in (a1, a2):
        ax.set_ylim(0, 1.15)
        ax.set_yticks([0, 0.5, 1])
        ax.spines[["top", "right"]].set_visible(False)
    a2.set_yticklabels([])
    guardar(fig, "espectros.png")
    return {"fb": fb * 60, "fh": fh * 60}


if __name__ == "__main__":
    met = {"linea": linea_tiempo(), "mc": montecarlo(), "esp": espectros()}
    with open(os.path.join(SAL, "metricas.json"), "w") as f:
        json.dump(met, f, indent=1, ensure_ascii=False)
    print(json.dumps(met, indent=1, ensure_ascii=False))
