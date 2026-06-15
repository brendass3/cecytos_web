from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector

app = Flask(__name__)
app.secret_key = "cambia_esta_clave"

db_config = {
    "host": "localhost",
    "user": "root",
    "password": "root123",
    "database": "cecytos_web",
    "auth_plugin": "mysql_native_password"
}

TABLAS = {
    "servicios": {
        "tabla": "servicios",
        "titulo": "Servicios",
        "campos": ["id", "nombre", "descripcion", "estado_servicio", "municipio", "colonia"]
    },
    "oficios": {
        "tabla": "oficios",
        "titulo": "Oficios",
        "campos": ["id", "nombre_oficio", "lugar_origen", "asunto", "nivel_urgencia"]
    },
    "emprendimientos": {
        "tabla": "emprendimientos",
        "titulo": "Emprendimientos",
        "campos": ["id", "nombre", "descripcion", "tipo_negocio", "fecha_creacion"]
    },
    "centros_salud": {
        "tabla": "centros_salud",
        "titulo": "Centros de salud",
        "campos": ["id", "nombre", "direccion", "accesibilidad", "telefono", "horario"]
    },
    "actividades_culturales": {
        "tabla": "actividades_culturales",
        "titulo": "Actividades culturales",
        "campos": ["id", "nombre", "descripcion", "lugar", "fecha_evento", "participacion_social"]
    }
}

def get_db():
    return mysql.connector.connect(**db_config)

def login_requerido():
    return "rol" in session

def rol_requerido(*roles):
    return session.get("rol") in roles

@app.after_request
def no_cache(response):
    response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
    response.headers["Pragma"] = "no-cache"
    response.headers["Expires"] = "0"
    return response

@app.route("/")
def inicio():
    return render_template("index.html")

@app.route("/iniciosesion")
def sesion_usuario():
    return render_template("iniciosesion.html")

@app.route("/login_admin")
def sesion_admin():
    return render_template("login_admin.html")

@app.route("/login_programador")
def sesion_programador():
    return render_template("login_programador.html")

@app.route("/registrar_usuario", methods=["POST"])
def registrar_usuario():
    nombre = request.form.get("nombre")
    correo = request.form.get("correo")
    contraseña = request.form.get("contraseña")

    if not nombre or not correo or not contraseña:
        flash("Completa todos los campos", "error")
        return redirect(url_for("sesion_usuario"))

    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            "INSERT INTO usuarios (nombre, correo, contraseña, rol) VALUES (%s, %s, %s, %s)",
            (nombre, correo, contraseña, "usuario")
        )
        db.commit()
        flash("Usuario registrado correctamente", "success")
    except Exception:
        db.rollback()
        flash("No se pudo registrar el usuario", "error")
    finally:
        cursor.close()
        db.close()

    return redirect(url_for("sesion_usuario"))

def login_por_rol(correo, contraseña, rol, exito, fallo):
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute(
        "SELECT id, nombre, correo, rol FROM usuarios WHERE correo=%s AND contraseña=%s AND rol=%s",
        (correo, contraseña, rol)
    )
    usuario = cursor.fetchone()
    cursor.close()
    db.close()

    if usuario:
        session["user_id"] = usuario["id"]
        session["usuario"] = usuario["nombre"]
        session["rol"] = usuario["rol"]
        return redirect(url_for(exito))
    flash("Credenciales incorrectas", "error")
    return redirect(url_for(fallo))

@app.route("/login_usuario", methods=["POST"])
def login_usuario():
    return login_por_rol(request.form.get("correo"), request.form.get("contraseña"), "usuario", "panel_usuario", "sesion_usuario")

@app.route("/login_admin_post", methods=["POST"])
def login_admin_post():
    return login_por_rol(request.form.get("correo"), request.form.get("contraseña"), "admin", "panel_admin", "sesion_admin")

@app.route("/login_programador_post", methods=["POST"])
def login_programador_post():
    return login_por_rol(request.form.get("correo"), request.form.get("contraseña"), "programador", "panel_programador", "sesion_programador")

