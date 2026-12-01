# Titulo: Interfaz web de la red de transporte (Proyecto 4)
# Autor: Adrián Carrera Ahumada
# Código: 225361598
# Fecha: 30/11/2026
# Descripcion: App en Streamlit que guarda en SQLite y calcula con Dijkstra.

from typing import Dict, List, Tuple

import matplotlib.pyplot as plt
import networkx as nx
import streamlit as st

import db_handler
from grafos import Grafo


def construir_grafo(conexiones: List[Tuple[str, str, float]]) -> Grafo:
    """Crea un objeto Grafo a partir de una lista de conexiones."""
    grafo = Grafo()
    for origen, destino, peso in conexiones:
        grafo.agregar_arista(origen, destino, peso)
    return grafo


def sincronizar_memoria() -> None:
    """Lee la base de datos con JOIN y actualiza lo guardado en RAM.

    Solo se llama al abrir la pagina y despues de cada cambio en la BD.
    Los demas clics usan lo que ya esta en st.session_state.
    """
    conexiones = db_handler.leer_conexiones()
    st.session_state.grafo = construir_grafo(conexiones)
    st.session_state.tabla_conexiones = db_handler.tabla_conexiones()
    st.session_state.tabla_nodos = db_handler.tabla_nodos()
    # Si la red cambio, la ruta resaltada en el mapa ya no es valida
    st.session_state.ruta = []


def inicializar_estado() -> None:
    """Prepara la BD y carga el grafo UNA sola vez por sesion.

    Streamlit vuelve a ejecutar todo el archivo en cada clic. Gracias al
    'if', la lectura de la base de datos solo ocurre la primera vez.
    """
    if "grafo" in st.session_state:
        return
    try:
        db_handler.inicializar_base_datos()
        sincronizar_memoria()
    except db_handler.ErrorOperacional:
        st.error(f"No se pudo abrir {db_handler.ARCHIVO_BD}. Revisa que "
                 "no este bloqueada por otro programa.")
        st.stop()
    except db_handler.ErrorBaseDatos:
        st.error(f"{db_handler.ARCHIVO_BD} esta danado o no es una base "
                 "de datos SQLite.")
        st.stop()


def registrar_conexion(origen: str, destino: str, peso: float) -> None:
    """Guarda o actualiza la conexion en la BD y sincroniza la memoria."""
    try:
        resultado = db_handler.guardar_conexion(origen, destino, peso)
        # Solo se vuelve a leer la BD si de verdad cambio algo
        if resultado != db_handler.SIN_CAMBIOS:
            sincronizar_memoria()
    except ValueError as error:
        st.sidebar.error(f"Dato invalido: {error}.")
    except db_handler.ErrorIntegridad:
        st.sidebar.error("Esa conexion ya esta registrada.")
    except db_handler.ErrorOperacional:
        st.sidebar.error("No se pudo guardar: la base de datos esta "
                         "bloqueada (¿esta abierta en DBeaver?).")
    else:
        tramo = f"{origen.strip()} <-> {destino.strip()}"
        if resultado == db_handler.AGREGADA:
            st.sidebar.success(f"Guardada: {tramo} ({peso:g} min)")
        elif resultado == db_handler.ACTUALIZADA:
            st.sidebar.success(f"Peso actualizado: {tramo} ahora es "
                               f"{peso:g} min")
        else:
            st.sidebar.info(f"{tramo} ya tenia {peso:g} min. "
                            "No se hizo ningun cambio.")


def mostrar_registro() -> None:
    """Barra lateral con los campos para agregar una conexion."""
    st.sidebar.header("Registrar conexion")
    st.sidebar.caption("Si la conexion ya existe, se actualiza su peso.")
    with st.sidebar.form("formulario_registro", clear_on_submit=True):
        # placeholder: texto gris de ejemplo dentro del campo vacio
        origen = st.text_input("Nodo origen", placeholder="Solo letras, "
                               "ej. Plaza del Sol")
        destino = st.text_input("Nodo destino", placeholder="Solo letras, "
                                "ej. Minerva")
        # min_value impide escribir pesos negativos o cero
        peso = st.number_input("Peso (minutos)", min_value=0.5,
                               value=1.0, step=0.5)
        guardar = st.form_submit_button("Guardar conexion")
    if guardar:
        registrar_conexion(origen, destino, peso)


def mostrar_red() -> None:
    """Muestra un resumen y las tablas que vienen de la BD."""
    st.header("Red actual")
    grafo: Grafo = st.session_state.grafo

    if len(grafo.nodos) == 0:
        st.info("No hay conexiones. Registra una en la barra lateral.")
        return

    columna_nodos, columna_conexiones = st.columns(2)
    columna_nodos.metric("Nodos", len(grafo.nodos))
    columna_conexiones.metric("Conexiones",
                              len(st.session_state.tabla_conexiones))

    st.dataframe(st.session_state.tabla_conexiones, hide_index=True)
    with st.expander("Ver catalogo de nodos"):
        st.dataframe(st.session_state.tabla_nodos, hide_index=True)


def calcular_y_mostrar_ruta(grafo: Grafo, origen: str, destino: str) -> None:
    """Ejecuta Dijkstra y muestra el resultado."""
    if origen == destino:
        st.warning("Elige un nodo de destino distinto al de inicio.")
        return

    distancia, ruta = grafo.dijkstra(origen, destino)
    if distancia is None or ruta is None:
        st.session_state.ruta = []
        st.warning(f"No existe un camino entre {origen} y {destino}.")
        return

    # Se guarda la ruta para resaltarla en el mapa de la red
    st.session_state.ruta = ruta
    st.success("Ruta: " + " -> ".join(ruta))
    columna_costo, columna_paradas = st.columns(2)
    columna_costo.metric("Costo total", f"{distancia:g} min")
    columna_paradas.metric("Nodos en la ruta", len(ruta))


