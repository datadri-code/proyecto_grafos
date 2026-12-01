# Proyecto 4: Persistencia con SQLite y Buenas Prácticas

**Alumno:** Adrián Carrera Ahumada  
**Código:** 225361598  
**Materia:** Programación III (Unidad 4)

Sitio web que permite registrar lugares con el tiempo estimado de desplazamiento entre sí y que permite determinar la ruta más rápida entre dos lugares dados. También permite añadir nuevos lugares y actualizar el tiempo estimado de desplazamiento para rutas ya registradas. Asimismo, muestra de forma gráfica los nodos y sus pesos, y destaca en rojo la ruta consultada. En principio, se cargaron lugares del Área Metropolitana de Guadalajara.

El cálculo de la ruta se realiza empleando el algoritmo de Dijkstra. Tiene la estructura  Funciona de forma modular con la siguiente estructura:

| Archivo | Descripción |
| --- | --- |
| `app.py` | Interfaz visual en Streamlit |
| `db_handler.py` | Todo lo de SQLite y pandas: tablas, JOIN |
| `grafos.py` | Clases `Nodo` y `Grafo` con Dijkstra |
| `nodos.db` | Base de datos con la red de transporte de prueba (AMG) |
| `requirements.txt` | Librerías con su versión y para qué se usan |

## Herramientas

- Python 
- SQLite 
- Streamlit, pandas y flake8 
- DBeaver para revisar las tablas, las llaves foráneas y los  
    registros

Para ver los detalles de las versiones, consultar archivo requeriments.txt

## Sobre la materia

Este ha sido el mejor curso de programación que he tenido en la licenciatura. Resalto la actitud del profesor y el enfoque práctico de las sesiones en las cuales codeábamos directamente. En lo personal, me hubiera gustado tener más tiempo para repasar y estudiar mejor los temas vistos en clase, que resultaban interesantes.