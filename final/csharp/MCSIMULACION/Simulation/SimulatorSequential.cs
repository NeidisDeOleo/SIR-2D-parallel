using System;
using MCSIMULACION.Models;

namespace MCSIMULACION.Simulation
{
    /// <summary>
    /// Simulador SIR secuencial — actualiza la grilla día a día en un solo hilo.
    /// </summary>
    public static class SimulatorSequential
    {
        private static readonly Random _rand = new Random(42);

        /// <summary>
        /// Ejecuta la simulación y retorna el histórico de estadísticas diarias.
        /// </summary>
        /// <param name="grid">Grilla inicial (se modifica in-place por swap).</param>
        /// <param name="dias">Número de días a simular.</param>
        /// <param name="guardarFrames">Si true, devuelve lista de snapshots.</param>
        /// <returns>
        ///   Lista de (día, S, I, R, nuevosI, R0),
        ///   infectados acumulados,
        ///   frames opcionales.
        /// </returns>
        public static (
            System.Collections.Generic.List<(int dia, int s, int i, int r, int nuevosI, double r0)> historico,
            long infectadosAcum,
            System.Collections.Generic.List<int[,]> frames
        )
        Run(int[,] grid, int dias, bool guardarFrames = false)
        {
            int N = grid.GetLength(0);
            var nueva = new int[N, N];
            var historico = new System.Collections.Generic.List<(int, int, int, int, int, double)>();
            var frames    = new System.Collections.Generic.List<int[,]>();
            long infectadosAcum = 0;

            var (s0, i0, r0v) = Grid.Estadisticas(grid, N);
            historico.Add((0, s0, i0, r0v, i0, 0.0));
            infectadosAcum += i0;
            if (guardarFrames) frames.Add(Clonar(grid, N));

            for (int d = 1; d <= dias; d++)
            {
                var (_, iPrev, _) = Grid.Estadisticas(grid, N);

                // Actualizar cada celda
                for (int i = 0; i < N; i++)
                    for (int j = 0; j < N; j++)
                        nueva[i, j] = Transicion(grid, i, j, N, _rand);

                // Swap de buffers
                (grid, nueva) = (nueva, grid);

                var (s, iCurr, rv) = Grid.Estadisticas(grid, N);
                int nuevosI = Math.Max(0, iCurr - iPrev);
                double r0Dia = iPrev > 0 ? (double)nuevosI / iPrev : 0.0;
                infectadosAcum += nuevosI;
                historico.Add((d, s, iCurr, rv, nuevosI, Math.Round(r0Dia, 4)));

                if (guardarFrames) frames.Add(Clonar(grid, N));
            }

            return (historico, infectadosAcum, frames);
        }

        // ── Regla de transición de una celda ──────────────────────────────
        private static int Transicion(int[,] grid, int i, int j, int N, Random rand)
        {
            int estado   = grid[i, j];
            double r     = rand.NextDouble();
            int vecinos  = Grid.ContarVecinosInfectados(grid, i, j, N);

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
