import streamlit as st
import pandas as pd
import hashlib
from datetime import datetime
from utils.db import get_db_connection, convertir_id_nativo
from modules.auditoria import registrar_auditoria

def hash_password(password):
    """Encripta una contraseña usando SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def obtener_nivel_usuario(usuario_id):
    """Obtiene el nivel de un usuario por su ID"""
    conn = get_db_connection()
    if conn is None:
        return None
    
    # Convertir ID a nativo
    usuario_id = convertir_id_nativo(usuario_id)
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT nivel, nivel_texto FROM usuarios WHERE id_usuario = %s", (usuario_id,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    return user

def obtener_nivel_por_nombre(usuario_nombre):
    """Obtiene el nivel de un usuario por su nombre"""
    conn = get_db_connection()
    if conn is None:
        return {'nivel': 3, 'nivel_texto': 'usuario_comun'}
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT id_usuario, nivel, nivel_texto FROM usuarios WHERE nombre_usuario = %s", (usuario_nombre,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    if user is None:
        return {'nivel': 3, 'nivel_texto': 'usuario_comun'}
    
    # Si nivel_texto es None, asignar valor por defecto
    if user.get('nivel_texto') is None:
        nivel_texto_map = {1: 'super_usuario', 2: 'administrador', 3: 'usuario_comun'}
        user['nivel_texto'] = nivel_texto_map.get(user['nivel'], 'usuario_comun')
    
    return user

def es_super_usuario(usuario_nombre):
    """Verifica si un usuario es Super Usuario"""
    nivel = obtener_nivel_por_nombre(usuario_nombre)
    return nivel and nivel['nivel'] == 1

def es_administrador(usuario_nombre):
    """Verifica si un usuario es Administrador o Superior"""
    nivel = obtener_nivel_por_nombre(usuario_nombre)
    return nivel and nivel['nivel'] <= 2

def puede_crear_administradores(usuario_nombre):
    """Verifica si el usuario puede crear administradores (solo Super Usuario)"""
    nivel = obtener_nivel_por_nombre(usuario_nombre)
    return nivel and nivel['nivel'] == 1

def puede_eliminar_administradores(usuario_nombre):
    """Verifica si el usuario puede eliminar administradores (solo Super Usuario)"""
    nivel = obtener_nivel_por_nombre(usuario_nombre)
    return nivel and nivel['nivel'] == 1

def listar_usuarios(usuario_actual=None):
    """Lista todos los usuarios con sus niveles"""
    conn = get_db_connection()
    if conn is None:
        return pd.DataFrame()
    
    nivel_actual = obtener_nivel_por_nombre(usuario_actual) if usuario_actual else None
    nivel_actual_valor = nivel_actual['nivel'] if nivel_actual else 99
    
    query = """
        SELECT id_usuario, nombre_usuario, nivel, nivel_texto, 
               fecha_creacion, ultimo_acceso
        FROM usuarios
        ORDER BY nivel ASC, nombre_usuario ASC
    """
    df = pd.read_sql(query, conn)
    conn.close()
    
    # Convertir la columna id_usuario a int nativo
    if not df.empty and 'id_usuario' in df.columns:
        df['id_usuario'] = df['id_usuario'].apply(lambda x: int(x) if pd.notna(x) else x)
    
    # Filtrar usuarios que el usuario actual no puede ver/modificar
    if usuario_actual and nivel_actual_valor:
        df = df[df['nivel'] > nivel_actual_valor]
    
    return df

def crear_usuario(usuario_creador, nombre_usuario, password, nivel, email_usuario):
    """Crea un nuevo usuario con el nivel especificado"""
    conn = get_db_connection()
    if conn is None:
        return False, "Error de conexión"
    
    cursor = conn.cursor()
    
    # Verificar permisos del creador
    creador_nivel = obtener_nivel_por_nombre(usuario_creador)
    if creador_nivel is None:
        return False, "Usuario creador no encontrado"
    
    # Validaciones según nivel del creador
    if creador_nivel['nivel'] == 1:  # Super Usuario
        pass
    elif creador_nivel['nivel'] == 2:  # Administrador
        if nivel <= 2:
            return False, "Los administradores solo pueden crear usuarios de nivel común"
    else:
        return False, "No tienes permiso para crear usuarios"
    
    # Verificar si el usuario ya existe
    cursor.execute("SELECT id_usuario FROM usuarios WHERE nombre_usuario = %s", (nombre_usuario,))
    if cursor.fetchone():
        cursor.close()
        conn.close()
        return False, "El nombre de usuario ya existe"
    
    # Verificar si el email ya existe
    cursor.execute("SELECT id_usuario FROM usuarios WHERE email = %s", (email_usuario,))
    if cursor.fetchone():
        cursor.close()
        conn.close()
        return False, "El correo electrónico ya está registrado"
    
    # Crear usuario
    password_hash = hash_password(password)
    nivel_texto = {1: 'super_usuario', 2: 'administrador', 3: 'usuario_comun'}.get(nivel, 'usuario_comun')
    
    try:
        cursor.execute(
            """INSERT INTO usuarios (nombre_usuario, contrasena, nivel, nivel_texto, email, fecha_creacion)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (nombre_usuario, password_hash, nivel, nivel_texto, email_usuario, datetime.now())
        )
        conn.commit()
        
        # Enviar correo de bienvenida
        from modules.recuperacion import enviar_correo_bienvenida
        nivel_nombre = {1: 'Super Usuario', 2: 'Administrador', 3: 'Usuario Común'}.get(nivel, 'Usuario')
        enviar_correo_bienvenida(email_usuario, nombre_usuario, password, nivel_nombre)
        
        registrar_auditoria(
            usuario_creador, 
            "CREAR_USUARIO", 
            "usuarios", 
            cursor.lastrowid,
            None,
            f"Usuario: {nombre_usuario}, Nivel: {nivel}, Email: {email_usuario}"
        )
        
        return True, f"Usuario '{nombre_usuario}' creado correctamente. Se ha enviado un correo de bienvenida."
    except Exception as e:
        return False, f"Error: {e}"
    finally:
        cursor.close()
        conn.close()

