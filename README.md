SIR Monte Carlo 2D

Simulación de la propagación de enfermedades infecciosas utilizando el modelo SIR sobre una grilla 2D con reglas estocásticas (Monte Carlo). El proyecto compara el rendimiento entre implementaciones secuenciales y paralelas en Python y C#.

¿Qué hace?

Cada celda de una grilla N×N representa a una persona en uno de tres estados: Susceptible, Infectado o Recuperado.

En cada paso de tiempo, las transiciones ocurren según probabilidades definidas:

S → I: ocurre si hay al menos un vecino infectado y rand < P_INF (0.25)
I → R: ocurre si rand < P_REC (0.05)
I → S (muerte): ocurre si rand < P_MUE (0.002)

Se utiliza vecindad de Moore (8 celdas) con bordes fijos.

Tecnologías
Python 3.12
NumPy, Numba (JIT + OpenMP), Matplotlib, imageio
C# / .NET
Salidas generadas
brote_sir.png: curvas S/I/R a lo largo del tiempo, incluyendo estimación diaria de R₀
speedup.png: gráfica de escalabilidad (strong scaling) comparando resultados medidos con la ley de Amdahl
sir_animacion.gif: animación del comportamiento del sistema (secuencial vs paralelo)
validacion.png: comparación entre versión secuencial y paralela con un solo hilo
tiempos.csv: tabla con tiempos de ejecución y speedup