@app.route("/panel_usuario")
def panel_usuario():
    if not rol_requerido("usuario"):
        return redirect(url_for("sesion_usuario"))

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) AS total FROM favoritos WHERE usuario_id=%s", (session["user_id"],))
    favs = cursor.fetchone()["total"]
    cursor.execute("SELECT COUNT(*) AS total FROM solicitudes WHERE usuario_id=%s", (session["user_id"],))
    sol = cursor.fetchone()["total"]
    cursor.close()
    db.close()

    return render_template("panel_usuario.html", usuario=session.get("usuario"), favoritos=favs, solicitudes=sol)

@app.route("/usuario/favoritos")
def usuario_favoritos():
    if not login_requerido():
        return redirect(url_for("sesion_usuario"))
    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("""
        SELECT f.id, f.modulo, f.registro_id
        FROM favoritos f
        WHERE f.usuario_id=%s
        ORDER BY f.id DESC
    """, (session["user_id"],))
    datos = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template("usuario_favoritos.html", usuario=session.get("usuario"), datos=datos)

@app.route("/usuario/solicitudes", methods=["GET", "POST"])
def usuario_solicitudes():
    if not login_requerido():
        return redirect(url_for("sesion_usuario"))

    if request.method == "POST":
        tema = request.form.get("tema")
        mensaje = request.form.get("mensaje")
        if not tema or not mensaje:
            flash("Completa el formulario", "error")
            return redirect(url_for("usuario_solicitudes"))
        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute(
                "INSERT INTO solicitudes (usuario_id, tema, mensaje) VALUES (%s, %s, %s)",
                (session["user_id"], tema, mensaje)
            )
            db.commit()
            flash("Solicitud enviada correctamente", "success")
            return redirect(url_for("usuario_solicitudes"))
        except Exception:
            db.rollback()
            flash("No se pudo enviar la solicitud", "error")
        finally:
            cursor.close()
            db.close()

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT * FROM solicitudes WHERE usuario_id=%s ORDER BY id DESC", (session["user_id"],))
    datos = cursor.fetchall()
    cursor.close()
    db.close()
    return render_template("usuario_solicitudes.html", usuario=session.get("usuario"), datos=datos)

@app.route("/usuario/buscar", methods=["GET", "POST"])
def usuario_buscar():
    if not login_requerido():
        return redirect(url_for("sesion_usuario"))

    resultados = []
    modulo = None
    termino = request.values.get("q", "").strip()
    if request.method == "POST" and termino:
        modulo = request.form.get("modulo")
        if modulo in TABLAS:
            info = TABLAS[modulo]
            db = get_db()
            cursor = db.cursor(dictionary=True)
            cursor.execute(f"SELECT * FROM {info['tabla']} WHERE " + " OR ".join([f"{c} LIKE %s" for c in info["campos"] if c != "id"]), tuple([f"%{termino}%"] * (len(info["campos"]) - 1)))
            resultados = cursor.fetchall()
            cursor.close()
            db.close()

    return render_template("usuario_buscar.html", usuario=session.get("usuario"), tablas=TABLAS, resultados=resultados, modulo=modulo, q=termino)

@app.route("/usuario/favorito/agregar/<modulo>/<int:registro_id>")
def favorito_agregar(modulo, registro_id):
    if not login_requerido() or modulo not in TABLAS:
        return redirect(url_for("sesion_usuario"))
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(
            "INSERT INTO favoritos (usuario_id, modulo, registro_id) VALUES (%s, %s, %s)",
            (session["user_id"], modulo, registro_id)
        )
        db.commit()
        flash("Agregado a favoritos", "success")
    except Exception:
        db.rollback()
        flash("No se pudo agregar a favoritos", "error")
    finally:
        cursor.close()
        db.close()
    return redirect(url_for("panel_usuario"))

@app.route("/panel_admin")
def panel_admin():
    if not rol_requerido("admin"):
        return redirect(url_for("sesion_admin"))

    modulo = request.args.get("modulo", "servicios")
    if modulo not in TABLAS:
        modulo = "servicios"
    info = TABLAS[modulo]

    db = get_db()
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) AS total FROM usuarios")
    total_usuarios = cursor.fetchone()["total"]
    cursor.execute("SELECT id, nombre, correo, rol FROM usuarios ORDER BY id DESC")
    usuarios = cursor.fetchall()
    cursor.execute(f"SELECT * FROM {info['tabla']} ORDER BY id DESC")
    registros = cursor.fetchall()
    cursor.close()
    db.close()

    return render_template(
        "panel_admin.html",
        usuario=session.get("usuario"),
        total_usuarios=total_usuarios,
        usuarios=usuarios,
        registros=registros,
        tablas=TABLAS,
        modulo=modulo,
        info=info
    )