def eliminar_usuario(usuario_eliminador, usuario_id):
    """Elimina un usuario (con validaciones de nivel)"""
    conn = get_db_connection()
    if conn is None:
        return False, "Error de conexión"
    
    cursor = conn.cursor(dictionary=True)
    
    # Convertir usuario_id a int nativo
    usuario_id = convertir_id_nativo(usuario_id)
    
    # Obtener información del usuario a eliminar
    cursor.execute("SELECT nombre_usuario, nivel FROM usuarios WHERE id_usuario = %s", (usuario_id,))
    usuario_a_eliminar = cursor.fetchone()
    
    if not usuario_a_eliminar:
        cursor.close()
        conn.close()
        return False, "Usuario no encontrado"
    
    # Obtener nivel del eliminador
    eliminador_nivel = obtener_nivel_por_nombre(usuario_eliminador)
    
    # Validaciones
    if usuario_a_eliminar['nombre_usuario'] == usuario_eliminador:
        cursor.close()
        conn.close()
        return False, "No puedes eliminarte a ti mismo"
    
    if usuario_a_eliminar['nivel'] == 1:
        cursor.close()
        conn.close()
        return False, "No se puede eliminar al Super Usuario"
    
    if eliminador_nivel['nivel'] >= usuario_a_eliminar['nivel']:
        cursor.close()
        conn.close()
        return False, "No puedes eliminar a un usuario de nivel igual o superior"
    
    # Eliminar usuario
    cursor.execute("DELETE FROM usuarios WHERE id_usuario = %s", (usuario_id,))
    conn.commit()
    
    registrar_auditoria(
        usuario_eliminador,
        "ELIMINAR_USUARIO",
        "usuarios",
        usuario_id,
        f"Usuario: {usuario_a_eliminar['nombre_usuario']}",
        "Eliminado"
    )
    
    cursor.close()
    conn.close()
    return True, f"Usuario '{usuario_a_eliminar['nombre_usuario']}' eliminado"

