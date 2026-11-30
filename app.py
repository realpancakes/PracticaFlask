import math
import re
from flask import Flask, render_template, request, redirect, url_for, flash, abort
from mysql.connector import Error
import db

app = Flask(__name__)
app.secret_key = "clave_secreta_practica_inf133"

EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

# RUTA PRINCIPAL Y MANEJO DE ERRORES

@app.route("/")
def index():
    return redirect(url_for("listar_carreras"))

@app.errorhandler(404)
def pagina_no_encontrada(error):
    return render_template("404.html"), 404

# CRUD DE CARRERAS

@app.route("/carreras", methods=["GET"])
def listar_carreras():
    try:
        carreras = db.listar_carreras_con_conteo()
        return render_template("carreras/lista.html", carreras=carreras)
    except Error as e:
        flash(f"Error de base de datos al listar carreras: {e}", "danger")
        return render_template("carreras/lista.html", carreras=[])

@app.route("/carreras/nueva", methods=["GET", "POST"])
def crear_carrera():
    datos = {"nombre": "", "descripcion": ""}
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        datos = {"nombre": nombre, "descripcion": descripcion}

        errores = []
        if not nombre:
            errores.append("El nombre de la carrera es obligatorio.")
        elif len(nombre) > 100:
            errores.append("El nombre de la carrera no puede superar los 100 caracteres.")

        if len(descripcion) > 255:
            errores.append("La descripción no puede superar los 255 caracteres.")

        if not errores:
            try:
                if db.existe_nombre_carrera(nombre):
                    errores.append("Ya existe una carrera registrada con ese nombre.")
            except Error as e:
                errores.append(f"Error al verificar duplicados: {e}")

        if errores:
            for err in errores:
                flash(err, "danger")
            return render_template("carreras/form.html", carrera=datos, modo="crear")

        try:
            db.crear_carrera_db(nombre, descripcion if descripcion else None)
            flash("Carrera creada correctamente.", "success")
            return redirect(url_for("listar_carreras"))
        except Error as e:
            flash(f"No se pudo guardar la carrera: {e}", "danger")
            return render_template("carreras/form.html", carrera=datos, modo="crear")

    return render_template("carreras/form.html", carrera=datos, modo="crear")

@app.route("/carreras/<int:id>", methods=["GET"])
def detalle_carrera(id):
    carrera = db.obtener_carrera_por_id(id)
    if not carrera:
        abort(404)
    estudiantes = db.obtener_estudiantes_por_carrera(id)
    return render_template("carreras/detalle.html", carrera=carrera, estudiantes=estudiantes)

@app.route("/carreras/<int:id>/editar", methods=["GET", "POST"])
def editar_carrera(id):
    carrera_actual = db.obtener_carrera_por_id(id)
    if not carrera_actual:
        abort(404)

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        descripcion = request.form.get("descripcion", "").strip()
        datos = {"id": id, "nombre": nombre, "descripcion": descripcion}

        errores = []
        if not nombre:
            errores.append("El nombre de la carrera es obligatorio.")
        elif len(nombre) > 100:
            errores.append("El nombre de la carrera no puede superar los 100 caracteres.")

        if len(descripcion) > 255:
            errores.append("La descripción no puede superar los 255 caracteres.")

        if not errores:
            try:
                if db.existe_nombre_carrera(nombre, excluir_id=id):
                    errores.append("Ya existe otra carrera con ese nombre.")
            except Error as e:
                errores.append(f"Error al verificar duplicados: {e}")

        if errores:
            for err in errores:
                flash(err, "danger")
            return render_template("carreras/form.html", carrera=datos, modo="editar")

        try:
            db.actualizar_carrera_db(id, nombre, descripcion if descripcion else None)
            flash("Carrera actualizada correctamente.", "success")
            return redirect(url_for("listar_carreras"))
        except Error as e:
            flash(f"No se pudo actualizar la carrera: {e}", "danger")
            return render_template("carreras/form.html", carrera=datos, modo="editar")

    return render_template("carreras/form.html", carrera=carrera_actual, modo="editar")

@app.route("/carreras/<int:id>/eliminar", methods=["POST"])
def eliminar_carrera(id):
    carrera = db.obtener_carrera_por_id(id)
    if not carrera:
        abort(404)

    try:
        total_estudiantes = db.contar_estudiantes_en_carrera(id)
        if total_estudiantes > 0:
            flash(
                f"Advertencia: No se puede eliminar la carrera '{carrera['nombre']}' porque tiene {total_estudiantes} estudiante(s) asignado(s).",
                "warning"
            )
            return redirect(url_for("listar_carreras"))

        db.eliminar_carrera_db(id)
        flash("Carrera eliminada correctamente.", "success")
    except Error as e:
        flash(f"Error al eliminar la carrera: {e}", "danger")

    return redirect(url_for("listar_carreras"))

# CRUD DE ESTUDIANTES

