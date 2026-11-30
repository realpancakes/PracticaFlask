import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "academico",
    "charset": "utf8mb4"
}

def get_connection():
    return mysql.connector.connect(**DB_CONFIG)

# FUNCIONES PARA CARRERAS

def listar_carreras_con_conteo():
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        sql = """
            SELECT c.id, c.nombre, c.descripcion, COUNT(e.id) AS total_estudiantes
            FROM carreras c
            LEFT JOIN estudiantes e ON c.id = e.carrera_id
            GROUP BY c.id, c.nombre, c.descripcion
            ORDER BY c.id ASC
        """
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def obtener_todas_carreras():
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, nombre FROM carreras ORDER BY nombre ASC")
        return cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def obtener_carrera_por_id(carrera_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, nombre, descripcion FROM carreras WHERE id = %s", (carrera_id,))
        return cursor.fetchone()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def existe_nombre_carrera(nombre, excluir_id=None):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        if excluir_id is not None:
            sql = "SELECT id FROM carreras WHERE LOWER(nombre) = LOWER(%s) AND id != %s"
            cursor.execute(sql, (nombre, excluir_id))
        else:
            sql = "SELECT id FROM carreras WHERE LOWER(nombre) = LOWER(%s)"
            cursor.execute(sql, (nombre,))
        return cursor.fetchone() is not None
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def crear_carrera_db(nombre, descripcion):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "INSERT INTO carreras (nombre, descripcion) VALUES (%s, %s)"
        cursor.execute(sql, (nombre, descripcion))
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def actualizar_carrera_db(carrera_id, nombre, descripcion):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "UPDATE carreras SET nombre = %s, descripcion = %s WHERE id = %s"
        cursor.execute(sql, (nombre, descripcion, carrera_id))
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def contar_estudiantes_en_carrera(carrera_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT COUNT(*) AS total FROM estudiantes WHERE carrera_id = %s", (carrera_id,))
        res = cursor.fetchone()
        return res["total"] if res else 0
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def eliminar_carrera_db(carrera_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM carreras WHERE id = %s", (carrera_id,))
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

# FUNCIONES PARA ESTUDIANTES

def listar_estudiantes_paginado(busqueda="", carrera_id="", pagina=1, por_pagina=5):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)

        condiciones = []
        parametros = []

        if busqueda:
            condiciones.append("(e.apellido LIKE %s OR e.correo LIKE %s)")
            like_val = f"%{busqueda}%"
            parametros.extend([like_val, like_val])

        if carrera_id:
            condiciones.append("e.carrera_id = %s")
            parametros.append(carrera_id)

        where_clause = ""
        if condiciones:
            where_clause = "WHERE " + " AND ".join(condiciones)

        # Contar total de registros filtrados para la paginación
        sql_count = f"""
            SELECT COUNT(*) AS total
            FROM estudiantes e
            INNER JOIN carreras c ON e.carrera_id = c.id
            {where_clause}
        """
        cursor.execute(sql_count, tuple(parametros))
        total_registros = cursor.fetchone()["total"]

        # Obtener registros de la página actual
        offset = (pagina - 1) * por_pagina
        sql_data = f"""
            SELECT e.id, e.nombre, e.apellido, e.correo, e.carrera_id, c.nombre AS carrera_nombre
            FROM estudiantes e
            INNER JOIN carreras c ON e.carrera_id = c.id
            {where_clause}
            ORDER BY e.id ASC
            LIMIT %s OFFSET %s
        """
        params_data = list(parametros) + [por_pagina, offset]
        cursor.execute(sql_data, tuple(params_data))
        estudiantes = cursor.fetchall()

        return estudiantes, total_registros
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def obtener_estudiantes_por_carrera(carrera_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        sql = """
            SELECT id, nombre, apellido, correo
            FROM estudiantes
            WHERE carrera_id = %s
            ORDER BY apellido ASC, nombre ASC
        """
        cursor.execute(sql, (carrera_id,))
        return cursor.fetchall()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def obtener_estudiante_por_id(estudiante_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        sql = "SELECT id, nombre, apellido, correo, carrera_id FROM estudiantes WHERE id = %s"
        cursor.execute(sql, (estudiante_id,))
        return cursor.fetchone()
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def existe_correo_estudiante(correo, excluir_id=None):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        if excluir_id is not None:
            sql = "SELECT id FROM estudiantes WHERE LOWER(correo) = LOWER(%s) AND id != %s"
            cursor.execute(sql, (correo, excluir_id))
        else:
            sql = "SELECT id FROM estudiantes WHERE LOWER(correo) = LOWER(%s)"
            cursor.execute(sql, (correo,))
        return cursor.fetchone() is not None
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def crear_estudiante_db(nombre, apellido, correo, carrera_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = "INSERT INTO estudiantes (nombre, apellido, correo, carrera_id) VALUES (%s, %s, %s, %s)"
        cursor.execute(sql, (nombre, apellido, correo, carrera_id))
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def actualizar_estudiante_db(estudiante_id, nombre, apellido, correo, carrera_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        sql = """
            UPDATE estudiantes
            SET nombre = %s, apellido = %s, correo = %s, carrera_id = %s
            WHERE id = %s
        """
        cursor.execute(sql, (nombre, apellido, correo, carrera_id, estudiante_id))
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()

def eliminar_estudiante_db(estudiante_id):
    conn = None
    cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM estudiantes WHERE id = %s", (estudiante_id,))
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
        raise e
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()