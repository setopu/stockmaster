
"""
Sebastian Torres Puertas
Instructor
Rembrandt Dali Muñoz Ardila
Servicio Nacional de Aprendizaje SENA
Centro de Gestión Agroempresarial del oriente
Análisis y Desarrollo de Software - ADSO (3186686)
2026

Corre en : http://localhost:5000

StockMaster - Backend del sistema de inventario
Proyecto formativo: Panadería Las Delicias
Tecnología: Flask + SQLite

Casos de uso / RF relacionados:
  - Verificar existencias          (RF-001, RF-002)
  - Ingresar producto a inventario (RF-003, RF-004, RF-005)
  - Vender producto                (RF-006, RF-007)
  - Validación de datos            (RF-008, RF-009)
"""

from flask import Flask, render_template, request, jsonify
import sqlite3
import os

# ---------------------------------------------------------------------------
# Configuración de la aplicación
# ---------------------------------------------------------------------------
app = Flask(__name__)

# Ruta de la base de datos SQLite (carpeta instance)
DB_PATH = os.path.join(os.path.dirname(__file__), "instance", "stockmaster.db")


def get_db():
    """
    Abre una conexión a la base de datos y configura el acceso por nombre de columna.
    Returns:
        sqlite3.Connection: Conexión lista para consultas.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Crea la tabla de productos si no existe e inserta datos de ejemplo.
    Se ejecuta al iniciar la aplicación.
    """
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_db()

    # Tabla productos: código único, nombre, descripción, precio y cantidad
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS productos (
            codigo      TEXT PRIMARY KEY,
            nombre      TEXT NOT NULL DEFAULT '',
            descripcion TEXT DEFAULT '',
            precio      REAL DEFAULT 0,
            cantidad    INTEGER NOT NULL DEFAULT 0
        )
        """
    )

    # Datos de ejemplo para pruebas (INSERT OR IGNORE evita duplicados)
    conn.execute(
        """
        INSERT OR IGNORE INTO productos
            (codigo, nombre, descripcion, precio, cantidad)
        VALUES
            ('Gi-233', 'Galleta Integral', 'Galleta de avena integral', 2500, 9),
            ('Pa-101', 'Pan Francés', 'Pan francés tradicional', 1500, 25),
            ('Cr-050', 'Croissant', 'Croissant de mantequilla', 3200, 4),
            ('Bo-012', 'Bollo de canela', 'Bollo dulce con canela', 2800, 12)
        """
    )
    conn.commit()
    conn.close()


# ---------------------------------------------------------------------------
# Rutas de la aplicación
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """
    Página principal: sirve la interfaz front-end (index.html).
    """
    return render_template("index.html")


@app.route("/api/verificar", methods=["POST"])
def verificar():
    """
    CU: Verificar cantidad de existencias.
    RF-001: Ingresar código y mostrar existencias.
    RF-002: Si el código no existe, indicar que se puede generar uno nuevo.

    Body JSON esperado: { "codigo": "Gi-233" }
    """
    data = request.get_json()
    codigo = (data.get("codigo") or "").strip()

    # Validación de entrada
    if not codigo:
        return jsonify({"ok": False, "error": "Debe ingresar un código de producto"})

    conn = get_db()
    row = conn.execute(
        "SELECT * FROM productos WHERE codigo = ?", (codigo,)
    ).fetchone()
    conn.close()

    if row:
        # Producto encontrado: devolver cantidad disponible
        return jsonify({
            "ok": True,
            "codigo": row["codigo"],
            "nombre": row["nombre"],
            "cantidad": row["cantidad"],
            "mensaje": f"Existencias: {row['cantidad']}",
        })
    else:
        # Código no existe → el front puede ofrecer generar uno nuevo (RF-002)
        return jsonify({
            "ok": False,
            "error": "El código ingresado no existe",
            "sugerir_nuevo": True,
        })


@app.route("/api/ingresar", methods=["POST"])
def ingresar():
    """
    CU: Ingresar producto a inventario.
    RF-003: Permitir ingreso verificando si ya existe.
    RF-004: Si existe, actualizar existencias y mostrar total.
    RF-005: Validar existencia previa antes de registrar como nuevo.
    RF-008: No permitir cantidades negativas o cero.

    Body JSON esperado: { "codigo": "...", "cantidad": 5, "nombre": "..." }
    """
    data = request.get_json()
    codigo = (data.get("codigo") or "").strip()
    cantidad = data.get("cantidad")
    nombre = (data.get("nombre") or "").strip()

    if not codigo:
        return jsonify({"ok": False, "error": "Debe ingresar un código de producto"})

    # Validar que la cantidad sea un entero positivo (RF-008, RF-009)
    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "La cantidad debe ser un número entero"})

    if cantidad <= 0:
        return jsonify({
            "ok": False,
            "error": "No se permiten cantidades negativas o cero",
        })

    conn = get_db()
    row = conn.execute(
        "SELECT * FROM productos WHERE codigo = ?", (codigo,)
    ).fetchone()

    if row:
        # Producto existente: sumar cantidad (RF-004)
        nueva = row["cantidad"] + cantidad
        conn.execute(
            "UPDATE productos SET cantidad = ? WHERE codigo = ?",
            (nueva, codigo),
        )
        conn.commit()
        conn.close()
        return jsonify({
            "ok": True,
            "codigo": codigo,
            "cantidad": nueva,
            "mensaje": f"Existencias actualizadas: {nueva}",
            "alerta": nueva < 5,  # RF-007
        })
    else:
        # Producto nuevo: registrar con código y cantidad (RF-003, RF-005)
        if not nombre:
            nombre = f"Producto {codigo}"
        conn.execute(
            "INSERT INTO productos (codigo, nombre, cantidad) VALUES (?, ?, ?)",
            (codigo, nombre, cantidad),
        )
        conn.commit()
        conn.close()
        return jsonify({
            "ok": True,
            "codigo": codigo,
            "cantidad": cantidad,
            "mensaje": f"Producto nuevo registrado. Existencias: {cantidad}",
            "alerta": cantidad < 5,
            "nuevo": True,
        })


@app.route("/api/generar_codigo", methods=["POST"])
def generar_codigo():
    """
    RF-002: Genera un código único automático con prefijo PR- (ej. PR-001).
    Se usa cuando el encargado intenta operar con un código que no existe.
    """
    conn = get_db()
    rows = conn.execute(
        "SELECT codigo FROM productos WHERE codigo LIKE 'PR-%'"
    ).fetchall()
    conn.close()

    max_num = 0
    for r in rows:
        try:
            num = int(r["codigo"].split("-")[1])
            if num > max_num:
                max_num = num
        except (IndexError, ValueError):
            pass

    nuevo = f"PR-{max_num + 1:03d}"
    return jsonify({"ok": True, "codigo": nuevo})


@app.route("/api/vender", methods=["POST"])
def vender():
    """
    CU: Vender producto.
    RF-006: Registrar venta, restar cantidad y mostrar restantes.
    RF-007: Alertar si tras la venta quedan menos de 5 unidades.
    RF-008: No permitir cantidades negativas o cero.

    Body JSON esperado: { "codigo": "...", "cantidad": 2 }
    """
    data = request.get_json()
    codigo = (data.get("codigo") or "").strip()
    cantidad = data.get("cantidad")

    if not codigo:
        return jsonify({"ok": False, "error": "Debe ingresar un código de producto"})

    try:
        cantidad = int(cantidad)
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "La cantidad debe ser un número entero"})

    if cantidad <= 0:
        return jsonify({
            "ok": False,
            "error": "No se permiten cantidades negativas o cero",
        })

    conn = get_db()
    row = conn.execute(
        "SELECT * FROM productos WHERE codigo = ?", (codigo,)
    ).fetchone()

    if not row:
        conn.close()
        return jsonify({
            "ok": False,
            "error": "El código ingresado no existe",
            "sugerir_nuevo": True,
        })

    # No permitir vender más de lo disponible
    if row["cantidad"] < cantidad:
        conn.close()
        return jsonify({
            "ok": False,
            "error": f"Solo hay {row['cantidad']} existencias disponibles",
        })

    nueva = row["cantidad"] - cantidad
    conn.execute(
        "UPDATE productos SET cantidad = ? WHERE codigo = ?",
        (nueva, codigo),
    )
    conn.commit()
    conn.close()

    return jsonify({
        "ok": True,
        "codigo": codigo,
        "cantidad": nueva,
        "mensaje": f"Existencias restantes: {nueva}",
        "alerta": nueva < 5,  # RF-007
    })


@app.route("/api/productos")
def listar():
    """
    Devuelve el listado completo de productos ordenado por nombre.
    Usado por el front-end para mostrar el inventario actual.
    """
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM productos ORDER BY nombre"
    ).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


# ---------------------------------------------------------------------------
# Punto de entrada
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()  # Crear tabla y datos de ejemplo si no existen
    # host=0.0.0.0 permite acceso en red local; debug=True recarga al guardar
    app.run(host="0.0.0.0", port=5000, debug=True)