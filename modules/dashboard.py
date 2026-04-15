import streamlit as st
import pandas as pd
import plotly.express as px
from utils.db import get_db_connection

def mostrar_dashboard():
    """Muestra el dashboard con gráficos y métricas"""
    st.title("📊 Dashboard de Gestión de Oficios")
    
    conn = get_db_connection()
    
    # Métricas principales
    col1, col2, col3, col4 = st.columns(4)
    
    df_oficios = pd.read_sql("SELECT * FROM oficios", conn)
    total_oficios = len(df_oficios)
    activos = len(df_oficios[df_oficios['estado'] == 'A'])
    cancelados = len(df_oficios[df_oficios['estado'] == 'C'])
    
    # Oficios del mes actual
    df_oficios['fecha_emision'] = pd.to_datetime(df_oficios['fecha_emision'])
    oficios_mes = len(df_oficios[df_oficios['fecha_emision'].dt.month == pd.Timestamp.now().month])
    
    col1.metric("📄 Total de Oficios", total_oficios)
    col2.metric("✅ Activos", activos, delta=f"{activos - cancelados}" if activos > cancelados else None)
    col3.metric("❌ Cancelados", cancelados)
    col4.metric("📅 Este mes", oficios_mes)
    
    # Gráfico 1: Oficios por mes
    st.subheader("📈 Oficios registrados por mes")
    df_oficios['año_mes'] = df_oficios['fecha_emision'].dt.strftime('%Y-%m')
    oficios_por_mes = df_oficios.groupby('año_mes').size().reset_index(name='cantidad')
    
    if not oficios_por_mes.empty:
        fig1 = px.bar(oficios_por_mes, x='año_mes', y='cantidad', title="Cantidad de oficios por mes")
        st.plotly_chart(fig1, use_container_width=True)
    else:
        st.info("No hay datos suficientes para mostrar el gráfico")
    
    # Gráfico 2: Distribución por estado
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🥧 Distribución por estado")
        estados = df_oficios['estado'].value_counts().reset_index()
        estados.columns = ['estado', 'cantidad']
        estados['estado'] = estados['estado'].map({'A': 'Activos', 'C': 'Cancelados'})
        fig2 = px.pie(estados, values='cantidad', names='estado', title="Proporción de oficios")
        st.plotly_chart(fig2, use_container_width=True)
    
    with col2:
        st.subheader("🏢 Top funcionarios")
        df_funcionarios = pd.read_sql("""
            SELECT f.nombre_completo, COUNT(o.id_oficio) as total
            FROM funcionarios f
            LEFT JOIN oficios o ON f.id_funcionario = o.funcionario_id
            GROUP BY f.id_funcionario
            ORDER BY total DESC
            LIMIT 5
        """, conn)
        
        if not df_funcionarios.empty:
            fig3 = px.bar(df_funcionarios, x='nombre_completo', y='total', title="Oficios por funcionario")
            st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("No hay datos")
    
    conn.close()