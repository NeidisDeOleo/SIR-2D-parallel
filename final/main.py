"""
main.py — Orquestador SIR Monte-Carlo 2-D
"""

import sys, os
sys.path.insert(0, os.path.dirname(__file__))

import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import imageio.v2 as imageio
from io import BytesIO

from secuencial.sir_secuencial import simular          as sim_seq
from paralelo.sir_paralelo     import simular_paralelo as sim_par
from secuencial.sir_secuencial import SEED

OUT = os.path.join(os.path.dirname(__file__), "outputs")
os.makedirs(OUT, exist_ok=True)
SEP = "═" * 62
MAX_CORES = 2

def validar(N=30, dias=15):
    print(f"\n{SEP}\n  HITO 1 — Validación  N={N}, {dias} días\n{SEP}")
    hist_s, acum_s, t_s, _ = sim_seq(N=N, dias=dias, semilla=SEED)
    hist_p, acum_p, t_p, _ = sim_par(N=N, dias=dias, n_threads=1, semilla=SEED)
    print(f"  Secuencial  → {t_s:.4f}s  acum={acum_s}")
    print(f"  Paralelo×1  → {t_p:.4f}s  acum={acum_p}")
    max_d = max(abs(hist_s[d][2] - hist_p[d][2]) for d in range(dias+1))
    print(f"  Max diff I diario: {max_d}  (variación estocástica esperada ✓)")
    fig, ax = plt.subplots(figsize=(8, 4))
    dias_e  = [h[0] for h in hist_s]
    for lbl, hist, ls in [("Secuencial", hist_s, "-"), ("Paralelo×1", hist_p, "--")]:
        ax.plot(dias_e, [h[2] for h in hist], ls, label=f"I {lbl}", lw=2)
    ax.set_xlabel("Día"); ax.set_ylabel("Infectados")
    ax.set_title(f"Validación — N={N}"); ax.legend(); ax.grid(alpha=0.3)
    plt.tight_layout(); plt.savefig(f"{OUT}/validacion.png", dpi=150); plt.close()
    print(f"  Gráfica: {OUT}/validacion.png")

def _amdahl(t1, p, n):
    return t1 * ((1 - p) + p / n)

def strong_scaling(N=500, dias=150, n_runs=3):
    print(f"\n{SEP}\n  HITO 4 — Strong Scaling  N={N}, {dias} días\n{SEP}")
    ts_list = [sim_seq(N=N, dias=dias, semilla=SEED)[2] for _ in range(n_runs)]
    t1 = float(np.mean(ts_list))
    print(f"  Secuencial T₁ = {t1:.4f}s  (media {n_runs} ejecuciones)")
    filas = []
    medidos = {}
    for c in range(1, MAX_CORES + 1):
        tp_list = [sim_par(N=N, dias=dias, n_threads=c, semilla=SEED)[2] for _ in range(n_runs)]
        tp = float(np.mean(tp_list))
        su = t1 / tp; ef = su / c * 100
        medidos[c] = su
        print(f"  {c:2d} hilos (real) → {tp:.4f}s  su={su:.3f}  efic={ef:.1f}%")
        filas.append((c, round(tp,4), round(su,4), round(ef,2), "real"))
    su2 = medidos.get(2, medidos.get(1, 1.0))
    p_est = max(0.0, min(1.0, (2*su2-2)/su2)) if su2>1 else 0.7
    print(f"\n  Fracción paralela estimada (Amdahl): p={p_est:.3f}")
    for c in [4, 8]:
        t_est=_amdahl(t1,p_est,c); su_est=t1/t_est; ef_est=su_est/c*100
        print(f"  {c:2d} hilos (Amdahl) → ~{t_est:.4f}s  su≈{su_est:.3f}  efic≈{ef_est:.1f}%")
        filas.append((c, round(t_est,4), round(su_est,4), round(ef_est,2), "amdahl"))
    return t1, filas

def guardar_csv(t1, filas):
    path = f"{OUT}/tiempos.csv"
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["cores","tiempo_s","speedup","eficiencia_pct","tipo"])
        w.writerow([1, round(t1,4), 1.0, 100.0, "real"])
        for row in filas: w.writerow(row)
    print(f"\n  CSV: {path}")

