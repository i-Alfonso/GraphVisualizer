from pathlib import Path
import sys

import networkx as nx
from PyQt6 import QtWidgets, uic

from core.controlador import GraphColoringController
from core.visualizador import VisualizadorGrafo


def resource_path(relative: str) -> Path:
    """Devuelve la ruta absoluta de un recurso dentro del proyecto."""
    base_dir = Path(__file__).resolve().parent
    return base_dir / relative


def cargar_ui() -> QtWidgets.QMainWindow:
    """Carga el archivo .ui generado en Qt Designer."""
    ui_path = resource_path("ui/MainWindow.ui")
    if not ui_path.exists():
        raise FileNotFoundError(f"No se encontró el archivo de UI en {ui_path}")
    return uic.loadUi(ui_path)


def aplicar_estilos(app: QtWidgets.QApplication) -> None:
    """Carga y aplica la hoja de estilos QSS si existe."""
    qss_path = resource_path("assets/estilos.qss")
    if qss_path.exists():
        app.setStyleSheet(qss_path.read_text(encoding="utf-8"))


def grafo_demo() -> nx.Graph:
    """Grafo de ejemplo para arrancar la aplicación."""
    g = nx.Graph()
    edges = [
        ("A", "B"),
        ("A", "C"),
        ("A", "D"),
        ("B", "C"),
        ("B", "E"),
        ("C", "D"),
        ("C", "E"),
        ("D", "E"),
        ("D", "F"),
        ("E", "F"),
        ("F", "G"),
        ("E", "H"),
        ("G", "H"),
    ]
    g.add_edges_from(edges)
    return g


def main() -> None:
    """Configura la app Qt, inyecta el visualizador y arranca el controlador."""
    app = QtWidgets.QApplication(sys.argv)
    aplicar_estilos(app)

    window = cargar_ui()
    window.setWindowTitle("Visualizador de coloreo de grafos - DSATUR")

    # Incrusta el canvas de Matplotlib en el contenedor de la UI
    visualizador = VisualizadorGrafo(parent=window.graphContainer)
    window.graphLayout.addWidget(visualizador.canvas)

    # Controlador conecta UI con el algoritmo y el visualizador
    controller = GraphColoringController(
        window=window,
        visualizador=visualizador,
    )
    controller.cargar_grafo_inicial(grafo_demo())

    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
