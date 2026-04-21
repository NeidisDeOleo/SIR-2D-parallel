namespace MCSIMULACION.Utils
{
    /// <summary>Utilidades de estadísticas del modelo SIR.</summary>
    public static class Stats
    {
        /// <summary>Speed-up de Amdahl: T₁ / Tₙ.</summary>
        public static double SpeedUp(double t1, double tn) => t1 / tn;

        /// <summary>Eficiencia paralela: speed-up / cores × 100 %.</summary>
        public static double Eficiencia(double speedUp, int cores) => speedUp / cores * 100.0;

        /// <summary>
        /// R₀ estimado diario: nuevos infectados / infectados del día anterior.
        /// </summary>
        public static double R0(int iPrev, int nuevosI) =>
            iPrev > 0 ? (double)nuevosI / iPrev : 0.0;
    }
}
