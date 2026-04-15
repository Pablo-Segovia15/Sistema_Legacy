import hashlib
import datetime
import re

def hash_password(password):
    """Encripta una contraseña usando SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def validar_email(email):
    """Valida formato de email"""
    patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(patron, email) is not None

def formatear_fecha(fecha):
    """Formatea fecha para mostrar"""
    if isinstance(fecha, datetime.date):
        return fecha.strftime("%d/%m/%Y")
    return fecha