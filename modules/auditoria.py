import streamlit as st
import pandas as pd
from datetime import datetime
from utils.db import get_db_connection

def registrar_auditoria(usuario, accion, tabla=None, registro_id=None, datos_anteriores=None, datos_nuevos=None):
    """Registra una acción en la bitácora de auditoría"""
    conn = get_db_connection()
    if conn is None:
        return
    
    cursor = conn.cursor()
    try:
        # Verificar si la tabla auditoria existe
        cursor.execute("SHOW TABLES LIKE 'auditoria'")
        existe = cursor.fetchone()
        
        if existe:
            cursor.execute(
                """INSERT INTO auditoria (usuario, accion, tabla_afectada, registro_id, datos_anteriores, datos_nuevos, fecha_hora)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (usuario, accion, tabla, registro_id, datos_anteriores, datos_nuevos, datetime.now())
            )
            conn.commit()
    except Exception as e:
        print(f"Error en auditoría: {e}")
    finally:
        cursor.close()
        conn.close()

def mostrar_bitacora():
    """Muestra la bitácora de auditoría"""
    st.subheader("📋 Bitácora de Auditoría")
    
    conn = get_db_connection()
    if conn is None:
        st.error("Error de conexión a la base de datos")
        return
    
    # Verificar si la tabla existe
    cursor = conn.cursor()
    cursor.execute("SHOW TABLES LIKE 'auditoria'")
    existe = cursor.fetchone()
    cursor.close()
    
    if not existe:
        st.warning("La tabla de auditoría aún no existe. Se creará automáticamente cuando se realicen acciones.")
        # Crear la tabla auditoría si no existe
        crear_tabla_auditoria()
        return
    
    # Filtros
    col1, col2 = st.columns(2)
    with col1:
        usuario_filtro = st.text_input("Filtrar por usuario")
    with col2:
        accion_filtro = st.selectbox("Filtrar por acción", ["Todas", "LOGIN", "LOGOUT", "CREAR", "EDITAR", "CANCELAR", "ELIMINAR", "CREAR_USUARIO", "ELIMINAR_USUARIO", "CAMBIAR_NIVEL", "CAMBIAR_CONTRASENA", "TRANSFERIR_SUPER_USUARIO"])
    
    query = "SELECT * FROM auditoria WHERE 1=1"
    params = []
    
    if usuario_filtro:
        query += " AND usuario LIKE %s"
        params.append(f"%{usuario_filtro}%")
    if accion_filtro != "Todas":
        query += " AND accion = %s"
        params.append(accion_filtro)
    
    query += " ORDER BY fecha_hora DESC LIMIT 100"
    
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    
    if not df.empty:
        st.dataframe(df, use_container_width=True)
        st.caption(f"Mostrando los últimos {len(df)} registros")
    else:
        st.info("No hay registros en la bitácora")

def crear_tabla_auditoria():
    """Crea la tabla de auditoría si no existe"""
    conn = get_db_connection()
    if conn is None:
        return
    
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS auditoria (
            id_auditoria INT PRIMARY KEY AUTO_INCREMENT,
            usuario VARCHAR(50) NOT NULL,
            accion VARCHAR(50) NOT NULL,
            tabla_afectada VARCHAR(50),
            registro_id INT,
            datos_anteriores TEXT,
            datos_nuevos TEXT,
            ip_address VARCHAR(45),
            fecha_hora DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    cursor.close()
    conn.close()
    print("✅ Tabla de auditoría creada")