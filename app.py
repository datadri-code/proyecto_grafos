# Titulo: Interfaz web de la red de transporte (Proyecto 4)
# Autor: Adrián Carrera Ahumada
# Código: 225361598
# Fecha: 30/11/2026
# Descripcion: App en Streamlit que guarda en SQLite y calcula con Dijkstra.

from typing import List, Tuple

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
    """Guarda la conexion en la BD y sincroniza la memoria."""
    try:
        db_handler.insertar_conexion(origen, destino, peso)
        sincronizar_memoria()
    except ValueError as error:
        st.sidebar.error(f"Dato invalido: {error}.")
    except db_handler.ErrorIntegridad:
        st.sidebar.error("Esa conexion ya esta registrada.")
    except db_handler.ErrorOperacional:
        st.sidebar.error("No se pudo guardar: la base de datos esta "
                         "bloqueada (¿esta abierta en DBeaver?).")
    else:
        st.sidebar.success(f"Guardada: {origen.strip()} <-> "
                           f"{destino.strip()} ({peso})")


def mostrar_registro() -> None:
    """Barra lateral con los campos para agregar una conexion."""
    st.sidebar.header("Registrar conexion")
    with st.sidebar.form("formulario_registro", clear_on_submit=True):
        origen = st.text_input("Nodo origen")
        destino = st.text_input("Nodo destino")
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
        st.warning(f"No existe un camino entre {origen} y {destino}.")
        return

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


if __name__ == "__main__":
    main()
