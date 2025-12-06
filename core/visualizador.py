from __future__ import annotations

from typing import Dict, Optional

import matplotlib.pyplot as plt
import networkx as nx
from matplotlib.figure import Figure
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg

PALETA_NODOS = {
    1: "#3D5AFE",
    2: "#7E57C2",
    3: "#5C63C0",
    4: "#332A72",
}


class VisualizadorGrafo:
    def __init__(self, parent=None) -> None:
        # Figura de Matplotlib embebida en Qt
        self.fig: Figure = Figure(facecolor="#F4F6F8")
        self.canvas: FigureCanvasQTAgg = FigureCanvasQTAgg(self.fig)
        self.ax = self.fig.add_subplot(111)
        self.grafo: Optional[nx.Graph] = None
        self.posiciones: Dict[str, tuple[float, float]] = {}
        self.canvas.setParent(parent)

    def establecer_grafo(self, grafo: nx.Graph) -> None:
        self.grafo = grafo
        self.posiciones = nx.spring_layout(grafo, seed=13)
        self.dibujar_grafo({})

    def dibujar_grafo(
        self,
        colores_actuales: Dict[str, int],
        nodo_actual: Optional[str] = None,
        retroceso: bool = False,
        poda: bool = False,
    ) -> None:
        if self.grafo is None:
            return

        # Limpia y prepara colores de nodos
        self.ax.clear()
        self.ax.set_facecolor("#F4F6F8")
        node_colors = []
        for nodo in self.grafo.nodes:
            color_id = colores_actuales.get(nodo)
            base_color = PALETA_NODOS.get(color_id, "#D1D3D4")
            node_colors.append(base_color)

        # Dibuja aristas y nodos coloreados
        nx.draw_networkx_edges(
            self.grafo,
            self.posiciones,
            ax=self.ax,
            edge_color="#D1D3D4",
            width=1.4,
            alpha=0.9,
        )
        nx.draw_networkx_nodes(
            self.grafo,
            self.posiciones,
            node_color=node_colors,
            edgecolors="#1B1F3B",
            linewidths=1.5,
            node_size=600,
            ax=self.ax,
        )
        etiquetas = {n: str(n) for n in self.grafo.nodes}
        nodos_coloreados = {n for n in self.grafo.nodes if n in colores_actuales}
        nodos_sin_color = set(self.grafo.nodes) - nodos_coloreados
        # Etiquetas blancas en nodos coloreados y oscuras en no coloreados
        if nodos_coloreados:
            nx.draw_networkx_labels(
                self.grafo,
                self.posiciones,
                labels={n: etiquetas[n] for n in nodos_coloreados},
                font_color="#FFFFFF",
                font_size=10,
                ax=self.ax,
            )
        if nodos_sin_color:
            nx.draw_networkx_labels(
                self.grafo,
                self.posiciones,
                labels={n: etiquetas[n] for n in nodos_sin_color},
                font_color="#1B1F3B",
                font_size=10,
                ax=self.ax,
            )

        if nodo_actual in self.grafo.nodes:
            # Resalta nodo actual en amarillo
            nx.draw_networkx_nodes(
                self.grafo,
                self.posiciones,
                nodelist=[nodo_actual],
                node_color="#F9A825",
                node_size=800,
                linewidths=2.5,
                edgecolors="#1B1F3B",
                alpha=0.8 if retroceso or poda else 1.0,
                ax=self.ax,
            )

        titulo = "Coloreo interactivo"
        if retroceso:
            titulo += " | Retroceso"
        if poda:
            titulo += " | Poda"
        self.ax.set_title(titulo, color="#1B1F3B", fontsize=12)
        self.ax.axis("off")
        self.fig.tight_layout()
        self.canvas.draw_idle()
