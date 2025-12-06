# Visualizador interactivo del coloreo de grafos (DSATUR y Backtracking)

Aplicación de escritorio en PyQt6 que muestra paso a paso el proceso de coloreo (4-coloreo) de un grafo usando el heurístico DSATUR y un enfoque exacto con Backtracking + Branch & Bound. Incluye animación del grafo con Matplotlib, panel de información y controles de reproducción.

## Requisitos
- Python 3.10+
- Dependencias: `PyQt6`, `networkx`, `matplotlib`

Instalación rápida:
```bash
pip install PyQt6 networkx matplotlib
```

## Ejecutar
```bash
cd ProyectoColoreoGrafos
python3 main.py
```
Se carga un grafo de demostración. Usa el botón **Cargar grafo** para abrir un `.graphml` o `.json` (formato node-link de NetworkX).

## Uso de la interfaz
- Selecciona algoritmo en el combo (DSATUR / Backtracking).
- Botones: **Siguiente paso**, **Ejecutar (auto)**, **Ejecución rápida**, **Pausar**, **Reiniciar**, **Cargar grafo**.
- Panel izquierdo (fondo oscuro) muestra: paso, nodo, saturación, colores posibles, retroceso/poda, colores usados, profundidad, tiempo y planaridad (opcional).
- Línea de tiempo: lista los eventos y permite saltar a cualquier paso; botón **Retroceder** para navegar hacia atrás.
- El nodo activo se ilumina en amarillo; los colores 1..4 usan la paleta azul-morada del archivo `assets/paleta_colores.md`.

## Estructura del proyecto
- `main.py`: arranque de la app, carga del `.ui`, aplica estilos y crea el controlador.
- `core/visualizador.py`: canvas de Matplotlib incrustado; dibuja nodos, bordes y resaltados.
- `core/controlador.py`: conecta UI con algoritmos, controla temporizador, carga de grafos, validación opcional de planaridad, línea de tiempo y botón de retroceso.
- `algoritmos/dsatur.py`: implementación greedy de DSATUR generando eventos.
- `algoritmos/backtracking.py`: búsqueda exacta con retroceso y poda de cota superior.
- `ui/MainWindow.ui`: layout creado en Qt Designer.
- `assets/estilos.qss`: estilo moderno azul-morado; `assets/paleta_colores.md` documenta la paleta.
- `docs/`: descripción de algoritmos, complejidad y documentación técnica.

## Formato de eventos (log visual)
Cada paso genera un evento con campos ordenados así:
1) `paso` (int, correlativo, usado para ordenar y rellenado con ceros en la línea de tiempo).
2) `accion` (str): seleccionar_nodo, asignar_color, retroceso, poda, etc.
3) `nodo` (str|None): identificador del nodo afectado; puede ser `None` en el evento final.
4) `color` (int|None): color asignado en el paso si aplica.
5) `saturacion` (int|None): saturación del nodo en DSATUR o grado de conflicto en Backtracking.
6) `colores_posibles` (list[int]): colores disponibles en el momento del paso.
7) `poda` (bool): indica si el paso corresponde a una poda/cota.
8) `retroceso` (bool): marca pasos de backtracking.
9) `estado_colores` (dict[str,int]): snapshot del coloreo hasta el paso.

Ejemplo:
```json
{
  "paso": 3,
  "accion": "asignar_color",
  "nodo": "B",
  "color": 2,
  "saturacion": 1,
  "colores_posibles": [1,2,3],
  "poda": false,
  "retroceso": false,
  "estado_colores": {"A":1, "B":2}
}
```
La línea de tiempo se rellena en orden de `paso` y muestra `000 | accion | nodo X`.
