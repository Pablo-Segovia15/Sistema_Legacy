import streamlit as st
import datetime
from utils.db import get_db_connection
from utils.helpers import hash_password

def verificar_login(usuario, password):
    """Verifica credenciales de usuario y devuelve su nivel"""
    conn = get_db_connection()
    
    if conn is None:
        return None, "Error de conexión a la base de datos"
    
    cursor = conn.cursor(dictionary=True)
    password_hash = hash_password(password)
    
    try:
        cursor.execute(
            """SELECT id_usuario, nombre_usuario, nivel, nivel_texto 
               FROM usuarios 
               WHERE nombre_usuario = %s AND contrasena = %s""",
            (usuario, password_hash)
        )
        user = cursor.fetchone()
        
        if user:
            # Actualizar último acceso
            try:
                cursor.execute("SHOW COLUMNS FROM usuarios LIKE 'ultimo_acceso'")
                tiene_ultimo_acceso = cursor.fetchone() is not None
                if tiene_ultimo_acceso:
                    cursor.execute("UPDATE usuarios SET ultimo_acceso = %s WHERE id_usuario = %s",
                                   (datetime.datetime.now(), user['id_usuario']))
                conn.commit()
            except:
                pass
            
            cursor.close()
            conn.close()
            return user, None
        
        cursor.close()
        conn.close()
        return None, "Usuario o contraseña incorrectos"
        
    except Exception as e:
        cursor.close()
        conn.close()
        return None, f"Error: {e}"

def registrar_auditoria(usuario, accion, tabla=None, registro_id=None, datos_anteriores=None, datos_nuevos=None):
    """Registra una acción en la bitácora"""
    conn = get_db_connection()
    if conn is None:
        return
    
    cursor = conn.cursor()
    try:
        cursor.execute(
            """INSERT INTO auditoria (usuario, accion, tabla_afectada, registro_id, datos_anteriores, datos_nuevos)
               VALUES (%s, %s, %s, %s, %s, %s)""",
            (usuario, accion, tabla, registro_id, datos_anteriores, datos_nuevos)
        )
        conn.commit()
    except Exception as e:
        print(f"Error en auditoría: {e}")
    finally:
        cursor.close()
        conn.close()

def verificar_permiso(nivel_requerido):
    """Verifica si el usuario actual tiene el nivel requerido"""
    if 'nivel' not in st.session_state:
        return False
    
    nivel_actual = st.session_state.nivel
    # nivel_requerido: 1=SuperUsuario, 2=Admin, 3=UsuarioComun
    return nivel_actual <= nivel_requerido