# Titulo: Manejo de la base de datos SQLite
# Autor: Adrián Carrera Ahumada
# Código: 225361598
# Fecha: 30/11/2026
# Descripcion: Unico modulo con sqlite3 y pandas; tablas, JOIN y consultas.

import sqlite3
from contextlib import closing
from typing import List, Optional, Tuple

import pandas as pd

ARCHIVO_BD: str = "nodos.db"
ARCHIVO_CSV: str = "nodos.csv"
ENCABEZADOS: List[str] = ["Origen", "Destino", "Peso"]

# Posibles resultados al guardar una conexion
AGREGADA: str = "agregada"
ACTUALIZADA: str = "actualizada"
SIN_CAMBIOS: str = "sin_cambios"

# Otros nombres para las excepciones de sqlite3. Asi app.py puede
# atrapar errores especificos de la base de datos sin importar sqlite3.
ErrorIntegridad = sqlite3.IntegrityError
ErrorOperacional = sqlite3.OperationalError
ErrorBaseDatos = sqlite3.DatabaseError

# Tabla 1: catalogo de nodos. Cada nombre aparece una sola vez.
SQL_CREAR_NODOS: str = """
CREATE TABLE IF NOT EXISTS nodos (
    id_nodo INTEGER PRIMARY KEY,
    nombre  TEXT NOT NULL UNIQUE CHECK (TRIM(nombre) <> '')
);
"""

# Tabla 2: conexiones. Solo guarda los id de los nodos (llaves foraneas).
SQL_CREAR_CONEXIONES: str = """
CREATE TABLE IF NOT EXISTS conexiones (
    id_conexion INTEGER PRIMARY KEY,
    id_origen   INTEGER NOT NULL,
    id_destino  INTEGER NOT NULL,
    peso        REAL    NOT NULL CHECK (peso > 0),
    FOREIGN KEY (id_origen)  REFERENCES nodos (id_nodo),
    FOREIGN KEY (id_destino) REFERENCES nodos (id_nodo),
    UNIQUE (id_origen, id_destino),
    CHECK (id_origen <> id_destino)
);
"""

# JOIN: se une "conexiones" con "nodos" dos veces, una para obtener
# el nombre del origen (alias o) y otra para el del destino (alias d)
SQL_CONEXIONES_JOIN: str = """
SELECT o.nombre AS origen,
       d.nombre AS destino,
       c.peso   AS peso
FROM conexiones AS c
JOIN nodos AS o ON c.id_origen = o.id_nodo
JOIN nodos AS d ON c.id_destino = d.id_nodo
ORDER BY c.id_conexion;
"""


def conectar() -> sqlite3.Connection:
    """Abre la conexion con nodos.db y activa las llaves foraneas."""
    conexion = sqlite3.connect(ARCHIVO_BD)
    # SQLite NO revisa las FOREIGN KEY si no se activa esta opcion
    conexion.execute("PRAGMA foreign_keys = ON;")
    return conexion


def inicializar_base_datos() -> None:
    """Crea las tablas nodos y conexiones si todavia no existen."""
    with closing(conectar()) as conexion:
        with conexion:
            conexion.execute(SQL_CREAR_NODOS)
            conexion.execute(SQL_CREAR_CONEXIONES)


def convertir_peso(texto: str) -> float:
    """Convierte un texto en un peso valido (numero mayor que 0).

    Si no se puede, lanza ValueError con un mensaje en espanol.
    """
    if texto.strip() == "":
        raise ValueError("el peso no puede quedar vacio")
    try:
        peso = float(texto)
    except ValueError:
        raise ValueError(f"el peso '{texto}' no es un numero")
    except TypeError:
        raise ValueError("el peso tiene un formato incorrecto")
    return peso


def contiene_numeros(texto: str) -> bool:
    """Regresa True si el texto tiene al menos un digito (0-9)."""
    for caracter in texto:
        if caracter.isdigit():
            return True
    return False


def limpiar_y_validar(
    origen: str, destino: str, peso: float
) -> Tuple[str, str, float]:
    """Quita espacios sobrantes y revisa que los datos sirvan para Dijkstra.

    Regresa (origen, destino, peso) ya limpios o lanza ValueError.
    """
    origen = origen.strip()
    destino = destino.strip()
    if origen == "" or destino == "":
        raise ValueError("el origen y el destino no pueden quedar vacios")
    if contiene_numeros(origen) or contiene_numeros(destino):
        raise ValueError("los nombres de los nodos no pueden llevar numeros")
    if origen == destino:
        raise ValueError("el origen y el destino deben ser distintos")
    if peso <= 0:
        raise ValueError("el peso debe ser mayor que 0")
    return origen, destino, peso


def obtener_o_crear_nodo(cursor: sqlite3.Cursor, nombre: str) -> int:
    """Regresa el id de un nodo; si no existe, primero lo inserta."""
    # 1. Buscar si el nodo ya esta en el catalogo
    cursor.execute("SELECT id_nodo FROM nodos WHERE nombre = ?;", (nombre,))
    fila = cursor.fetchone()
    if fila is not None:
        return fila[0]
    # 2. Si no existe, se inserta y se regresa el id que le toco
    cursor.execute("INSERT INTO nodos (nombre) VALUES (?);", (nombre,))
    return cursor.lastrowid


