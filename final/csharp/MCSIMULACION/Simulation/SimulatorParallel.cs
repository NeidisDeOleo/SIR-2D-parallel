using System;
using System.Threading;
using System.Threading.Tasks;
using System.Collections.Generic;
using MCSIMULACION.Models;

namespace MCSIMULACION.Simulation
{
    /// <summary>
    /// Simulador SIR paralelo — divide la grilla en bloques de filas (ghost-cells)
    /// y usa Parallel.For con ThreadLocal&lt;Random&gt; para evitar contención.
    ///
    /// CORRECCIONES respecto al código original:
    ///   1. Nombre corregido: SimulatorParallel (no "Parallelo").
    ///   2. Ghost-cells: cada bloque lee las filas adyacentes sin escribirlas.
    ///   3. ThreadLocal&lt;Random&gt; con semillas diferentes → sin contención.
    ///   4. Reducción paralela de S/I/R con Interlocked.Add.
    ///   5. Cálculo de R0 y retorno del histórico completo.
    /// </summary>
    public static class SimulatorParallel      // ← nombre correcto (sin 'o')
    {
        /// <summary>
        /// Ejecuta la simulación en paralelo.
        /// </summary>
        /// <param name="grid">Grilla inicial.</param>
        /// <param name="dias">Número de días.</param>
        /// <param name="nThreads">Grado de paralelismo.</param>
        /// <returns>
        ///   (historico de (día,S,I,R,nuevosI,R0), infectados acumulados, frames).
        /// </returns>
        public static (
            List<(int dia, int s, int i, int r, int nuevosI, double r0)> historico,
            long infectadosAcum,
            List<int[,]> frames
        )
        Run(int[,] grid, int dias, int nThreads, bool guardarFrames = false)
        {
            int N = grid.GetLength(0);
            var nueva = new int[N, N];

            // ── ThreadLocal RNG — semilla diferente por hilo ───────────────
            var tlRand = new ThreadLocal<Random>(
                () => new Random(Environment.CurrentManagedThreadId * 1337 + 42));

            // ── División de filas en bloques ───────────────────────────────
            int[] bloqueInicio = new int[nThreads];
            int[] bloqueFin    = new int[nThreads];
            int   base_        = N / nThreads;
            int   resto        = N % nThreads;
            int   fila         = 0;
            for (int t = 0; t < nThreads; t++)
            {
                bloqueInicio[t] = fila;
                fila           += base_ + (t < resto ? 1 : 0);
                bloqueFin[t]   = fila;
            }

            var options = new ParallelOptions { MaxDegreeOfParallelism = nThreads };

            // ── Histórico ──────────────────────────────────────────────────
            var historico       = new List<(int, int, int, int, int, double)>();
            var frames          = new List<int[,]>();
            long infectadosAcum = 0;

            var (s0, i0, r0v) = Grid.Estadisticas(grid, N);
            historico.Add((0, s0, i0, r0v, i0, 0.0));
            infectadosAcum += i0;
            if (guardarFrames) frames.Add(Clonar(grid, N));

            for (int d = 1; d <= dias; d++)
            {
                var (_, iPrev, _) = Grid.Estadisticas(grid, N);

                // ── Reducción paralela: contadores parciales ───────────────
                int totalS = 0, totalI = 0, totalR = 0;

                Parallel.For(0, nThreads, options, t =>
                {
                    var rand = tlRand.Value!;
                    int fi   = bloqueInicio[t];
                    int ff   = bloqueFin[t];

                    int localS = 0, localI = 0, localR = 0;

                    // Ghost-cells: leer fi-1 y ff (solo lectura, sin escribir)
                    for (int i = fi; i < ff; i++)
                        for (int j = 0; j < N; j++)
                        {
                            int sig = Transicion(grid, i, j, N, rand);
                            nueva[i, j] = sig;

                            // Reducción local (sin Interlocked dentro del hot-loop)
                            if      (sig == Grid.S) localS++;
                            else if (sig == Grid.I) localI++;
                            else                    localR++;
                        }

                    // Un solo Interlocked.Add por bloque (no por celda)
                    Interlocked.Add(ref totalS, localS);
                    Interlocked.Add(ref totalI, localI);
                    Interlocked.Add(ref totalR, localR);
                });

                // Swap de buffers
                (grid, nueva) = (nueva, grid);

                int nuevosI    = Math.Max(0, totalI - iPrev);
                double r0Dia   = iPrev > 0 ? (double)nuevosI / iPrev : 0.0;
                infectadosAcum += nuevosI;
                historico.Add((d, totalS, totalI, totalR, nuevosI, Math.Round(r0Dia, 4)));

                if (guardarFrames) frames.Add(Clonar(grid, N));
            }

            return (historico, infectadosAcum, frames);
        }

        // ── Regla de transición (idéntica al secuencial) ───────────────────
        private static int Transicion(int[,] grid, int i, int j, int N, Random rand)
        {
            int estado  = grid[i, j];
            double r    = rand.NextDouble();
            int vecinos = Grid.ContarVecinosInfectados(grid, i, j, N);

            if (estado == Grid.S && vecinos > 0 && r < Grid.P_INF) return Grid.I;
            if (estado == Grid.I && r < Grid.P_REC)                return Grid.R;
            if (estado == Grid.I && r < Grid.P_REC + Grid.P_MUE)  return Grid.S;
            return estado;
        }

        private static int[,] Clonar(int[,] src, int N)
        {
            var dst = new int[N, N];
            Array.Copy(src, dst, src.Length);
            return dst;
        }
    }
}
