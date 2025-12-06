from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Dict, List, Tuple

import networkx as nx
from networkx.readwrite import json_graph
from PyQt6 import QtCore, QtWidgets, QtGui

from algoritmos.dsatur import ejecutar_dsatur
from core.visualizador import VisualizadorGrafo

Evento = Dict[str, object]


class GraphColoringController(QtCore.QObject):
    def __init__(self, window: QtWidgets.QMainWindow, visualizador: VisualizadorGrafo) -> None:
        super().__init__(window)
        # Referencias a la UI y el visualizador de Matplotlib
        self.window = window
        self.visualizador = visualizador
        # Estado de grafo y reproducción de eventos
        self.grafo: nx.Graph | None = None
        self.eventos: List[Evento] = []
        self.indice = 0
        self.colores_actuales: Dict[str, int] = {}
        self.timer = QtCore.QTimer(self)
        self.interval_normal = 800
        self.interval_fast = 150
        self.timer.setInterval(self.interval_normal)
        self.timer.timeout.connect(self.siguiente_paso)
        self._inicio = None

        self.window.nextButton.clicked.connect(self.siguiente_paso)
        self.window.fastPlayButton.clicked.connect(self.ejecucion_rapida)
        self.window.playButton.clicked.connect(self.auto_play)
        self.window.pauseButton.clicked.connect(self.detener_auto_play)
        self.window.resetButton.clicked.connect(self.reiniciar)
        self.window.loadButton.clicked.connect(self.cargar_archivo)
        self.window.algorithmComboBox.currentIndexChanged.connect(self.reiniciar)
        self.window.planarityCheckBox.stateChanged.connect(self.reiniciar)
        self.window.timelineListWidget.itemClicked.connect(self._ir_a_timeline)
        self.window.backButton.clicked.connect(self.retroceder_paso)
        self._navegando = False
        self._planaridad = None
        # Fuente monoespaciada para alinear los eventos en la lista
        fuente_mono = QtGui.QFont("Courier New")
        fuente_mono.setStyleHint(QtGui.QFont.StyleHint.Monospace)
        fuente_mono.setPointSize(14)
        fuente_mono.setFixedPitch(True)
        self.window.timelineListWidget.setFont(fuente_mono)
        self.window.timelineListWidget.setStyleSheet(
            """
            QListWidget {
                background: #f4f6fb;
                border: 1px solid #d8dcf0;
                border-radius: 6px;
            }
            QListWidget::item {
                margin: 4px 4px;
                padding: 10px 8px 10px 12px;
                border: 1px solid #e6e9f2;
                border-radius: 6px;
                background: #ffffff;
                color: #1B1F3B;
            }
            QListWidget::item:selected {
                background: #eef1ff;
                border: 1px solid #5C6BC0;
                border-left: 4px solid #5C6BC0;
                padding-left: 8px;
            }
            """
        )
        self._algoritmo_label = "Algoritmo"

    def cargar_grafo_inicial(self, grafo: nx.Graph) -> None:
        self.grafo = grafo
        self.visualizador.establecer_grafo(grafo)
        self.preparar_algoritmo()

    def preparar_algoritmo(self) -> None:
        """Reinicia estado, ejecuta DSATUR y carga eventos."""
        if self.grafo is None:
            return
        self._evaluar_planaridad()
        self._algoritmo_label = "DSATUR"
        self._inicio = time.perf_counter()
        colores, eventos = ejecutar_dsatur(self.grafo)
        self.colores_actuales = {}
        self.eventos = eventos
        self.indice = 0
        self.actualizar_panel_inicial()
        self.visualizador.dibujar_grafo(self.colores_actuales)
        self.window.timelineListWidget.clear()
        if self.eventos:
            self.aplicar_evento(self.eventos[0], fila=0, append=True)
            self.indice = 1

    def _start_timer(self, interval_ms: int) -> None:
        """Arranca el timer para reproducción automática."""
        self.timer.setInterval(interval_ms)
        if not self.timer.isActive():
            self.timer.start()

    def auto_play(self) -> None:
        self._start_timer(self.interval_normal)

    def ejecucion_rapida(self) -> None:
        self._start_timer(self.interval_fast)

    def detener_auto_play(self) -> None:
        if self.timer.isActive():
            self.timer.stop()

    def siguiente_paso(self) -> None:
        """Avanza un evento en la línea de tiempo."""
        if self.indice >= len(self.eventos):
            self.detener_auto_play()
            # Limpia resaltado cuando ya no hay más pasos
            self.visualizador.dibujar_grafo(self.colores_actuales, nodo_actual=None)
            return
        evento = self.eventos[self.indice]
        self.indice += 1
        self.aplicar_evento(evento, fila=self.indice - 1, append=True)

    def reiniciar(self) -> None:
        self.detener_auto_play()
        self.preparar_algoritmo()

    def cargar_archivo(self) -> None:
        """Diálogo para cargar un grafo .json o .graphml."""
        default_dir = Path(__file__).resolve().parent.parent / "grafos"
        ruta, _ = QtWidgets.QFileDialog.getOpenFileName(
            self.window,
            "Seleccionar grafo (.graphml o .json)",
            str(default_dir if default_dir.exists() else Path.home()),
            "JSON (*.json);;GraphML (*.graphml);;Todos los archivos (*)",
        )
        if not ruta:
            return

        try:
            path = Path(ruta)
            if path.suffix.lower() == ".graphml":
                grafo = nx.read_graphml(path)
            elif path.suffix.lower() == ".json":
                grafo = self._cargar_json_graph(path)
            else:
                QtWidgets.QMessageBox.warning(
                    self.window,
                    "Formato no soportado",
                    "Seleccione un archivo .graphml o .json",
                )
                return
            self.cargar_grafo_inicial(grafo)
        except Exception as exc:  # pragma: no cover - manejo UI
            QtWidgets.QMessageBox.critical(
                self.window, "Error al cargar", f"No se pudo cargar el grafo:\n{exc}"
            )

    def _cargar_json_graph(self, path: Path) -> nx.Graph:
        """Normaliza varios formatos de JSON a un Graph no dirigido."""
        data = json.loads(path.read_text(encoding="utf-8"))
        g = nx.Graph()

        # Normaliza nodos
        nodos_brutos = data.get("nodes") or data.get("nodos") or []
        for entry in nodos_brutos:
            if isinstance(entry, dict):
                node_id = entry.get("id") or entry.get("name")
            else:
                node_id = entry
            if node_id is None:
                continue
            g.add_node(str(node_id))

        # Normaliza aristas desde links/edges/lista simple
        links = data.get("links") or data.get("edges") or data.get("aristas") or []
        for edge in links:
            if isinstance(edge, dict):
                u = edge.get("source") or edge.get("u") or edge.get("from")
                v = edge.get("target") or edge.get("v") or edge.get("to")
            elif isinstance(edge, (list, tuple)) and len(edge) >= 2:
                u, v = edge[0], edge[1]
            else:
                continue
            if u is None or v is None:
                continue
            g.add_edge(str(u), str(v))

        # Si no había nodos explícitos, infiere de aristas
        if g.number_of_nodes() == 0 and links:
            for edge in links:
                if isinstance(edge, dict):
                    u = edge.get("source") or edge.get("u") or edge.get("from")
                    v = edge.get("target") or edge.get("v") or edge.get("to")
                elif isinstance(edge, (list, tuple)) and len(edge) >= 2:
                    u, v = edge[0], edge[1]
                else:
                    continue
                if u is not None:
                    g.add_node(str(u))
                if v is not None:
                    g.add_node(str(v))

        if g.number_of_nodes() == 0:
            raise ValueError("Formato JSON no reconocido: faltan nodos/aristas interpretables")
        return g

    def aplicar_evento(self, evento: Evento, fila: int | None = None, append: bool = True) -> None:
        """Actualiza colores, pinta grafo, panel y timeline con el evento dado."""
        self.colores_actuales = evento.get("estado_colores", {})  # type: ignore[assignment]
        nodo_actual = evento.get("nodo")
        retroceso = bool(evento.get("retroceso"))
        poda = bool(evento.get("poda"))
        self.visualizador.dibujar_grafo(
            self.colores_actuales, nodo_actual=nodo_actual, retroceso=retroceso, poda=poda
        )
        self.actualizar_panel(evento)
        if append:
            self._append_timeline(evento)
        self._actualizar_timeline_seleccion(fila=fila)

    def actualizar_panel_inicial(self) -> None:
        self.window.stepValueLabel.setText("0")
        self.window.nodeValueLabel.setText("-")
        self.window.saturationValueLabel.setText("-")
        self.window.colorsValueLabel.setText("-")
        self.window.retrocesoValueLabel.setText("No")
        self.window.podaValueLabel.setText("No")
        self.window.colorsUsedValueLabel.setText("0")
        self.window.depthValueLabel.setText("0")
        self.window.timeValueLabel.setText("0.0 s")
        self.window.planarityValueLabel.setText("--")

    def actualizar_panel(self, evento: Evento) -> None:
        paso = evento.get("paso", 0)
        nodo = evento.get("nodo")
        saturacion = evento.get("saturacion")
        colores_posibles = evento.get("colores_posibles", [])
        retroceso = "Sí" if evento.get("retroceso") else "No"
        poda = "Sí" if evento.get("poda") else "No"
        usados = len(set(self.colores_actuales.values()))
        profundidad = len(self.colores_actuales)
        tiempo = 0.0
        if self._inicio:
            tiempo = time.perf_counter() - self._inicio

        self.window.stepValueLabel.setText(str(paso))
        self.window.nodeValueLabel.setText(str(nodo) if nodo is not None else "-")
        self.window.saturationValueLabel.setText(str(saturacion) if saturacion is not None else "-")
        self.window.colorsValueLabel.setText(", ".join(map(str, colores_posibles)) or "-")
        self.window.retrocesoValueLabel.setText(retroceso)
        self.window.podaValueLabel.setText(poda)
        self.window.colorsUsedValueLabel.setText(str(usados))
        self.window.depthValueLabel.setText(str(profundidad))
        self.window.timeValueLabel.setText(f"{tiempo:0.1f} s")
        if self._planaridad is True:
            self.window.planarityValueLabel.setText("Planar")
        elif self._planaridad is False:
            self.window.planarityValueLabel.setText("No planar")
        else:
            self.window.planarityValueLabel.setText("Omitida")

    def _append_timeline(self, evento: Evento) -> None:
        texto = self._formatear_evento_card(evento)
        item = QtWidgets.QListWidgetItem(texto)
        # Resalta fallos en rojo tenue
        accion = str(evento.get("accion", ""))
        if accion in ("coloreo_fallido", "sin_color_disponible"):
            item.setBackground(QtGui.QColor("#fdecea"))
            item.setForeground(QtGui.QColor("#b00020"))
            brush_sel = QtGui.QBrush(QtGui.QColor("#fbe6e4"))
            item.setData(QtCore.Qt.ItemDataRole.BackgroundRole, brush_sel)
        self.window.timelineListWidget.addItem(item)
        if self.window.timelineListWidget.count() == 1:
            self.window.timelineListWidget.setCurrentRow(0)

    def _formatear_evento_card(self, evento: Evento) -> str:
        """Devuelve un bloque de texto legible para mostrar en la línea de tiempo."""
        paso = evento.get("paso", 0)
        accion_raw = str(evento.get("accion", "")).replace("_", " ")
        accion = accion_raw[:1].upper() + accion_raw[1:]

        nodo = evento.get("nodo") or evento.get("nodo_seleccionado") or "-"
        algoritmo = self._algoritmo_label
        header = f"[{paso:03d}] {accion} {nodo} — {algoritmo}"

        lineas = [header]
        saturacion = evento.get("saturacion")
        color = evento.get("color_asignado") or evento.get("color")
        opciones = evento.get("colores_posibles") or evento.get("opciones_color")
        candidatos = evento.get("candidatos")
        grado = None
        try:
            if self.grafo is not None and nodo and nodo in self.grafo:
                grado = self.grafo.degree(nodo)
        except Exception:
            grado = None

        # Para acciones distintas de asignar_color, usa línea compacta con sat/grado/candidatos
        if "asignar" not in accion_raw:
            info_parts = []
            if saturacion is not None:
                info_parts.append(f"Saturacion={saturacion}")
            if grado is not None:
                info_parts.append(f"Grado={grado}")
            if candidatos:
                info_parts.append(f"Candidatos={', '.join(map(str, candidatos))}")
            if info_parts:
                lineas.append("  " + " | ".join(info_parts))
        else:
            # Para asignar color, mantiene el resumen previo
            resumen_parts = [f"Saturacion={saturacion}" if saturacion is not None else ""]
            resumen_parts = [p for p in resumen_parts if p]
            if color is not None:
                resumen_parts.append(f"Color={color}")
            if opciones and color is None:
                resumen_parts.append(f"Opciones={opciones}")
            if resumen_parts:
                lineas.append("  " + " | ".join(resumen_parts))

        criterio = evento.get("criterio")
        if criterio:
            lineas.append(f"  Criterio:  {criterio}")

        vecinos = evento.get("vecinos_coloreados")
        if vecinos:
            lineas.append(f"  Vecinos:   {', '.join(vecinos)}")

        if opciones:
            lineas.append(f"  Opciones:  {opciones}")

        detalle = evento.get("detalle") or evento.get("razon") or evento.get("razon_seleccion")
        if detalle and detalle != criterio and "seleccionar" not in accion_raw:
            lineas.append(f"  Nota:      {detalle}")

        return "\n".join(lineas)

    def _actualizar_timeline_seleccion(self, fila: int | None = None) -> None:
        if self.window.timelineListWidget.count() == 0:
            return
        if fila is None:
            fila = self.window.timelineListWidget.count() - 1
        self._navegando = True
        self.window.timelineListWidget.setCurrentRow(fila)
        self._navegando = False

    def _recortar_timeline(self, longitud: int) -> None:
        # Deja solo los primeros `longitud` elementos en la lista
        while self.window.timelineListWidget.count() > longitud:
            self.window.timelineListWidget.takeItem(longitud)

    def _ir_a_timeline(self, item) -> None:
        if self._navegando:
            return
        fila = self.window.timelineListWidget.row(item)
        if fila < 0 or fila >= len(self.eventos):
            return
        self.detener_auto_play()
        # Elimina pasos futuros y muestra el seleccionado
        self._recortar_timeline(fila + 1)
        self.aplicar_evento(self.eventos[fila], fila=fila, append=False)
        self.indice = fila + 1

    def retroceder_paso(self) -> None:
        if self.indice <= 1:
            return
        self.detener_auto_play()
        self.indice = max(1, self.indice - 1)
        # Mantener historial consistente: eliminar pasos posteriores
        self._recortar_timeline(self.indice)
        fila = self.indice - 1
        evento = self.eventos[fila]
        self.aplicar_evento(evento, fila=fila, append=False)

    def _evaluar_planaridad(self) -> None:
        if self.grafo is None:
            self._planaridad = None
            return
        if not self.window.planarityCheckBox.isChecked():
            self._planaridad = None
            return
        is_planar, _ = nx.check_planarity(self.grafo)
        self._planaridad = bool(is_planar)
        if not is_planar:
            msg = QtWidgets.QMessageBox(self.window)
            msg.setIcon(QtWidgets.QMessageBox.Icon.Warning)
            msg.setWindowTitle("Grafo no planar")
            msg.setText(
                "El grafo no es planar, el teorema de los 4 colores no aplica,\n"
                "pero se intentará colorear con hasta 4 colores."
            )
            msg.setStyleSheet(
                "QMessageBox { background-color: #1B1F3B; color: #FFFFFF; }"
                "QLabel { color: #FFFFFF; }"
                "QPushButton { background-color: #7E57C2; color: #FFFFFF; border-radius: 6px; padding: 6px 12px; }"
                "QPushButton:hover { background-color: #3D5AFE; }"
            )
            msg.exec()
