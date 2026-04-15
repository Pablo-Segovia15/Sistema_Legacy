import streamlit as st
import pandas as pd
import io
from datetime import datetime
from reportlab.lib.pagesizes import letter, landscape
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Spacer, Paragraph
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from utils.db import get_db_connection
from utils.alertas import mostrar_alerta_error, mostrar_alerta_exito

def generar_reporte_pdf(df, titulo, subtitulo=""):
    """Genera un reporte PDF a partir de un DataFrame"""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(letter))
    styles = getSampleStyleSheet()
    
    # Estilo personalizado
    titulo_style = ParagraphStyle(
        'TituloStyle',
        parent=styles['Heading1'],
        fontSize=16,
        alignment=1,
        spaceAfter=20
    )
    
    subtitulo_style = ParagraphStyle(
        'SubtituloStyle',
        parent=styles['Normal'],
        fontSize=10,
        alignment=1,
        textColor=colors.grey,
        spaceAfter=30
    )
    
    elementos = []
    elementos.append(Paragraph(titulo, titulo_style))
    if subtitulo:
        elementos.append(Paragraph(f"Generado: {subtitulo}", subtitulo_style))
    elementos.append(Spacer(1, 0.2*inch))
    
    if not df.empty:
        # Preparar datos para la tabla
        data = [["ID", "N° Oficio", "Fecha", "Asunto", "Dependencia", "Estado", "Funcionario"]]
        for _, row in df.iterrows():
            data.append([
                str(row['id_oficio']),
                str(row['numero_oficio']),
                str(row['fecha_emision']),
                str(row['asunto'])[:60] + "..." if len(str(row['asunto'])) > 60 else str(row['asunto']),
                str(row['dependencia_origen']),
                "Activo" if row['estado'] == 'A' else "Cancelado",
                str(row['funcionario'])
            ])
        
        tabla = Table(data, repeatRows=1)
        tabla.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2E86AB')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('FONTSIZE', (0, 1), (-1, -1), 8),
        ]))
        elementos.append(tabla)
        
        # Pie de página con totales
        elementos.append(Spacer(1, 0.3*inch))
        elementos.append(Paragraph(f"Total de registros: {len(df)}", styles['Normal']))
    else:
        elementos.append(Paragraph("No hay datos para mostrar", styles['Normal']))
    
    doc.build(elementos)
    buffer.seek(0)
    return buffer