def buscar_conexion(
    cursor: sqlite3.Cursor, id_a: int, id_b: int
) -> Optional[Tuple[int, float]]:
    """Busca la conexion entre dos nodos en CUALQUIER sentido.

    El grafo es no dirigido: A-B y B-A son la misma conexion.
    Regresa (id_conexion, peso_guardado) o None si no existe.
    """
    cursor.execute(
        "SELECT id_conexion, peso FROM conexiones "
        "WHERE (id_origen = ? AND id_destino = ?) "
        "OR (id_origen = ? AND id_destino = ?);",
        (id_a, id_b, id_b, id_a),
    )
    return cursor.fetchone()


def guardar_conexion(origen: str, destino: str, peso: float) -> str:
    """Agrega una conexion nueva o actualiza el peso si ya existia.

    Regresa AGREGADA, ACTUALIZADA o SIN_CAMBIOS (si el peso es el mismo).
    Lanza ValueError si un dato es invalido.
    """
    origen, destino, peso = limpiar_y_validar(origen, destino, peso)

    with closing(conectar()) as conexion:
        # "with conexion" hace COMMIT si todo sale bien
        # y ROLLBACK (deshace los cambios) si ocurre un error
        with conexion:
            cursor = conexion.cursor()
            id_origen = obtener_o_crear_nodo(cursor, origen)
            id_destino = obtener_o_crear_nodo(cursor, destino)

            # Control de duplicados: primero se busca en ambos sentidos
            existente = buscar_conexion(cursor, id_origen, id_destino)

            if existente is None:
                # Marcadores ?: los valores nunca se pegan en el texto SQL
                cursor.execute(
                    "INSERT INTO conexiones (id_origen, id_destino, peso) "
                    "VALUES (?, ?, ?);",
                    (id_origen, id_destino, peso),
                )
                return AGREGADA

            id_conexion, peso_guardado = existente
            if peso_guardado == peso:
                return SIN_CAMBIOS

            # Ya existia con otro peso: se actualiza la MISMA fila
            cursor.execute(
                "UPDATE conexiones SET peso = ? WHERE id_conexion = ?;",
                (peso, id_conexion),
            )
            return ACTUALIZADA


def leer_conexiones() -> List[Tuple[str, str, float]]:
    """Consulta con JOIN todas las conexiones como (origen, destino, peso).

    Con esta lista se reconstruye el grafo en memoria.
    """
    with closing(conectar()) as conexion:
        cursor = conexion.cursor()
        cursor.execute(SQL_CONEXIONES_JOIN)
        filas = cursor.fetchall()

    conexiones: List[Tuple[str, str, float]] = []
    for origen, destino, peso in filas:
        conexiones.append((origen, destino, float(peso)))
    return conexiones


def tabla_conexiones() -> pd.DataFrame:
    """Regresa las conexiones (consultadas con JOIN) en un DataFrame."""
    with closing(conectar()) as conexion:
        tabla = pd.read_sql_query(SQL_CONEXIONES_JOIN, conexion)
    tabla.columns = ENCABEZADOS
    return tabla


def tabla_nodos() -> pd.DataFrame:
    """Regresa el catalogo de nodos en un DataFrame."""
    with closing(conectar()) as conexion:
        tabla = pd.read_sql_query(
            "SELECT id_nodo, nombre FROM nodos ORDER BY id_nodo;", conexion
        )
    tabla.columns = ["ID", "Nombre"]
    return tabla


def migrar_desde_csv(ruta: str = ARCHIVO_CSV) -> Tuple[int, List[str]]:
    """Copia a SQLite las conexiones del nodos.csv del Proyecto 3.

    Regresa (conexiones_agregadas, avisos). Las filas malas se omiten
    sin detener la migracion y las repetidas con otro peso se actualizan.
    Lanza FileNotFoundError si no existe el archivo y KeyError si le
    falta alguna columna.
    """
    try:
        # dtype=str y keep_default_na=False: todo se lee como texto
        # y las celdas vacias quedan como "" para que se puedan validar
        datos = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        raise ValueError(f"el archivo '{ruta}' esta vacio")
    except pd.errors.ParserError:
        raise ValueError(f"el archivo '{ruta}' tiene un formato incorrecto")

    for columna in ENCABEZADOS:
        if columna not in datos.columns:
            raise KeyError(columna)

    agregadas = 0
    avisos: List[str] = []
    numero_fila = 1  # la fila 1 es la de encabezados
    for _, fila in datos.iterrows():
        numero_fila += 1
        try:
            peso = convertir_peso(fila["Peso"])
            resultado = guardar_conexion(fila["Origen"], fila["Destino"],
                                         peso)
        except ValueError as error:
            avisos.append(f"Fila {numero_fila} omitida: {error}.")
        except sqlite3.IntegrityError:
            # Respaldo: la regla UNIQUE de la tabla detecto un duplicado
            avisos.append(f"Fila {numero_fila} omitida: ya estaba guardada.")
        else:
            # Solo se ejecuta si la fila no tuvo ningun error
            if resultado == AGREGADA:
                agregadas += 1
            elif resultado == ACTUALIZADA:
                avisos.append(f"Fila {numero_fila}: se actualizo el peso.")
            else:
                avisos.append(f"Fila {numero_fila}: ya estaba guardada.")
    return agregadas, avisos