@app.route("/estudiantes", methods=["GET"])
def listar_estudiantes():
    busqueda = request.args.get("q", "").strip()
    carrera_id = request.args.get("carrera_id", "").strip()
    pagina = request.args.get("page", 1, type=int)
    if pagina < 1:
        pagina = 1

    por_pagina = 5

    try:
        carreras = db.obtener_todas_carreras()
        estudiantes, total_registros = db.listar_estudiantes_paginado(
            busqueda=busqueda,
            carrera_id=carrera_id,
            pagina=pagina,
            por_pagina=por_pagina
        )
        total_paginas = max(1, math.ceil(total_registros / por_pagina))
        if pagina > total_paginas:
            pagina = total_paginas
            estudiantes, total_registros = db.listar_estudiantes_paginado(
                busqueda=busqueda,
                carrera_id=carrera_id,
                pagina=pagina,
                por_pagina=por_pagina
            )

        return render_template(
            "estudiantes/lista.html",
            estudiantes=estudiantes,
            carreras=carreras,
            busqueda=busqueda,
            carrera_id=carrera_id,
            pagina=pagina,
            total_paginas=total_paginas,
            total_registros=total_registros
        )
    except Error as e:
        flash(f"Error al listar estudiantes: {e}", "danger")
        return render_template(
            "estudiantes/lista.html",
            estudiantes=[],
            carreras=[],
            busqueda=busqueda,
            carrera_id=carrera_id,
            pagina=1,
            total_paginas=1,
            total_registros=0
        )

@app.route("/estudiantes/nuevo", methods=["GET", "POST"])
def crear_estudiante():
    carreras = db.obtener_todas_carreras()
    datos = {"nombre": "", "apellido": "", "correo": "", "carrera_id": ""}

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()
        correo = request.form.get("correo", "").strip()
        carrera_id = request.form.get("carrera_id", "").strip()

        datos = {
            "nombre": nombre,
            "apellido": apellido,
            "correo": correo,
            "carrera_id": carrera_id
        }

        errores = validar_estudiante(nombre, apellido, correo, carrera_id)

        if errores:
            for err in errores:
                flash(err, "danger")
            return render_template("estudiantes/form.html", estudiante=datos, carreras=carreras, modo="crear")

        try:
            db.crear_estudiante_db(nombre, apellido, correo, int(carrera_id))
            flash("Estudiante registrado correctamente.", "success")
            return redirect(url_for("listar_estudiantes"))
        except Error as e:
            flash(f"No se pudo registrar al estudiante: {e}", "danger")
            return render_template("estudiantes/form.html", estudiante=datos, carreras=carreras, modo="crear")

    return render_template("estudiantes/form.html", estudiante=datos, carreras=carreras, modo="crear")

@app.route("/estudiantes/<int:id>/editar", methods=["GET", "POST"])
def editar_estudiante(id):
    estudiante_actual = db.obtener_estudiante_por_id(id)
    if not estudiante_actual:
        abort(404)

    carreras = db.obtener_todas_carreras()

    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()
        correo = request.form.get("correo", "").strip()
        carrera_id = request.form.get("carrera_id", "").strip()

        datos = {
            "id": id,
            "nombre": nombre,
            "apellido": apellido,
            "correo": correo,
            "carrera_id": carrera_id
        }

        errores = validar_estudiante(nombre, apellido, correo, carrera_id, excluir_id=id)

        if errores:
            for err in errores:
                flash(err, "danger")
            return render_template("estudiantes/form.html", estudiante=datos, carreras=carreras, modo="editar")

        try:
            db.actualizar_estudiante_db(id, nombre, apellido, correo, int(carrera_id))
            flash("Estudiante actualizado correctamente.", "success")
            return redirect(url_for("listar_estudiantes"))
        except Error as e:
            flash(f"No se pudo actualizar al estudiante: {e}", "danger")
            return render_template("estudiantes/form.html", estudiante=datos, carreras=carreras, modo="editar")

    return render_template("estudiantes/form.html", estudiante=estudiante_actual, carreras=carreras, modo="editar")

@app.route("/estudiantes/<int:id>/eliminar", methods=["POST"])
def eliminar_estudiante(id):
    estudiante = db.obtener_estudiante_por_id(id)
    if not estudiante:
        abort(404)

    try:
        db.eliminar_estudiante_db(id)
        flash("Estudiante eliminado correctamente.", "success")
    except Error as e:
        flash(f"Error al eliminar el estudiante: {e}", "danger")

    return redirect(url_for("listar_estudiantes"))

# FUNCIÓN AUXILIAR DE VALIDACIÓN

def validar_estudiante(nombre, apellido, correo, carrera_id, excluir_id=None):
    errores = []

    if not nombre:
        errores.append("El nombre es obligatorio.")
    elif len(nombre) > 80:
        errores.append("El nombre no puede superar los 80 caracteres.")

    if not apellido:
        errores.append("El apellido es obligatorio.")
    elif len(apellido) > 80:
        errores.append("El apellido no puede superar los 80 caracteres.")

    if not correo:
        errores.append("El correo electrónico es obligatorio.")
    elif len(correo) > 120:
        errores.append("El correo no puede superar los 120 caracteres.")
    elif not EMAIL_REGEX.match(correo):
        errores.append("El formato del correo electrónico no es válido.")
    else:
        try:
            if db.existe_correo_estudiante(correo, excluir_id=excluir_id):
                errores.append("Ya existe un estudiante registrado con ese correo electrónico.")
        except Error as e:
            errores.append(f"Error al verificar el correo: {e}")

    if not carrera_id or not carrera_id.isdigit():
        errores.append("Debe seleccionar una carrera válida.")
    else:
        try:
            carrera = db.obtener_carrera_por_id(int(carrera_id))
            if not carrera:
                errores.append("La carrera seleccionada no existe.")
        except Error as e:
            errores.append(f"Error al verificar la carrera: {e}")

    return errores

if __name__ == "__main__":
    app.run(debug=True)