def mostrar_calculo_ruta() -> None:
    """Selectores de inicio y destino lado a lado, y boton para calcular."""
    st.header("Calcular ruta mas corta")
    grafo: Grafo = st.session_state.grafo
    # Las opciones salen de los nodos que ya estan en memoria (RAM)
    nombres = sorted(grafo.nodos)

    if len(nombres) < 2:
        st.info("Se necesitan al menos dos nodos para calcular una ruta.")
        return

    columna_inicio, columna_destino = st.columns(2)
    with columna_inicio:
        origen = st.selectbox("Nodo de inicio", nombres)
    with columna_destino:
        destino = st.selectbox("Nodo de destino", nombres, index=1)

    if st.button("Calcular ruta", type="primary"):
        calcular_y_mostrar_ruta(grafo, origen, destino)


def convertir_a_networkx(grafo: Grafo) -> nx.Graph:
    """Copia los nodos y conexiones de nuestro Grafo a uno de networkx.

    networkx solo se usa para DIBUJAR; Dijkstra sigue siendo el nuestro.
    """
    grafo_nx = nx.Graph()  # Graph = no dirigido, igual que nuestro grafo
    for nombre, nodo in grafo.nodos.items():
        grafo_nx.add_node(nombre)
        for vecino, peso in nodo.vecinos.items():
            grafo_nx.add_edge(nombre, vecino, peso=peso)
    return grafo_nx


def dibujar_grafo(grafo: Grafo, ruta: List[str]) -> plt.Figure:
    """Dibuja la red y pinta de rojo los nodos y tramos de la ruta."""
    grafo_nx = convertir_a_networkx(grafo)
    # seed fija: los nodos salen siempre en la misma posicion
    posiciones = nx.spring_layout(grafo_nx, seed=7)

    # Tramos de la ruta como pares: [A, B, C] -> [(A, B), (B, C)]
    tramos_ruta: List[Tuple[str, str]] = []
    for i in range(len(ruta) - 1):
        tramos_ruta.append((ruta[i], ruta[i + 1]))

    colores: List[str] = []
    for nombre in grafo_nx.nodes:
        if nombre in ruta:
            colores.append("tomato")
        else:
            colores.append("skyblue")

    etiquetas_peso: Dict[Tuple[str, str], str] = {}
    for origen, destino, datos in grafo_nx.edges(data=True):
        etiquetas_peso[(origen, destino)] = f"{datos['peso']:g}"

    figura, eje = plt.subplots(figsize=(9, 5))
    nx.draw_networkx_nodes(grafo_nx, posiciones, node_color=colores,
                           node_size=1800, ax=eje)
    nx.draw_networkx_labels(grafo_nx, posiciones, font_size=8, ax=eje)
    nx.draw_networkx_edges(grafo_nx, posiciones, edge_color="gray", ax=eje)
    nx.draw_networkx_edges(grafo_nx, posiciones, edgelist=tramos_ruta,
                           edge_color="red", width=3, ax=eje)
    nx.draw_networkx_edge_labels(grafo_nx, posiciones,
                                 edge_labels=etiquetas_peso, font_size=8,
                                 ax=eje)
    eje.axis("off")  # oculta el marco y los ejes X/Y
    return figura


def mostrar_grafo() -> None:
    """Muestra el mapa de la red con la ultima ruta calculada."""
    st.header("Mapa de la red")
    grafo: Grafo = st.session_state.grafo
    if len(grafo.nodos) == 0:
        return

    ruta: List[str] = st.session_state.ruta
    figura = dibujar_grafo(grafo, ruta)
    st.pyplot(figura)
    plt.close(figura)  # libera la memoria de la figura
    if len(ruta) > 0:
        st.caption("En rojo: ultima ruta calculada (" +
                   " -> ".join(ruta) + ").")


def mostrar_migracion() -> None:
    """Permite copiar a SQLite las conexiones del nodos.csv anterior."""
    with st.sidebar.expander("Importar nodos.csv (Proyecto 3)"):
        if not st.button("Importar CSV"):
            return
        try:
            agregadas, avisos = db_handler.migrar_desde_csv()
            sincronizar_memoria()
        except FileNotFoundError:
            st.error(f"No existe '{db_handler.ARCHIVO_CSV}'.")
        except KeyError as error:
            st.error(f"Al CSV le falta la columna {error}.")
        except ValueError as error:
            st.error(f"No se pudo importar: {error}.")
        except db_handler.ErrorOperacional:
            st.error("La base de datos esta bloqueada. Intenta de nuevo.")
        else:
            st.success(f"Se agregaron {agregadas} conexiones.")
            for aviso in avisos:
                st.warning(aviso)


def main() -> None:
    """Arma la pagina en orden, de arriba hacia abajo."""
    st.set_page_config(page_title="Red de transporte", layout="wide")
    st.title("Red de transporte - Dijkstra + SQLite")
    inicializar_estado()
    # El registro y la importacion van antes de la tabla para que los
    # cambios aparezcan en la tabla en el mismo clic
    mostrar_registro()
    mostrar_migracion()
    mostrar_red()
    mostrar_calculo_ruta()
    # El mapa va al final para que ya incluya la ruta recien calculada
    mostrar_grafo()


if __name__ == "__main__":
    main()
