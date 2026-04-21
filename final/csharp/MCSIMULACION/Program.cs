/*
 * Program.cs — Orquestador SIR Monte-Carlo 2-D
 * ════════════════════════════════════════════════════════════════
 * CORRECCIONES respecto al código original:
 *   1. "SimulatorParallelo" → "SimulatorParallel" (nombre correcto).
 *   2. FrameExporter ahora se llama realmente desde los simuladores.
 *   3. Histórico completo (S, I, R, R0) impreso por consola.
 *   4. Experimentos de strong scaling con eficiencia calculada.
 *   5. CSV con columnas: cores, tiempo_ms, speedup, eficiencia_pct.
 * ════════════════════════════════════════════════════════════════
 */

using System;
using System.Diagnostics;
using System.IO;
using MCSIMULACION.Models;
using MCSIMULACION.Simulation;
using MCSIMULACION.Utils;

class Program
{
    static void Main()
    {
        const int N    = 300;
        const int Dias = 200;
        const int Seed = 42;

        Console.WriteLine("══════════════════════════════════════════════════════");
        Console.WriteLine($"  Modelo SIR 2-D Monte-Carlo  |  N={N}  días={Dias}");
        Console.WriteLine("══════════════════════════════════════════════════════");

        var gridBase = Grid.Inicializar(N, semilla: Seed);

        // ── 1. Validación con grilla pequeña ──────────────────────────────
        Console.WriteLine("\n[Validación N=20, 10 días]");
        var gridSmall = Grid.Inicializar(20, semilla: Seed);
        var (histS, acumS, _) = SimulatorSequential.Run((int[,])gridSmall.Clone(), 10);
        var (histP, acumP, _) = SimulatorParallel.Run((int[,])gridSmall.Clone(), 10, 1);
        Console.WriteLine($"  Secuencial  acumulados={acumS}");
        Console.WriteLine($"  Paralelo×1  acumulados={acumP}");

        // ── 2. Baseline secuencial (N=300) ────────────────────────────────
        Console.WriteLine($"\n[Secuencial  N={N}]");
        var sw = Stopwatch.StartNew();
        var (histSeq, acumSeq, framesSeq) =
            SimulatorSequential.Run((int[,])gridBase.Clone(), Dias, guardarFrames: true);
        sw.Stop();
        long t1 = sw.ElapsedMilliseconds;
        Console.WriteLine($"  Tiempo       : {t1} ms");
        Console.WriteLine($"  Infectados   : {acumSeq:N0}");
        var ult = histSeq[^1];
        Console.WriteLine($"  Día {Dias:D3}     : S={ult.s:N0}  I={ult.i:N0}  R={ult.r:N0}  R0={ult.r0:F4}");

        // Exportar frames secuenciales (cada 20 días)
        for (int d = 0; d < framesSeq.Count; d += 20)
            FrameExporter.GuardarFrame(framesSeq[d], d, "frames_secuencial");

        // ── 3. Experimentos de strong scaling ─────────────────────────────
        Console.WriteLine("\n[Strong Scaling]");
        int[] coresList = { 1, 2, 4, 8 };

        using var csv = new StreamWriter("tiempos.csv");
        csv.WriteLine("cores,tiempo_ms,speedup,eficiencia_pct");

        foreach (int c in coresList)
        {
            sw.Restart();
            var (histPar, acumPar, framesPar) =
                SimulatorParallel.Run((int[,])gridBase.Clone(), Dias, c,
                                      guardarFrames: (c == 4));
            sw.Stop();
            long   tp  = sw.ElapsedMilliseconds;
            double su  = Stats.SpeedUp(t1, tp);
            double ef  = Stats.Eficiencia(su, c);

            Console.WriteLine($"  {c,2} cores → {tp,6} ms  speed-up={su:F3}  efic={ef:F1}%");
            csv.WriteLine($"{c},{tp},{su:F4},{ef:F2}");

            // Exportar frames del paralelo con 4 cores (cada 20 días)
            if (c == 4)
                for (int d = 0; d < framesPar.Count; d += 20)
                    FrameExporter.GuardarFrame(framesPar[d], d, "frames_paralelo");
        }

        Console.WriteLine("\n  → tiempos.csv guardado");
        Console.WriteLine("  → frames_secuencial/ y frames_paralelo/ generados");
        Console.WriteLine("\n  ✓ Simulación completa.");
    }
}