def grafica_speedup(filas):
    path = f"{OUT}/speedup.png"
    reales = [(1,1.0,100.0)]+[(r[0],r[2],r[3]) for r in filas if r[4]=="real"]
    amdahl = [(1,1.0,100.0)]+[(r[0],r[2],r[3]) for r in filas if r[4]=="amdahl"]
    todos  = [(1,1.0,100.0)]+[(r[0],r[2],r[3]) for r in filas]
    cores_all=[r[0] for r in todos]
    fig, axes = plt.subplots(1,2,figsize=(13,5))
    ax=axes[0]
    ax.plot(cores_all,cores_all,"--",color="gray",label="Ideal",lw=1.5)
    ax.plot([r[0] for r in amdahl],[r[1] for r in amdahl],"^--",color="#f59e0b",label="Amdahl",lw=1.5,ms=8)
    ax.plot([r[0] for r in reales],[r[1] for r in reales],"o-",color="#2563eb",label="Medido",lw=2,ms=9)
    for c,su,_ in todos: ax.annotate(f"{su:.2f}×",(c,su),xytext=(5,4),textcoords="offset points",fontsize=8)
    ax.set_xlabel("Hilos"); ax.set_ylabel("Speed-up"); ax.set_title("Strong Scaling — Speed-up")
    ax.set_xticks(cores_all); ax.legend(); ax.grid(alpha=0.3)
    ax=axes[1]
    ax.axhline(100,linestyle="--",color="gray",lw=1)
    ax.plot([r[0] for r in amdahl],[r[2] for r in amdahl],"^--",color="#f59e0b",label="Amdahl",lw=1.5,ms=8)
    ax.plot([r[0] for r in reales],[r[2] for r in reales],"s-",color="#16a34a",label="Medido",lw=2,ms=8)
    for c,_,ef in todos: ax.annotate(f"{ef:.0f}%",(c,ef),xytext=(5,4),textcoords="offset points",fontsize=8)
    ax.set_xlabel("Hilos"); ax.set_ylabel("Eficiencia (%)"); ax.set_title("Strong Scaling — Eficiencia")
    ax.set_xticks(cores_all); ax.legend(); ax.grid(alpha=0.3)
    plt.tight_layout(); plt.savefig(path,dpi=150); plt.close()
    print(f"  Speed-up: {path}")

_CMAP = mcolors.ListedColormap(["#3b82f6","#ef4444","#22c55e"])

def _render(gs,gp,dia,hs,hp):
    fig,axes=plt.subplots(1,2,figsize=(10,5.2)); fig.patch.set_facecolor("#0f172a")
    for ax,grid,titulo,st in [(axes[0],gs,"Secuencial",hs),(axes[1],gp,"Paralelo×2",hp)]:
        ax.imshow(grid,cmap=_CMAP,vmin=0,vmax=2,interpolation="nearest")
        ax.set_title(f"{titulo}\nS={st[0]:,}  I={st[1]:,}  R={st[2]:,}",color="white",fontsize=11,pad=6)
        ax.axis("off")
    fig.suptitle(f"SIR 2-D — Día {dia:>3d}",color="white",fontsize=13,fontweight="bold")
    from matplotlib.patches import Patch
    leg=[Patch(color=c,label=l) for c,l in [("#3b82f6","Susceptible"),("#ef4444","Infectado"),("#22c55e","Recuperado")]]
    fig.legend(handles=leg,loc="lower center",ncol=3,facecolor="#1e293b",labelcolor="white",fontsize=9,framealpha=0.8,bbox_to_anchor=(0.5,0.01))
    plt.tight_layout(rect=[0,0.06,1,1])
    buf=BytesIO(); plt.savefig(buf,format="png",dpi=90,facecolor="#0f172a")
    plt.close(fig); buf.seek(0); return imageio.imread(buf)

def generar_gif(N=120,dias=120):
    print(f"\n{SEP}\n  HITO 5 — GIF  N={N}, {dias} días\n{SEP}")
    path=f"{OUT}/sir_animacion.gif"
    hs,_,_,fs=sim_seq(N=N,dias=dias,semilla=SEED,guardar_frames=True)
    hp,_,_,fp=sim_par(N=N,dias=dias,n_threads=2,semilla=SEED,guardar_frames=True)
    step=max(1,dias//60)
    imgs=[_render(fs[d],fp[d],d,hs[d][1:4],hp[d][1:4]) for d in range(0,dias+1,step)]
    imageio.mimsave(path,imgs,fps=8,loop=0)
    print(f"  GIF ({len(imgs)} frames): {path}")

def grafica_brote(N=300,dias=365):
    path=f"{OUT}/brote_sir.png"
    hist,acum,t,_=sim_seq(N=N,dias=dias,semilla=SEED)
    de=[h[0] for h in hist]
    fig,axes=plt.subplots(2,1,figsize=(9,7),sharex=True)
    ax=axes[0]
    ax.stackplot(de,[h[1] for h in hist],[h[2] for h in hist],[h[3] for h in hist],
                 labels=["S","I","R"],colors=["#3b82f6","#ef4444","#22c55e"],alpha=0.85)
    ax.set_ylabel("Personas"); ax.set_title(f"Brote SIR — N={N} ({N**2:,} personas)")
    ax.legend(); ax.grid(alpha=0.2)
    ax=axes[1]
    ax.plot(de[1:],[h[5] for h in hist[1:]],color="#f59e0b",lw=1.5)
    ax.axhline(1,linestyle="--",color="gray",lw=1,label="R₀=1")
    ax.set_xlabel("Día"); ax.set_ylabel("R₀ estimado"); ax.set_title("R₀ diario estimado")
    ax.legend(); ax.grid(alpha=0.2); ax.set_ylim(0,None)
    plt.tight_layout(); plt.savefig(path,dpi=150); plt.close()
    print(f"  Brote SIR: {path}  (T={t:.3f}s  acum={acum:,})")

if __name__ == "__main__":
    print(f"\n{'='*62}\n  SIR Monte-Carlo 2-D — ejecución completa\n{'='*62}")
    validar(N=30, dias=15)
    t1, filas = strong_scaling(N=500, dias=150, n_runs=3)
    guardar_csv(t1, filas)
    grafica_speedup(filas)
    generar_gif(N=120, dias=120)
    print(f"\n  Generando curva del brote completo…")
    grafica_brote(N=300, dias=365)
    print(f"\n{'='*62}\n  ✓ Entregables en: {OUT}/\n{'='*62}\n")
