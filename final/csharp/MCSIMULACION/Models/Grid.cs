using System;

namespace MCSIMULACION.Models
{
    /// <summary>
    /// Constantes de estado y utilidades de grilla 2-D para el modelo SIR.
    /// </summary>
    public static class Grid
    {
        // ── Estados de celda ───────────────────────────────────────────────
        public const int S = 0;   // Susceptible
        public const int I = 1;   // Infectado
        public const int R = 2;   // Recuperado

        // ── Parámetros del modelo ──────────────────────────────────────────
        public const double P_INF = 0.25;    // prob. contagio por vecino
        public const double P_REC = 0.05;    // prob. recuperación diaria
        public const double P_MUE = 0.002;   // prob. muerte (→ S vacío)

        /// <summary>
        /// Inicializa una grilla N×N con todo S y n_focos infectados aleatorios.
        /// </summary>
        public static int[,] Inicializar(int N, int nFocos = 10, int semilla = 42)
        {
            var grid = new int[N, N];
            var rand = new Random(semilla);

            // Todo susceptible
            for (int i = 0; i < N; i++)
                for (int j = 0; j < N; j++)
                    grid[i, j] = S;

            // Focos iniciales
            for (int k = 0; k < nFocos; k++)
                grid[rand.Next(N), rand.Next(N)] = I;

            return grid;
        }

        /// <summary>
        /// Cuenta vecinos infectados en ventana de Moore 8-conectada (bordes fijos).
        /// </summary>
        public static int ContarVecinosInfectados(int[,] grid, int i, int j, int N)
        {
            int cnt = 0;
            for (int di = -1; di <= 1; di++)
                for (int dj = -1; dj <= 1; dj++)
                {
                    if (di == 0 && dj == 0) continue;
                    int ni = i + di, nj = j + dj;
                    if (ni >= 0 && ni < N && nj >= 0 && nj < N && grid[ni, nj] == I)
                        cnt++;
                }
            return cnt;
        }

        /// <summary>Cuenta celdas en cada estado. Retorna (S, I, R).</summary>
        public static (int s, int i, int r) Estadisticas(int[,] grid, int N)
        {
            int cs = 0, ci = 0, cr = 0;
            for (int row = 0; row < N; row++)
                for (int col = 0; col < N; col++)
                    switch (grid[row, col])
                    {
                        case S: cs++; break;
                        case I: ci++; break;
                        case R: cr++; break;
                    }
            return (cs, ci, cr);
        }
    }
}