def cambiar_nivel_usuario(usuario_cambiador, usuario_id, nuevo_nivel):
    """Cambia el nivel de un usuario"""
    conn = get_db_connection()
    if conn is None:
        return False, "Error de conexión"
    
    cursor = conn.cursor(dictionary=True)
    
    # Convertir usuario_id a int nativo
    usuario_id = convertir_id_nativo(usuario_id)
    
    # Obtener información del usuario a modificar
    cursor.execute("SELECT nombre_usuario, nivel FROM usuarios WHERE id_usuario = %s", (usuario_id,))
    usuario_a_cambiar = cursor.fetchone()
    
    if not usuario_a_cambiar:
        cursor.close()
        conn.close()
        return False, "Usuario no encontrado"
    
    # Obtener nivel del cambiador
    cambiador_nivel = obtener_nivel_por_nombre(usuario_cambiador)
    
    # Validaciones
    if usuario_a_cambiar['nombre_usuario'] == usuario_cambiador:
        cursor.close()
        conn.close()
        return False, "No puedes cambiar tu propio nivel"
    
    if usuario_a_cambiar['nivel'] == 1:
        cursor.close()
        conn.close()
        return False, "No se puede cambiar el nivel del Super Usuario"
    
    if cambiador_nivel['nivel'] >= usuario_a_cambiar['nivel']:
        cursor.close()
        conn.close()
        return False, "No puedes cambiar el nivel de un usuario igual o superior"
    
    # Solo Super Usuario puede crear otros administradores (nivel 2)
    if nuevo_nivel == 2 and cambiador_nivel['nivel'] != 1:
        cursor.close()
        conn.close()
        return False, "Solo el Super Usuario puede crear administradores"
    
    # No se puede asignar nivel 1 (Super Usuario) desde este método
    if nuevo_nivel == 1:
        cursor.close()
        conn.close()
        return False, "Para asignar Super Usuario, usa la función especial"
    
    # Actualizar nivel
    nivel_texto = {2: 'administrador', 3: 'usuario_comun'}.get(nuevo_nivel, 'usuario_comun')
    cursor.execute(
        "UPDATE usuarios SET nivel = %s, nivel_texto = %s WHERE id_usuario = %s",
        (nuevo_nivel, nivel_texto, usuario_id)
    )
    conn.commit()
    
    registrar_auditoria(
        usuario_cambiador,
        "CAMBIAR_NIVEL",
        "usuarios",
        usuario_id,
        f"Nivel anterior: {usuario_a_cambiar['nivel']}",
        f"Nivel nuevo: {nuevo_nivel}"
    )
    
    cursor.close()
    conn.close()
    return True, f"Nivel cambiado a {nivel_texto}"

