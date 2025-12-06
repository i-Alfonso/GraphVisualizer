"""
Implementación del algoritmo DSATUR produciendo eventos para la interfaz.
"""
from __future__ import annotations

from typing import Dict, Generator, List, Tuple

import networkx as nx

Evento = Dict[str, object]


def opciones_color(
    graph: nx.Graph, colors: Dict[str, int], node: str, max_colors: int
) -> List[int]:
    """Devuelve colores válidos (1..max_colors) que no chocan con vecinos ya pintados."""
    usados = {colors[vec] for vec in graph.neighbors(node) if vec in colors}
    return [c for c in range(1, max_colors + 1) if c not in usados]


def generar_eventos_dsatur(
    graph: nx.Graph, max_colors: int = 4
) -> Generator[Evento, None, Tuple[Dict[str, int], List[Evento]]]:
    # Estado de coloreo y log de eventos para la UI
    colores: Dict[str, int] = {}
    eventos: List[Evento] = []
    paso = 1
    nodos_pendientes = set(graph.nodes)

    while nodos_pendientes:
        # Recalcula saturaciones con el estado actual
        saturaciones = {
            n: len({colores[v] for v in graph.neighbors(n) if v in colores})
            for n in nodos_pendientes
        }
        # Selecciona por saturacion y desempata por grado
        max_sat = max(saturaciones.values()) if saturaciones else 0
        candidatos = [n for n, sat in saturaciones.items() if sat == max_sat]
        nodo = max(candidatos, key=lambda n: graph.degree(n))
        # Colores disponibles para el nodo elegido
        opciones = opciones_color(graph, colores, nodo, max_colors)
        vecinos_coloreados = sorted(
            (f"{vec} (c{colores[vec]})" for vec in graph.neighbors(nodo) if vec in colores),
            key=lambda x: x,
        )
        detalle_sel = (
            f"Nodo {nodo}: sat={saturaciones.get(nodo, 0)}, "
            f"grado={graph.degree(nodo)}, candidatos={','.join(map(str, candidatos))}"
        )
        evento_sel: Evento = {
            "paso": paso,
            "nodo": nodo,
            "accion": "seleccionar_nodo",
            "color": None,
            "saturacion": saturaciones.get(nodo, 0),
            "colores_posibles": opciones,
            "poda": False,
            "retroceso": False,
            "estado_colores": colores.copy(),
            "detalle": detalle_sel,
            "vecinos_coloreados": vecinos_coloreados,
            "criterio": "Mayor saturación; desempate por grado (DSATUR)",
            "candidatos": candidatos,
        }
        eventos.append(evento_sel)
        paso += 1
        yield evento_sel

        if not opciones:
            # No hay color valido con 4 colores => se registra fallo y se continua
            evento_fail: Evento = {
                "paso": paso,
                "nodo": nodo,
                "accion": "sin_color_disponible",
                "color": None,
                "saturacion": saturaciones.get(nodo, 0),
                "colores_posibles": [],
                "poda": False,
                "retroceso": True,
                "estado_colores": colores.copy(),
                "detalle": f"Sin color válido para nodo {nodo}; saturación={saturaciones.get(nodo, 0)}",
            }
            eventos.append(evento_fail)
            paso += 1
            yield evento_fail
            nodos_pendientes.remove(nodo)
            continue

        # Toma el color mas bajo disponible y lo asigna
        color = min(opciones)
        colores[nodo] = color
        vecinos_coloreados = sorted(
            (f"{vec} (c{colores[vec]})" for vec in graph.neighbors(nodo) if vec in colores),
            key=lambda x: x,
        )
        detalle_color = (
            f"Nodo {nodo}: asigna color {color} (opciones={opciones}); "
            f"vecinos usados={','.join(vecinos_coloreados) if vecinos_coloreados else 'ninguno'}"
        )
        evento_asigna: Evento = {
            "paso": paso,
            "nodo": nodo,
            "accion": "asignar_color",
            "color": color,
            "saturacion": saturaciones.get(nodo, 0),
            "colores_posibles": opciones,
            "poda": False,
            "retroceso": False,
            "estado_colores": colores.copy(),
            "detalle": detalle_color,
            "criterio": "Color más bajo disponible",
            "vecinos_coloreados": vecinos_coloreados,
        }
        eventos.append(evento_asigna)
        paso += 1
        yield evento_asigna
        nodos_pendientes.remove(nodo)

    # Evento final de estado (éxito o fallo de 4-coloreo)
    exito = len(colores) == len(graph.nodes) and all(
        colores.get(u) != colores.get(v) for u, v in graph.edges
    )
    evento_final: Evento = {
        "paso": paso,
        "nodo": None,
        "accion": "coloreo_exitoso" if exito else "coloreo_fallido",
        "color": None,
        "saturacion": None,
        "colores_posibles": [],
        "poda": False,
        "retroceso": False,
        "estado_colores": colores.copy(),
        "detalle": "Todos los nodos coloreados sin conflicto" if exito else "Se encontró conflicto",
    }
    eventos.append(evento_final)
    yield evento_final
    return colores, eventos


def ejecutar_dsatur(graph: nx.Graph, max_colors: int = 4) -> Tuple[Dict[str, int], List[Evento]]:
    generator = generar_eventos_dsatur(graph, max_colors=max_colors)
    eventos: List[Evento] = []
    ultimo_estado: Dict[str, int] = {}
    for evento in generator:
        eventos.append(evento)
        ultimo_estado = evento["estado_colores"]  # type: ignore[assignment]
    return ultimo_estado, eventos
