using System.IO;
using SixLabors.ImageSharp;
using SixLabors.ImageSharp.PixelFormats;

namespace MCSIMULACION.Utils
{
    /// <summary>
    /// Exporta frames del grid como imágenes PNG.
    ///
    /// CORRECCIÓN: usa SixLabors.ImageSharp en lugar de System.Drawing.Common,
    /// que requiere libgdiplus y falla en Linux/macOS sin instalación extra.
    /// ImageSharp es 100 % managed, multiplataforma.
    /// </summary>
    public static class FrameExporter
    {
        // Colores para S / I / R
        private static readonly Rgba32 ColorS = new Rgba32(59,  130, 246);  // azul
        private static readonly Rgba32 ColorI = new Rgba32(239,  68,  68);  // rojo
        private static readonly Rgba32 ColorR = new Rgba32( 34, 197,  94);  // verde

        /// <summary>
        /// Guarda grid como PNG en {carpeta}/frame_{dia:D4}.png.
        /// </summary>
        public static void GuardarFrame(int[,] grid, int dia, string carpeta)
        {
            int N = grid.GetLength(0);
            Directory.CreateDirectory(carpeta);

            using var img = new Image<Rgba32>(N, N);
            img.ProcessPixelRows(accessor =>
            {
                for (int row = 0; row < N; row++)
                {
                    var pixelRow = accessor.GetRowSpan(row);
                    for (int col = 0; col < N; col++)
                    {
                        pixelRow[col] = grid[row, col] switch
                        {
                            1 => ColorI,
                            2 => ColorR,
                            _ => ColorS
                        };
                    }
                }
            });

            img.SaveAsPng(Path.Combine(carpeta, $"frame_{dia:D4}.png"));
        }
    }
}