@app.route("/admin/agregar/<modulo>", methods=["GET", "POST"])
def admin_agregar(modulo):
    if not rol_requerido("admin") or modulo not in TABLAS:
        return redirect(url_for("sesion_admin"))
    info = TABLAS[modulo]

    if request.method == "POST":
        campos = [c for c in info["campos"] if c != "id"]
        valores = [request.form.get(c) for c in campos]
        db = get_db()
        cursor = db.cursor()
        try:
            cursor.execute(
                f"INSERT INTO {info['tabla']} ({', '.join(campos)}) VALUES ({', '.join(['%s'] * len(campos))})",
                valores
            )
            db.commit()
            flash("Registro agregado correctamente", "success")
            return redirect(url_for("panel_admin", modulo=modulo))
        except Exception:
            db.rollback()
            flash("No se pudo agregar el registro", "error")
        finally:
            cursor.close()
            db.close()

    return render_template("admin_agregar.html", usuario=session.get("usuario"), info=info, modulo=modulo)

@app.route("/admin/editar/<modulo>/<int:id>", methods=["GET", "POST"])
def admin_editar(modulo, id):
    if not rol_requerido("admin") or modulo not in TABLAS:
        return redirect(url_for("sesion_admin"))
    info = TABLAS[modulo]
    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        campos = [c for c in info["campos"] if c != "id"]
        valores = [request.form.get(c) for c in campos]
        try:
            cursor.execute(
                f"UPDATE {info['tabla']} SET " + ", ".join([f"{c}=%s" for c in campos]) + " WHERE id=%s",
                valores + [id]
            )
            db.commit()
            flash("Registro actualizado correctamente", "success")
            return redirect(url_for("panel_admin", modulo=modulo))
        except Exception:
            db.rollback()
            flash("No se pudo actualizar el registro", "error")
        finally:
            cursor.close()
            db.close()

    cursor.execute(f"SELECT * FROM {info['tabla']} WHERE id=%s", (id,))
    registro = cursor.fetchone()
    cursor.close()
    db.close()
    return render_template("admin_editar.html", usuario=session.get("usuario"), info=info, registro=registro, modulo=modulo)

@app.route("/admin/eliminar/<modulo>/<int:id>", methods=["POST"])
def admin_eliminar(modulo, id):
    if not rol_requerido("admin") or modulo not in TABLAS:
        return redirect(url_for("sesion_admin"))
    info = TABLAS[modulo]
    db = get_db()
    cursor = db.cursor()
    try:
        cursor.execute(f"DELETE FROM {info['tabla']} WHERE id=%s", (id,))
        db.commit()
        flash("Registro eliminado correctamente", "success")
    except Exception:
        db.rollback()
        flash("No se pudo eliminar el registro", "error")
    finally:
        cursor.close()
        db.close()
    return redirect(url_for("panel_admin", modulo=modulo))

@app.route("/panel_programador")
def panel_programador():
    if not rol_requerido("programador"):
        return redirect(url_for("sesion_programador"))
    return render_template("panel_programador.html", usuario=session.get("usuario"))

@app.route("/programador/rutas")
def programador_rutas():
    if not rol_requerido("programador"):
        return redirect(url_for("sesion_programador"))
    return render_template("programador_rutas.html", usuario=session.get("usuario"))

@app.route("/programador/bd")
def programador_bd():
    if not rol_requerido("programador"):
        return redirect(url_for("sesion_programador"))
    return render_template("programador_bd.html", usuario=session.get("usuario"))

@app.route("/volver")
def volver():
    return redirect(request.referrer or url_for("inicio"))

@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada correctamente", "success")
    return redirect(url_for("inicio"))

if __name__ == "__main__":
    app.run(debug=True)