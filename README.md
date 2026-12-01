# Proyecto 4: Persistencia con SQLite y Buenas Prácticas

**Alumno:** Adrián Carrera Ahumada
**Código:** 225361598
**Materia:** Programación III (Unidad 4)

> ✏️ **Borra esta nota antes de entregar.** El profesor pide que la
> descripción y la conclusión estén escritas **con tus propias palabras**.
> Las partes entre `[corchetes]` son para que las redactes tú.

## ¿Qué es el programa?

[Explica en 3 o 4 líneas, sin tecnicismos, qué hace. Idea: es una página
donde registro lugares de Guadalajara y los minutos entre ellos, y el
programa me dice la ruta más rápida de un lugar a otro.]

## ¿Cómo funciona?

[Cuéntalo con tus palabras. Puntos que conviene mencionar:]

- Los datos ya no están en `nodos.csv`, ahora están en la base de datos
  `nodos.db`, con dos tablas: `nodos` (cada lugar una sola vez) y
  `conexiones` (los tramos y sus minutos).
- Al abrir la página se lee la base de datos una sola vez (con un `JOIN`) y
  el grafo se guarda en `st.session_state`.
- En la barra lateral se registran conexiones nuevas; se guardan en la base
  de datos y la memoria se actualiza.
- La ruta más corta se calcula con Dijkstra eligiendo el inicio y el destino
  en dos listas desplegables.

## Estructura

| Archivo | Descripción |
|---|---|
| `app.py` | Interfaz visual en Streamlit (sin sqlite3 ni pandas) |
| `db_handler.py` | Todo lo de SQLite y pandas: tablas, JOIN y migración del CSV |
| `grafos.py` | Clases `Nodo` y `Grafo` con Dijkstra (desde el Proyecto 1) |
| `nodos.db` | Base de datos con la red de transporte de prueba |
| `requirements.txt` | Librerías con su versión y para qué se usan |

## Herramientas

- Python [tu versión, la ves con `python3 --version`]
- SQLite (módulo `sqlite3` incluido en Python)
- Streamlit, pandas y flake8 (ver `requirements.txt`)
- DBeaver [tu versión] para revisar las tablas, las llaves foráneas y los
  registros

## Cómo ejecutarlo

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Para revisar el estilo:

```bash
flake8
```

## Conclusión de la materia

[Tu reflexión personal sobre Programación III:]

- **Qué aprendí en el semestre:** [...]
- **Qué temas o dinámicas me gustaron más:** [...]
- **Qué no me gustó:** [...]
- **Qué áreas puedo mejorar:** [...]
