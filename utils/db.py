import mysql.connector
import streamlit as st
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "1234",
    "database": "sistema_oficios"
}

def get_db_connection():
    """Retorna una NUEVA conexión a la base de datos MySQL"""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        st.error(f"Error de conexión MySQL: {e}")
        return None

def convertir_a_nativo(valor):
    """Convierte numpy types a tipos nativos de Python"""
    if hasattr(valor, 'item'):  # numpy.int64, numpy.float64, etc.
        return valor.item()
    return valor

def convertir_id_nativo(valor):
    """Convierte cualquier valor a int nativo de Python (especial para IDs)"""
    if valor is None:
        return None
    if hasattr(valor, 'item'):
        return valor.item()
    return int(valor)