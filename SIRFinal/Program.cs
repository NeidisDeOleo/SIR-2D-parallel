using System.Threading.Tasks;
using System.Diagnostics;

class Program
{
    static int S = 0, I = 1, R = 2;
    static Random rand = new Random();

    static void Main()
    {
        int N = 200;
        int dias = 50;

        var grid = Inicializar(N);

        //SECUENCIAL
        Console.WriteLine("=== SECUENCIAL ===");
        var sw1 = Stopwatch.StartNew();
        SimularSecuencial((int[,])grid.Clone(), dias);
        sw1.Stop();
        Console.WriteLine($"Tiempo Secuencial: {sw1.ElapsedMilliseconds} ms\n");

        //  PARALELO (STRONG SCALING)
        int[] cores = {1, 2, 4, 8};

        foreach (int c in cores)
        {
            Console.WriteLine($"=== PARALELO con {c} cores ===");

            var sw = Stopwatch.StartNew();
            SimularParalelo((int[,])grid.Clone(), dias, c);
            sw.Stop();

            Console.WriteLine($"Tiempo: {sw.ElapsedMilliseconds} ms\n");
        }

        Console.WriteLine("TERMINADO");
    }

    static int[,] Inicializar(int N)
    {
        int[,] grid = new int[N, N];

        for (int i = 0; i < N; i++)
            for (int j = 0; j < N; j++)
                grid[i, j] = S;

        for (int k = 0; k < 10; k++)
            grid[rand.Next(N), rand.Next(N)] = I;

        return grid;
    }

    static void SimularSecuencial(int[,] grid, int dias)
    {
        int N = grid.GetLength(0);
        int[,] nueva = new int[N, N];

        for (int d = 0; d < dias; d++)
        {
            for (int i = 0; i < N; i++)
                for (int j = 0; j < N; j++)
                    nueva[i, j] = Actualizar(grid, i, j, N);

            var temp = grid; grid = nueva; nueva = temp;

            ImprimirStats(grid, d);
        }
    }

    static void SimularParalelo(int[,] grid, int dias, int cores)
    {
        int N = grid.GetLength(0);
        int[,] nueva = new int[N, N];

        var options = new ParallelOptions { MaxDegreeOfParallelism = cores };

        for (int d = 0; d < dias; d++)
        {
            Parallel.For(0, N, options, i =>
            {
                Random r = new Random(Guid.NewGuid().GetHashCode());

                for (int j = 0; j < N; j++)
                    nueva[i, j] = Actualizar(grid, i, j, N, r);
            });

            var temp = grid; grid = nueva; nueva = temp;

            ImprimirStats(grid, d);
        }
    }

    static int Actualizar(int[,] grid, int i, int j, int N, Random r = null)
    {
        if (r == null) r = rand;

        int estado = grid[i, j];

        if (estado == S)
        {
            int vecinos = 0;

            for (int di = -1; di <= 1; di++)
                for (int dj = -1; dj <= 1; dj++)
                {
                    if (di == 0 && dj == 0) continue;

                    int ni = i + di;
                    int nj = j + dj;

                    if (ni >= 0 && ni < N && nj >= 0 && nj < N)
                        if (grid[ni, nj] == I) vecinos++;
                }

            if (vecinos > 0 && r.NextDouble() < 0.3)
                return I;
        }
        else if (estado == I)
        {
            if (r.NextDouble() < 0.1)
                return R;
        }

        return estado;
    }

    static void ImprimirStats(int[,] grid, int dia)
    {
        int N = grid.GetLength(0);
        int s = 0, i = 0, r = 0;

        for (int x = 0; x < N; x++)
        for (int y = 0; y < N; y++)
        {
            if (grid[x,y] == S) s++;
            else if (grid[x,y] == I) i++;
            else r++;
        }

        Console.WriteLine($"Dia {dia}: S={s}, I={i}, R={r}");
    }
}