def menu_reportes():
    """Interfaz para generar reportes"""
    st.title("📊 Generación de Reportes")
    
    conn = get_db_connection()
    if conn is None:
        mostrar_alerta_error("Error de conexión a la base de datos")
        return
    
    tipo_reporte = st.selectbox(
        "Tipo de reporte",
        ["Todos los oficios", "Solo activos", "Solo cancelados", "Por rango de fechas", "Por funcionario"]
    )
    
    df = None
    titulo = ""
    
    if tipo_reporte == "Todos los oficios":
        df = pd.read_sql("""
            SELECT o.id_oficio, o.numero_oficio, o.fecha_emision, o.asunto, 
                   o.dependencia_origen, o.estado, f.nombre_completo as funcionario
            FROM oficios o
            LEFT JOIN funcionarios f ON o.funcionario_id = f.id_funcionario
            ORDER BY o.fecha_emision DESC
        """, conn)
        titulo = "Reporte General de Oficios"
    
    elif tipo_reporte == "Solo activos":
        df = pd.read_sql("""
            SELECT o.id_oficio, o.numero_oficio, o.fecha_emision, o.asunto, 
                   o.dependencia_origen, o.estado, f.nombre_completo as funcionario
            FROM oficios o
            LEFT JOIN funcionarios f ON o.funcionario_id = f.id_funcionario
            WHERE o.estado = 'A'
            ORDER BY o.fecha_emision DESC
        """, conn)
        titulo = "Reporte de Oficios Activos"
    
    elif tipo_reporte == "Solo cancelados":
        df = pd.read_sql("""
            SELECT o.id_oficio, o.numero_oficio, o.fecha_emision, o.asunto, 
                   o.dependencia_origen, o.estado, f.nombre_completo as funcionario,
                   c.razon as razon_cancelacion
            FROM oficios o
            LEFT JOIN funcionarios f ON o.funcionario_id = f.id_funcionario
            LEFT JOIN cancelaciones c ON o.id_oficio = c.oficio_id
            WHERE o.estado = 'C'
            ORDER BY o.fecha_emision DESC
        """, conn)
        titulo = "Reporte de Oficios Cancelados"
    
    elif tipo_reporte == "Por rango de fechas":
        col1, col2 = st.columns(2)
        with col1:
            fecha_desde = st.date_input("Fecha desde")
        with col2:
            fecha_hasta = st.date_input("Fecha hasta")
        
        if fecha_desde and fecha_hasta:
            # Convertir fechas a string para evitar problemas de tipo
            fecha_desde_str = fecha_desde.strftime('%Y-%m-%d')
            fecha_hasta_str = fecha_hasta.strftime('%Y-%m-%d')
            
            df = pd.read_sql("""
                SELECT o.id_oficio, o.numero_oficio, o.fecha_emision, o.asunto, 
                       o.dependencia_origen, o.estado, f.nombre_completo as funcionario
                FROM oficios o
                LEFT JOIN funcionarios f ON o.funcionario_id = f.id_funcionario
                WHERE o.fecha_emision BETWEEN %s AND %s
                ORDER BY o.fecha_emision DESC
            """, conn, params=[fecha_desde_str, fecha_hasta_str])
            titulo = f"Reporte de Oficios ({fecha_desde_str} al {fecha_hasta_str})"
    
    elif tipo_reporte == "Por funcionario":
        funcionarios_df = pd.read_sql("SELECT id_funcionario, nombre_completo FROM funcionarios", conn)
        if not funcionarios_df.empty:
            funcionario_seleccionado = st.selectbox("Seleccionar funcionario", funcionarios_df['nombre_completo'].tolist())
            
            if funcionario_seleccionado:
                funcionario_id = funcionarios_df[funcionarios_df['nombre_completo'] == funcionario_seleccionado]['id_funcionario'].values[0]
                # Convertir a int nativo
                funcionario_id = int(funcionario_id)
                
                df = pd.read_sql("""
                    SELECT o.id_oficio, o.numero_oficio, o.fecha_emision, o.asunto, 
                           o.dependencia_origen, o.estado, f.nombre_completo as funcionario
                    FROM oficios o
                    LEFT JOIN funcionarios f ON o.funcionario_id = f.id_funcionario
                    WHERE o.funcionario_id = %s
                    ORDER BY o.fecha_emision DESC
                """, conn, params=[funcionario_id])
                titulo = f"Reporte de Oficios - {funcionario_seleccionado}"
        else:
            st.info("No hay funcionarios registrados")
    
    conn.close()
    
    # Convertir columnas numéricas a tipos nativos
    if df is not None and not df.empty:
        if 'id_oficio' in df.columns:
            df['id_oficio'] = df['id_oficio'].astype(int)
    
    if df is not None and not df.empty:
        st.subheader("Vista previa")
        st.dataframe(df, use_container_width=True)
        
        if st.button("📄 Generar PDF", use_container_width=True):
            with st.spinner("Generando PDF..."):
                pdf_buffer = generar_reporte_pdf(df, titulo, datetime.now().strftime("%d/%m/%Y %H:%M"))
                st.download_button(
                    label="⬇️ Descargar PDF",
                    data=pdf_buffer,
                    file_name=f"reporte_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
                    mime="application/pdf",
                    use_container_width=True
                )
                mostrar_alerta_exito("PDF generado correctamente")
    elif df is not None:
        st.info("No hay datos para generar el reporte")