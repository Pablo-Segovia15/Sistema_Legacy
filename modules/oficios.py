import pandas as pd
from utils.db import get_db_connection, convertir_a_nativo

def crear_oficio(numero_oficio, fecha_emision, asunto, dependencia_origen, funcionario_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """INSERT INTO oficios 
               (numero_oficio, fecha_emision, asunto, dependencia_origen, estado, funcionario_id)
               VALUES (%s, %s, %s, %s, 'A', %s)""",
            (numero_oficio, fecha_emision, asunto, dependencia_origen, funcionario_id)
        )
        conn.commit()
        return True, "Oficio creado correctamente"
    except Exception as e:
        return False, f"Error: {e}"
    finally:
        cursor.close()
        conn.close()

def buscar_oficios(filtro_numero=None, filtro_estado=None):
    conn = get_db_connection()
    query = """
        SELECT o.id_oficio, o.numero_oficio, o.fecha_emision, o.asunto, 
               o.dependencia_origen, o.estado, f.nombre_completo as funcionario
        FROM oficios o
        LEFT JOIN funcionarios f ON o.funcionario_id = f.id_funcionario
        WHERE 1=1
    """
    params = []
    if filtro_numero:
        query += " AND o.numero_oficio LIKE %s"
        params.append(f"%{filtro_numero}%")
    if filtro_estado and filtro_estado != "Todos":
        query += " AND o.estado = %s"
        params.append(filtro_estado)
    
    df = pd.read_sql(query, conn, params=params)
    conn.close()
    
    # Convertir numpy types
    for col in df.select_dtypes(include=['int64', 'float64']).columns:
        df[col] = df[col].apply(lambda x: int(x) if pd.notna(x) else x)
    
    return df

def editar_oficio(oficio_id, numero_oficio, asunto, dependencia_origen, funcionario_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    
    oficio_id = convertir_a_nativo(oficio_id)
    funcionario_id = convertir_a_nativo(funcionario_id)
    
    cursor.execute(
        """UPDATE oficios 
           SET numero_oficio = %s, asunto = %s, dependencia_origen = %s, funcionario_id = %s
           WHERE id_oficio = %s""",
        (numero_oficio, asunto, dependencia_origen, funcionario_id, oficio_id)
    )
    conn.commit()
    cursor.close()
    conn.close()
    return True, "Oficio actualizado"

def cancelar_oficio(oficio_id, razon, usuario):
    from datetime import date
    conn = get_db_connection()
    cursor = conn.cursor()
    
    oficio_id = convertir_a_nativo(oficio_id)
    
    try:
        cursor.execute("UPDATE oficios SET estado = 'C' WHERE id_oficio = %s", (oficio_id,))
        cursor.execute(
            """INSERT INTO cancelaciones (oficio_id, fecha_cancelacion, razon, usuario_cancela)
               VALUES (%s, %s, %s, %s)""",
            (oficio_id, date.today(), razon, usuario)
        )
        conn.commit()
        return True, "Oficio cancelado correctamente"
    except Exception as e:
        return False, f"Error: {e}"
    finally:
        cursor.close()
        conn.close()

def cargar_funcionarios():
    conn = get_db_connection()
    df = pd.read_sql("SELECT id_funcionario, nombre_completo FROM funcionarios", conn)
    conn.close()
    return df