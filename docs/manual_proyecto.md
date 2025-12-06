# Manual técnico del proyecto

Este documento describe cómo está construido el visualizador de coloreo de grafos: componentes, flujo de ejecución, formatos de datos y puntos de extensión.

## Visión general
- **Tecnologías:** Python 3.10+, PyQt6 para la UI, Matplotlib para dibujar, NetworkX para modelar y colorear grafos.
- **Propósito:** mostrar paso a paso el 4-coloreo de un grafo con el heurístico DSATUR (y un backtracking de referencia) en una interfaz de escritorio con controles de reproducción y línea de tiempo.
- **Entradas:** grafos en `.json` (formato node-link) o `.graphml`.
- **Salidas:** animación del grafo coloreado, panel de métricas y lista de eventos que narran cada paso del algoritmo.

## Estructura de carpetas
- `main.py`: arranque de la app, carga de UI y estilos, creación de controlador y visualizador.
- `core/`: lógica de presentación
  - `core/controlador.py`: orquesta la UI, ejecuta el algoritmo, gestiona reproducción y timeline.
  - `core/visualizador.py`: encapsula el canvas de Matplotlib embebido en Qt y dibuja el grafo.
- `algoritmos/`:
  - `algoritmos/dsatur.py`: DSATUR con generación de eventos paso a paso.
  - `algoritmos/backtracking.py`: backtracking con poda (branch and bound) que también emite eventos; no está conectado a la UI por defecto.
- `ui/MainWindow.ui`: layout creado en Qt Designer.
- `assets/`: estilos (`estilos.qss`), íconos de botones y paleta de colores.
- `grafos/`: colecciones de grafos de prueba en JSON (node-link) y subcarpeta `ns/` con grafos no 4-coloreables.
- `docs/`: documentación; este manual se almacena en `docs/manual_proyecto.md`.

## Flujo de ejecución (desktop)
1) `python main.py` crea una `QApplication`, carga la hoja de estilos `assets/estilos.qss` y el `MainWindow.ui`.
2) Se instancia `VisualizadorGrafo(parent=window.graphContainer)` y se añade su canvas (`FigureCanvasQTAgg`) al layout `window.graphLayout`. Así se embebe Matplotlib en la ventana.
3) Se crea `GraphColoringController` con referencias a la ventana y al visualizador. Conecta los botones (siguiente, play, pausa, rápido, reinicio, retroceso, cargar) y la lista de eventos (`timelineListWidget`).
4) Al iniciar, `controller.cargar_grafo_inicial()` llama a `preparar_algoritmo()`, que:
   - Evalúa planaridad si la casilla está activa.
   - Ejecuta **una sola vez** `ejecutar_dsatur(grafo)`, obteniendo `eventos` (log completo) y el estado final de colores.
   - Resetea contadores, limpia la UI y pinta el estado inicial.
   - Inserta el primer evento en la línea de tiempo.
5) La reproducción muestra el log ya calculado:
   - `Siguiente` toma el siguiente evento de `self.eventos` y lo pasa a `aplicar_evento()`.
   - `Ejecutar` y `Ejecución rápida` activan un `QTimer` que llama periódicamente a `siguiente_paso`.
   - `Pausar` detiene el timer; `Reiniciar` vuelve a ejecutar el algoritmo desde cero; `Retroceder` recorta la timeline y aplica el evento anterior.
   - Al hacer clic en un elemento de la timeline, se recorta la lista desde ese punto y se repinta el estado de ese evento.

**Nota:** el algoritmo no se recalcula en cada clic; se ejecuta una vez y luego se “reproduce” el log almacenado.

## Detalle de componentes

### `main.py`
- Carga la UI (`ui/MainWindow.ui`) y la hoja de estilos.
- Crea `VisualizadorGrafo` y lo embebe en `graphContainer`.
- Instancia `GraphColoringController` y carga un grafo de demostración definido en `grafo_demo()`.

### `core/controlador.py` (GraphColoringController)
- Mantiene estado del grafo (`nx.Graph`), lista de eventos, índice actual, colores, timer y bandera de planaridad.
- Conecta señales de botones, checkbox y lista.
- **Carga de archivos:** abre diálogo para `.json` o `.graphml`; normaliza JSON node-link (claves `nodes`/`links` o `nodos`/`aristas`).
- **Planaridad:** opcional con `nx.check_planarity`; muestra advertencia si no es planar.
- **Aplicación de eventos:** actualiza panel de métricas, colorea el grafo a través de `visualizador.dibujar_grafo()`, agrega tarjetas a la timeline y resalta fallos con fondo rojo tenue.
- **Timeline:** formatea cada evento en texto alineado (fuente monoespaciada); permite saltar o retroceder recortando elementos futuros para mantener coherencia.

