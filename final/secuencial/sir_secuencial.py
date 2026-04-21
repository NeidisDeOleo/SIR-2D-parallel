"""
sir_secuencial.py — Modelo SIR 2-D Monte-Carlo (versión SECUENCIAL)
═══════════════════════════════════════════════════════════════════════
Estados por celda:
  S = 0  Susceptible
  I = 1  Infectado
  R = 2  Recuperado

Reglas de transición (por día):
  S → I  si tiene ≥1 vecino I  y  U(0,1) < P_INF
  I → R  si  U(0,1) < P_REC
  I → S  (muerte, celda vacía)  si  U(0,1) < P_MUE  (y no se recuperó)

Vecindad: Moore 8-conectada con bordes fijos (celdas fuera = no infectadas).
"""

import numpy as np
import time

# ── Parámetros del modelo ──────────────────────────────────────────────────
P_INF = 0.25    # prob. de contagio por vecino infectado
P_REC = 0.05    # prob. diaria de recuperación
P_MUE = 0.002   # prob. diaria de muerte (→ S vacío)
SEED  = 42

S, I, R = 0, 1, 2


# ── Inicialización ─────────────────────────────────────────────────────────
def inicializar(N: int, n_focos: int = 10, semilla: int = SEED) -> np.ndarray:
    """Crea grilla N×N con todo S y n_focos infectados aleatorios."""
    rng  = np.random.default_rng(semilla)
    grid = np.zeros((N, N), dtype=np.int8)
    filas = rng.integers(0, N, size=n_focos)
    cols  = rng.integers(0, N, size=n_focos)
    grid[filas, cols] = I
    return grid


# ── Contar vecinos infectados (vectorizado) ────────────────────────────────
def _vecinos_infectados(grid: np.ndarray) -> np.ndarray:
    """Suma de celdas vecinas con estado I (ventana 3×3, bordes fijos)."""
    inf = (grid == I).astype(np.int8)
    cuenta = np.zeros_like(inf)
    for dr in (-1, 0, 1):
        for dc in (-1, 0, 1):
            if dr == 0 and dc == 0:
                continue
            desplazado = np.roll(np.roll(inf, dr, axis=0), dc, axis=1)
            # Bordes fijos: anular el wrap-around
            if dr == 1:  desplazado[0,  :] = 0
            if dr == -1: desplazado[-1, :] = 0
            if dc == 1:  desplazado[:,  0] = 0
            if dc == -1: desplazado[:, -1] = 0
            cuenta += desplazado
    return cuenta


# ── Un paso del modelo ─────────────────────────────────────────────────────
def paso(grid: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    N      = grid.shape[0]
    nueva  = grid.copy()
    r_vals = rng.random((N, N))
    vecinos = _vecinos_infectados(grid)

    # S → I
    mask_si = (grid == S) & (vecinos > 0) & (r_vals < P_INF)
    # I → R
    mask_ir = (grid == I) & (r_vals < P_REC)
    # I → S (muerte)
    mask_im = (grid == I) & ~mask_ir & (r_vals < P_REC + P_MUE)

    nueva[mask_si] = I
    nueva[mask_ir] = R
    nueva[mask_im] = S
    return nueva


# ── Estadísticas del día ───────────────────────────────────────────────────
def estadisticas(grid: np.ndarray):
    return (int(np.sum(grid == S)),
            int(np.sum(grid == I)),
            int(np.sum(grid == R)))


def calcular_r0(i_prev: int, nuevos_i: int) -> float:
    return round(nuevos_i / i_prev, 4) if i_prev > 0 else 0.0


# ── Simulación completa ───────────────────────────────────────────────────
def simular(N: int = 100, dias: int = 365, semilla: int = SEED,
            guardar_frames: bool = False):
    """
    Retorna:
      historico       — lista de (dia, S, I, R, nuevos_I, R0)
      infectados_acum — total acumulado de infecciones
      tiempo_s        — tiempo de ejecución en segundos
      frames          — lista de copias del grid (vacía si guardar_frames=False)
    """
    rng  = np.random.default_rng(semilla)
    grid = inicializar(N, semilla=semilla)

    s0, i0, r0v = estadisticas(grid)
    historico        = [(0, s0, i0, r0v, i0, 0.0)]
    infectados_acum  = i0
    frames           = [grid.copy()] if guardar_frames else []

    t0 = time.perf_counter()

    for dia in range(1, dias + 1):
        _, i_prev, _ = estadisticas(grid)
        grid = paso(grid, rng)
        s, i_curr, rv = estadisticas(grid)

        # Nuevos infectados = celdas que hoy son I y ayer eran S
        nuevos_i = max(0, i_curr - i_prev)
        infectados_acum += nuevos_i
        historico.append((dia, s, i_curr, rv, nuevos_i,
                          calcular_r0(i_prev, nuevos_i)))

        if guardar_frames:
            frames.append(grid.copy())

    return historico, infectados_acum, time.perf_counter() - t0, frames


# ── Ejecución directa ─────────────────────────────────────────────────────
if __name__ == "__main__":
    print("SIR Secuencial — N=200, 365 días")
    hist, acum, t, _ = simular(N=200, dias=365)
    print(f"  Tiempo          : {t:.3f} s")
    print(f"  Infectados acum : {acum:,}")
    d = hist[-1]
    print(f"  Día 365         : S={d[1]:,}  I={d[2]:,}  R={d[3]:,}  R0={d[5]}")
