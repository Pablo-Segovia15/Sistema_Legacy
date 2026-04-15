import streamlit as st
import pandas as pd
from datetime import datetime
from utils.db import get_db_connection

def busqueda_avanzada():
    """Búsqueda avanzada con filtros combinados"""
    st.title("🔍 Búsqueda Avanzada de Oficios")
    
    conn = get_db_connection()
    
    # Filtros en columnas
    col1, col2 = st.columns(2)
    
    with col1:
        numero_oficio = st.text_input("Número de oficio")
        fecha_desde = st.date_input("Fecha desde", value=None)
        asunto = st.text_input("Texto libre en asunto")
    
    with col2:
        estado = st.selectbox("Estado", ["Todos", "A", "C"], format_func=lambda x: {"Todos": "Todos", "A": "Activos", "C": "Cancelados"}[x])
        fecha_hasta = st.date_input("Fecha hasta", value=None)
        funcionario = st.text_input("Funcionario")
    
    # Filtro por año dinámico
    años_disponibles = pd.read_sql("SELECT DISTINCT YEAR(fecha_emision) as año FROM oficios ORDER BY año DESC", conn)
    años_opciones = ["Todos"] + [str(año) for año in años_disponibles['año'].tolist()] if not años_disponibles.empty else ["Todos"]
    año_filtro = st.selectbox("Año", años_opciones)
    
    # Botón de búsqueda
    if st.button("🔎 Buscar", use_container_width=True):
        query = """
            SELECT o.id_oficio, o.numero_oficio, o.fecha_emision, o.asunto, 
                   o.dependencia_origen, o.estado, f.nombre_completo as funcionario
            FROM oficios o
            LEFT JOIN funcionarios f ON o.funcionario_id = f.id_funcionario
            WHERE 1=1
        """
        params = []
        
        if numero_oficio:
            query += " AND o.numero_oficio LIKE %s"
            params.append(f"%{numero_oficio}%")
        
        if fecha_desde:
            query += " AND o.fecha_emision >= %s"
            params.append(fecha_desde)
        
        if fecha_hasta:
            query += " AND o.fecha_emision <= %s"
            params.append(fecha_hasta)
        
        if estado != "Todos":
            query += " AND o.estado = %s"
            params.append(estado)
        
        if asunto:
            query += " AND o.asunto LIKE %s"
            params.append(f"%{asunto}%")
        
        if funcionario:
            query += " AND f.nombre_completo LIKE %s"
            params.append(f"%{funcionario}%")
        
        if año_filtro != "Todos":
            query += " AND YEAR(o.fecha_emision) = %s"
            params.append(int(año_filtro))
        
        query += " ORDER BY o.fecha_emision DESC"
        
        df = pd.read_sql(query, conn, params=params)
        
        if not df.empty:
            st.subheader(f"📋 Resultados: {len(df)} oficio(s) encontrado(s)")
            st.dataframe(df, use_container_width=True)
            
            # Exportar a CSV
            csv = df.to_csv(index=False).encode('utf-8')
            st.download_button(
                label="📥 Exportar a CSV",
                data=csv,
                file_name=f"busqueda_oficios_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )
        else:
            st.info("No se encontraron oficios con esos criterios")
    
    conn.close()