### `core/visualizador.py` (VisualizadorGrafo)
- Crea una `Figure` de Matplotlib con `FigureCanvasQTAgg` para integrarse en Qt.
- Calcula posiciones de nodos con `nx.spring_layout(seed=13)`.
- Dibuja aristas en gris, nodos con paleta (`PALETA_NODOS`), etiquetas blancas para nodos coloreados y oscuras para los no coloreados.
- Resalta el nodo actual en amarillo y modifica el título si hay retroceso o poda. Oculta ejes y ajusta con `tight_layout`.

### `algoritmos/dsatur.py`
- Implementa DSATUR generando un stream de eventos (`generar_eventos_dsatur`):
  - Recalcula saturaciones para nodos pendientes.
  - Selecciona nodo por mayor saturación y desempate por grado.
  - Determina colores válidos (`opciones_color`) y asigna el más bajo disponible.
  - Emite eventos `seleccionar_nodo`, `asignar_color`, `sin_color_disponible` y un evento final de éxito/fallo, cada uno con un snapshot de `estado_colores`.
- `ejecutar_dsatur` consume el generador para devolver `(colores_finales, lista_eventos)` usados por el controlador.

### `algoritmos/backtracking.py`
- Backtracking para 4-coloreo con poda por falta de opciones y por cota superior de colores usados.
- Emite eventos `seleccionar_nodo`, `asignar_color`, `poda`, `poda_cota_superior`, `retroceso` y eventos finales de solución o fallo.
- No está conectado al combo de la UI actual (solo se muestra “DSATUR” en la interfaz), pero sigue el mismo formato de eventos para poder integrarlo.

### UI y estilos
- `ui/MainWindow.ui` define:
  - Panel izquierdo con labels de paso, nodo, saturación, colores posibles, retroceso, poda, colores usados, profundidad, tiempo y planaridad; combo de algoritmo y checkbox de planaridad.
  - Panel derecho con contenedor del grafo (`graphContainer` + `graphLayout`), timeline (`QListWidget`) y barra de controles.
- `assets/estilos.qss` aplica el tema azul-morado, íconos para cada botón y bordes redondeados.

## Formato de grafos de entrada
- **JSON node-link:** claves `nodes`/`links` (o `nodos`/`aristas`). Cada nodo debe tener `id` (o `name`). Cada arista acepta `source`/`target` (o `u`/`v`/`from`/`to`). Ejemplo en `grafos/casa.json`.
- **GraphML:** se carga directamente con `nx.read_graphml`.
- Si solo hay aristas, el controlador infiere nodos a partir de ellas. El grafo se interpreta como no dirigido (`nx.Graph`).

## Formato de eventos (log)
Cada evento es un diccionario con campos como:
- `paso` (int), `accion` (str), `nodo` (str|None), `color` (int|None), `saturacion` (int|None),
- `colores_posibles` (list[int]), `poda` (bool), `retroceso` (bool),
- `estado_colores` (dict[str,int]) y campos adicionales (`detalle`, `criterio`, `vecinos_coloreados`, `candidatos`).
El controlador usa estos eventos para pintar el grafo y renderizar la tarjeta en la timeline.

## Cómo ejecutar
```bash
pip install PyQt6 networkx matplotlib
python main.py
```
- Botón **Cargar grafo** abre un `.json` o `.graphml`.
- **Validar planaridad** ejecuta `nx.check_planarity` antes de colorear y muestra aviso si no aplica el teorema de los 4 colores.
- Controles de reproducción: `Siguiente`, `Ejecutar`, `Ejecución rápida`, `Pausar`, `Reiniciar`, `Retroceder`.
- La timeline es clicable para saltar a cualquier evento ya generado.

## Puntos de extensión
- **Agregar algoritmos:** implementar `generar_eventos_*` y `ejecutar_*` siguiendo el mismo formato de eventos; conectar el combo `algorithmComboBox` para elegir cuál llamar en `preparar_algoritmo`.
- **Cambiar layout o estilos:** editar `ui/MainWindow.ui` en Qt Designer y ajustar `assets/estilos.qss`.
- **Personalizar colores o posiciones:** modificar `PALETA_NODOS` o usar un layout distinto en `VisualizadorGrafo.establecer_grafo`.
- **Nuevos formatos de grafo:** extender `_cargar_json_graph` en `core/controlador.py` o añadir parsers adicionales.

## Resumen rápido del ciclo
1) Se carga o selecciona el grafo.
2) `preparar_algoritmo()` ejecuta el algoritmo elegido y guarda la lista completa de eventos.
3) Cada acción de usuario solo mueve el índice sobre esa lista y repinta el estado, sin recalcular NetworkX.
4) El visualizador refleja `estado_colores` y resalta el nodo actual según el evento reproducido.
