"""
Backtracking (Branch and Bound) para 4-coloreo con registro de eventos.
"""
from __future__ import annotations

from typing import Dict, Generator, List, Tuple

import networkx as nx

Evento = Dict[str, object]


def es_color_valido(graph: nx.Graph, colors: Dict[str, int], node: str, color: int) -> bool:
    """Comprueba si el color no choca con ningún vecino ya coloreado."""
    return all(colors.get(vecino) != color for vecino in graph.neighbors(node))


def generar_eventos_backtracking(
    graph: nx.Graph, max_colors: int = 4
) -> Generator[Evento, None, Tuple[Dict[str, int], List[Evento]]]:
    # Estado de búsqueda y registro de eventos
    nodos = list(graph.nodes)
    colores: Dict[str, int] = {}
    eventos: List[Evento] = []
    paso = 1
    mejor_solucion: Dict[str, int] | None = None
    mejor_colores = max_colors

    def backtrack(indice: int) -> Generator[Evento, None, bool]:
        nonlocal paso, mejor_solucion, mejor_colores
        # Caso base: todos los nodos coloreados
        if indice == len(nodos):
            mejor_solucion = colores.copy()
            return True

        # Selecciona el nodo actual y calcula opciones
        nodo = nodos[indice]
        saturacion = len({colores[v] for v in graph.neighbors(nodo) if v in colores})
        colores_posibles = [
            c for c in range(1, max_colors + 1) if es_color_valido(graph, colores, nodo, c)
        ]

        evento_sel: Evento = {
            "paso": paso,
            "nodo": nodo,
            "accion": "seleccionar_nodo",
            "color": None,
            "saturacion": saturacion,
            "colores_posibles": colores_posibles,
            "poda": False,
            "retroceso": False,
            "estado_colores": colores.copy(),
        }
        eventos.append(evento_sel)
        paso += 1
        yield evento_sel

        if not colores_posibles:
            # Poda por falta de opciones
            evento_poda: Evento = {
                "paso": paso,
                "nodo": nodo,
                "accion": "poda",
                "color": None,
                "saturacion": saturacion,
                "colores_posibles": [],
                "poda": True,
                "retroceso": True,
                "estado_colores": colores.copy(),
            }
            eventos.append(evento_poda)
            paso += 1
            yield evento_poda
            return False

        for color in colores_posibles:
            colores[nodo] = color
            usado = len(set(colores.values()))
            # Intento de asignación
            evento_asignar: Evento = {
                "paso": paso,
                "nodo": nodo,
                "accion": "asignar_color",
                "color": color,
                "saturacion": saturacion,
                "colores_posibles": colores_posibles,
                "poda": False,
                "retroceso": False,
                "estado_colores": colores.copy(),
            }
            eventos.append(evento_asignar)
            paso += 1
            yield evento_asignar

            if usado > mejor_colores:
                # Poda por cota superior de colores
                evento_cota: Evento = {
                    "paso": paso,
                    "nodo": nodo,
                    "accion": "poda_cota_superior",
                    "color": color,
                    "saturacion": saturacion,
                    "colores_posibles": colores_posibles,
                    "poda": True,
                    "retroceso": True,
                    "estado_colores": colores.copy(),
                }
                eventos.append(evento_cota)
                paso += 1
                yield evento_cota
                del colores[nodo]
                continue

            resultado = yield from backtrack(indice + 1)
            if resultado:
                mejor_colores = min(mejor_colores, len(set(colores.values())))
                return True

            del colores[nodo]
            # Retroceso: no funcionó este color
            evento_back: Evento = {
                "paso": paso,
                "nodo": nodo,
                "accion": "retroceso",
                "color": color,
                "saturacion": saturacion,
                "colores_posibles": colores_posibles,
                "poda": False,
                "retroceso": True,
                "estado_colores": colores.copy(),
            }
            eventos.append(evento_back)
            paso += 1
            yield evento_back

        return False

    resultado = yield from backtrack(0)
    if resultado and mejor_solucion is not None:
        # Solución encontrada
        evento_final: Evento = {
            "paso": paso,
            "nodo": None,
            "accion": "solucion_encontrada",
            "color": None,
            "saturacion": None,
            "colores_posibles": [],
            "poda": False,
            "retroceso": False,
            "estado_colores": mejor_solucion.copy(),
        }
        eventos.append(evento_final)
        paso += 1
        yield evento_final
        return mejor_solucion, eventos

    # Si no hubo solución, emitir evento de fallo
    evento_fallo: Evento = {
        "paso": paso,
        "nodo": None,
        "accion": "sin_solucion",
        "color": None,
        "saturacion": None,
        "colores_posibles": [],
        "poda": False,
        "retroceso": False,
        "estado_colores": colores.copy(),
    }
    eventos.append(evento_fallo)
    paso += 1
    yield evento_fallo
    return {}, eventos


def ejecutar_backtracking(graph: nx.Graph, max_colors: int = 4) -> Tuple[Dict[str, int], List[Evento]]:
    generator = generar_eventos_backtracking(graph, max_colors=max_colors)
    eventos: List[Evento] = []
    ultimo_estado: Dict[str, int] = {}
    for evento in generator:
        eventos.append(evento)
        ultimo_estado = evento["estado_colores"]  # type: ignore[assignment]
    return ultimo_estado, eventos