def cambiar_contrasena(usuario_cambiador, usuario_id, nueva_contrasena):
    """Cambia la contraseña de un usuario (con validaciones)"""
    conn = get_db_connection()
    if conn is None:
        return False, "Error de conexión"
    
    cursor = conn.cursor(dictionary=True)
    
    # Convertir usuario_id a int nativo
    usuario_id = convertir_id_nativo(usuario_id)
    
    # Obtener información del usuario
    cursor.execute("SELECT nombre_usuario, nivel FROM usuarios WHERE id_usuario = %s", (usuario_id,))
    usuario_a_cambiar = cursor.fetchone()
    
    if not usuario_a_cambiar:
        cursor.close()
        conn.close()
        return False, "Usuario no encontrado"
    
    # Obtener nivel del cambiador
    cambiador_nivel = obtener_nivel_por_nombre(usuario_cambiador)
    
    # Validaciones
    if usuario_a_cambiar['nombre_usuario'] == usuario_cambiador:
        # Puede cambiar su propia contraseña
        pass
    elif cambiador_nivel['nivel'] >= usuario_a_cambiar['nivel']:
        cursor.close()
        conn.close()
        return False, "No puedes cambiar la contraseña de un usuario de nivel igual o superior"
    
    # Cambiar contraseña
    nuevo_hash = hash_password(nueva_contrasena)
    cursor.execute("UPDATE usuarios SET contrasena = %s WHERE id_usuario = %s", (nuevo_hash, usuario_id))
    conn.commit()
    
    registrar_auditoria(
        usuario_cambiador,
        "CAMBIAR_CONTRASENA",
        "usuarios",
        usuario_id,
        None,
        f"Usuario: {usuario_a_cambiar['nombre_usuario']}"
    )
    
    cursor.close()
    conn.close()
    return True, "Contraseña cambiada correctamente"

def transferir_super_usuario(usuario_actual, nuevo_super_usuario_id):
    """Transfiere el rol de Super Usuario a otro usuario (solo puede hacerlo el Super Usuario actual)"""
    conn = get_db_connection()
    if conn is None:
        return False, "Error de conexión"
    
    cursor = conn.cursor(dictionary=True)
    
    # Convertir nuevo_super_usuario_id a int nativo
    nuevo_super_usuario_id = convertir_id_nativo(nuevo_super_usuario_id)
    
    # Verificar que el usuario actual es Super Usuario
    actual_nivel = obtener_nivel_por_nombre(usuario_actual)
    if actual_nivel is None or actual_nivel['nivel'] != 1:
        cursor.close()
        conn.close()
        return False, "Solo el Super Usuario puede transferir su puesto"
    
    # Obtener el nuevo Super Usuario
    cursor.execute("SELECT nombre_usuario, nivel FROM usuarios WHERE id_usuario = %s", (nuevo_super_usuario_id,))
    nuevo_super = cursor.fetchone()
    
    if not nuevo_super:
        cursor.close()
        conn.close()
        return False, "Usuario destino no encontrado"
    
    if nuevo_super['nivel'] == 1:
        cursor.close()
        conn.close()
        return False, "Ya hay otro Super Usuario"
    
    # Transferir: el actual pasa a ser administrador, el otro a Super Usuario
    cursor.execute("UPDATE usuarios SET nivel = 2, nivel_texto = 'administrador' WHERE nombre_usuario = %s", (usuario_actual,))
    cursor.execute("UPDATE usuarios SET nivel = 1, nivel_texto = 'super_usuario' WHERE id_usuario = %s", (nuevo_super_usuario_id,))
    conn.commit()
    
    registrar_auditoria(
        usuario_actual,
        "TRANSFERIR_SUPER_USUARIO",
        "usuarios",
        nuevo_super_usuario_id,
        f"Super Usuario anterior: {usuario_actual}",
        f"Nuevo Super Usuario: {nuevo_super['nombre_usuario']}"
    )
    
    cursor.close()
    conn.close()
    return True, f"El Super Usuario ahora es {nuevo_super['nombre_usuario']}. Tu nuevo nivel es Administrador."

def obtener_estadisticas_usuarios():
    """Obtiene estadísticas de usuarios por nivel"""
    conn = get_db_connection()
    if conn is None:
        return pd.DataFrame()
    
    df = pd.read_sql("""
        SELECT nivel, nivel_texto, COUNT(*) as cantidad
        FROM usuarios
        GROUP BY nivel, nivel_texto
        ORDER BY nivel ASC
    """, conn)
    conn.close()
    
    # Convertir columnas numéricas
    if not df.empty:
        df['cantidad'] = df['cantidad'].apply(lambda x: int(x) if pd.notna(x) else x)
    
    return df