"""
sir_paralelo.py — Modelo SIR 2-D Monte-Carlo (versión PARALELA)
═══════════════════════════════════════════════════════════════════════
Estrategia de paralelización:
  • Numba @njit(parallel=True) con prange → compila la actualización
    diaria a código nativo multi-hilo (OpenMP internamente).
  • División conceptual en bloques de filas (ghost-cells) reproducida
    dentro del kernel JIT.
  • Reducción paralela de S/I/R con np.sum sobre el array resultante.

¿Por qué Numba y no multiprocessing?
  Python multiprocessing serializa (pickle) el array completo en cada
  paso (overhead O(N²) bytes de IPC), lo que hace que sea más lento que
  el secuencial para grillas medianas. Numba comparte memoria real entre
  hilos del mismo proceso, logrando speed-up genuino.

Parámetro n_threads controla NUMBA_NUM_THREADS para reproducir el
experimento de strong scaling (1, 2, 4, 8 hilos).
"""

import os
import numpy as np
import time
from numba import njit, prange, set_num_threads

from secuencial.sir_secuencial import (
    S, I, R, inicializar, estadisticas, calcular_r0, SEED,
    P_INF, P_REC, P_MUE
)

# ── Kernel JIT: un paso completo del modelo (paralelo por filas) ───────────
@njit(parallel=True, cache=True)
def _paso_kernel(grid: np.ndarray, nueva: np.ndarray,
                 p_inf: float, p_rec: float, p_mue: float,
                 semilla: int) -> None:
    """
    Actualiza grid → nueva usando prange (OpenMP).
    Cada hilo procesa un bloque de filas con ghost-cells implícitas
    (la lectura de grid[i±1,j] es segura porque solo escribimos en nueva).

    RNG ligero por celda (LCG): garantiza reproducibilidad sin colisiones
    entre hilos y sin overhead de sincronización.
    """
    N = grid.shape[0]
    for i in prange(N):                  # ← división automática en bloques
        for j in range(N):
            # LCG  xₙ₊₁ = (a·xₙ + c) mod m  — diferente semilla por celda
            rnd_state = (semilla ^ (i * 1_000_003 + j * 999_983)) & 0xFFFFFFFF
            rnd_state = (1664525 * rnd_state + 1013904223) & 0xFFFFFFFF
            r = rnd_state / 4294967295.0

            estado = grid[i, j]

            # Contar vecinos infectados (8-vecindad, bordes fijos)
            cnt = 0
            for di in range(-1, 2):
                for dj in range(-1, 2):
                    if di == 0 and dj == 0:
                        continue
                    ni = i + di
                    nj = j + dj
                    if 0 <= ni < N and 0 <= nj < N and grid[ni, nj] == I:
                        cnt += 1

            # Transiciones
            if estado == S and cnt > 0 and r < p_inf:
                nueva[i, j] = I
            elif estado == I and r < p_rec:
                nueva[i, j] = R
            elif estado == I and r < p_rec + p_mue:
                nueva[i, j] = S
            else:
                nueva[i, j] = estado


# ── Reducción paralela de estadísticas ────────────────────────────────────
@njit(parallel=True, cache=True)
def _reducir_stats(grid: np.ndarray):
    """Cuenta S, I, R en paralelo (prange con reducción automática)."""
    N  = grid.shape[0]
    s_ = np.int64(0)
    i_ = np.int64(0)
    r_ = np.int64(0)
    for idx in prange(N * N):
        v = grid[idx // N, idx % N]
        if   v == S: s_ += 1
        elif v == I: i_ += 1
        else:        r_ += 1
    return int(s_), int(i_), int(r_)


# ── Warm-up del compilador JIT ─────────────────────────────────────────────
def _warmup():
    g  = np.zeros((4, 4), dtype=np.int8)
    nv = np.empty_like(g)
    _paso_kernel(g, nv, P_INF, P_REC, P_MUE, 1)
    _reducir_stats(g)


# ── Simulación paralela completa ───────────────────────────────────────────
def simular_paralelo(N: int = 100, dias: int = 365, n_threads: int = 4,
                     semilla: int = SEED, guardar_frames: bool = False):
    """
    Retorna:
      historico       — lista de (dia, S, I, R, nuevos_I, R0)
      infectados_acum — total acumulado de infecciones
      tiempo_s        — tiempo de ejecución en segundos
      frames          — lista de copias del grid (vacía si guardar_frames=False)
    """
    set_num_threads(n_threads)
    _warmup()   # compila JIT fuera del cronómetro

    grid  = inicializar(N, semilla=semilla)
    nueva = np.empty_like(grid)

    s0, i0, r0v = estadisticas(grid)
    historico       = [(0, s0, i0, r0v, i0, 0.0)]
    infectados_acum = i0
    frames          = [grid.copy()] if guardar_frames else []

    t0 = time.perf_counter()

    for dia in range(1, dias + 1):
        _, i_prev, _ = estadisticas(grid)

        # ── Actualización paralela (kernel JIT) ──────────────────────────
        _paso_kernel(grid, nueva, P_INF, P_REC, P_MUE, semilla + dia)
        grid, nueva = nueva, grid   # swap sin copia

        # ── Reducción paralela de estadísticas ───────────────────────────
        s, i_curr, rv = _reducir_stats(grid)

        nuevos_i = max(0, i_curr - i_prev)
        infectados_acum += nuevos_i
        historico.append((dia, s, i_curr, rv, nuevos_i,
                          calcular_r0(i_prev, nuevos_i)))

        if guardar_frames:
            frames.append(grid.copy())

    return historico, infectados_acum, time.perf_counter() - t0, frames


# ── Ejecución directa ─────────────────────────────────────────────────────
if __name__ == "__main__":
    print("SIR Paralelo (Numba) — N=200, 365 días, 4 hilos")
    hist, acum, t, _ = simular_paralelo(N=200, dias=365, n_threads=4)
    print(f"  Tiempo          : {t:.3f} s")
    print(f"  Infectados acum : {acum:,}")
    d = hist[-1]
    print(f"  Día 365         : S={d[1]:,}  I={d[2]:,}  R={d[3]:,}  R0={d[5]}")
