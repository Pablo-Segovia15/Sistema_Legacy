import streamlit as st
import smtplib
import secrets
import hashlib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from utils.db import get_db_connection
from utils.alertas import mostrar_alerta_exito, mostrar_alerta_error

# Configuración de correo (DEBES CONFIGURARLO)
EMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",  # Para Gmail
    "smtp_port": 587,
    "email_origen": "tu_correo@gmail.com",  # ¡CAMBIA ESTO!
    "email_password": "tu_contraseña_app",  # ¡CAMBIA ESTO! (usar contraseña de aplicación)
}

def generar_token():
    """Genera un token único para recuperación"""
    return secrets.token_urlsafe(32)

def enviar_correo(destinatario, asunto, cuerpo):
    """Envía un correo electrónico"""
    try:
        # Crear mensaje
        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG["email_origen"]
        msg['To'] = destinatario
        msg['Subject'] = asunto
        
        # Adjuntar cuerpo
        msg.attach(MIMEText(cuerpo, 'html'))
        
        # Conectar y enviar
        server = smtplib.SMTP(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"])
        server.starttls()
        server.login(EMAIL_CONFIG["email_origen"], EMAIL_CONFIG["email_password"])
        server.send_message(msg)
        server.quit()
        
        return True, "Correo enviado"
    except Exception as e:
        return False, str(e)

def enviar_correo_recuperacion(email_destino, token):
    """Envía correo de recuperación de contraseña"""
    enlace = f"http://localhost:8501/?token={token}"
    
    cuerpo = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .container {{ padding: 20px; background-color: #f4f4f4; }}
            .header {{ background-color: #2E86AB; color: white; padding: 10px; text-align: center; }}
            .content {{ padding: 20px; background-color: white; }}
            .boton {{
                background-color: #2E86AB;
                color: white;
                padding: 10px 20px;
                text-decoration: none;
                display: inline-block;
                margin: 20px 0;
            }}
            .footer {{ font-size: 12px; color: gray; text-align: center; margin-top: 20px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>🔐 Sistema de Gestión de Oficios</h2>
            </div>
            <div class="content">
                <h3>Recuperación de contraseña</h3>
                <p>Hemos recibido una solicitud para restablecer tu contraseña.</p>
                <p>Haz clic en el siguiente botón para crear una nueva contraseña:</p>
                <a href="{enlace}" class="boton">Restablecer contraseña</a>
                <p>Si no solicitaste este cambio, ignora este mensaje.</p>
                <p>Este enlace expirará en 1 hora.</p>
            </div>
            <div class="footer">
                <p>Sistema de Gestión de Oficios - Versión 2.0</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return enviar_correo(email_destino, "Recuperación de contraseña", cuerpo)

def enviar_correo_bienvenida(email_destino, nombre_usuario, password_temporal, nivel):
    """Envía correo de bienvenida con credenciales"""
    cuerpo = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; }}
            .container {{ padding: 20px; background-color: #f4f4f4; }}
            .header {{ background-color: #28a745; color: white; padding: 10px; text-align: center; }}
            .content {{ padding: 20px; background-color: white; }}
            .credenciales {{ background-color: #f8f9fa; padding: 15px; margin: 20px 0; border-left: 4px solid #28a745; }}
            .footer {{ font-size: 12px; color: gray; text-align: center; margin-top: 20px; }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h2>🎉 ¡Bienvenido al Sistema de Gestión de Oficios!</h2>
            </div>
            <div class="content">
                <h3>Hola {nombre_usuario},</h3>
                <p>Tu cuenta ha sido creada exitosamente en el sistema.</p>
                <div class="credenciales">
                    <h4>📋 Tus credenciales de acceso:</h4>
                    <p><strong>Usuario:</strong> {nombre_usuario}</p>
                    <p><strong>Contraseña temporal:</strong> {password_temporal}</p>
                    <p><strong>Nivel:</strong> {nivel}</p>
                </div>
                <p>⚠️ <strong>Importante:</strong> Te recomendamos cambiar tu contraseña al iniciar sesión por primera vez.</p>
                <p>🔗 Accede al sistema: <strong>http://localhost:8501</strong></p>
            </div>
            <div class="footer">
                <p>Sistema de Gestión de Oficios - Versión 2.0</p>
                <p>Este es un correo automático, por favor no responder.</p>
            </div>
        </div>
    </body>
    </html>
    """
    
    return enviar_correo(email_destino, "Bienvenido al Sistema de Gestión de Oficios", cuerpo)

def solicitar_recuperacion(email):
    """Solicita recuperación de contraseña para un email"""
    conn = get_db_connection()
    if conn is None:
        return False, "Error de conexión"
    
    cursor = conn.cursor(dictionary=True)
    
    # Buscar usuario por email
    cursor.execute("SELECT id_usuario, nombre_usuario FROM usuarios WHERE email = %s", (email,))
    user = cursor.fetchone()
    
    if not user:
        cursor.close()
        conn.close()
        return False, "No existe una cuenta con ese correo electrónico"
    
    # Generar token
    token = generar_token()
    expiracion = datetime.now() + timedelta(hours=1)
    
    # Guardar token
    cursor.execute(
        "UPDATE usuarios SET reset_token = %s, reset_token_expira = %s WHERE id_usuario = %s",
        (token, expiracion, user['id_usuario'])
    )
    conn.commit()
    
    # Enviar correo
    exito, mensaje = enviar_correo_recuperacion(email, token)
    
    cursor.close()
    conn.close()
    
    if exito:
        return True, "Se ha enviado un correo con instrucciones para recuperar tu contraseña"
    else:
        return False, f"Error al enviar correo: {mensaje}"

def verificar_token(token):
    """Verifica si un token es válido"""
    conn = get_db_connection()
    if conn is None:
        return None
    
    cursor = conn.cursor(dictionary=True)
    cursor.execute(
        "SELECT id_usuario, nombre_usuario FROM usuarios WHERE reset_token = %s AND reset_token_expira > %s",
        (token, datetime.now())
    )
    user = cursor.fetchone()
    cursor.close()
    conn.close()
    
    return user

def restablecer_contrasena(token, nueva_contrasena):
    """Restablece la contraseña usando un token"""
    conn = get_db_connection()
    if conn is None:
        return False, "Error de conexión"
    
    cursor = conn.cursor()
    
    # Verificar token
    cursor.execute(
        "SELECT id_usuario FROM usuarios WHERE reset_token = %s AND reset_token_expira > %s",
        (token, datetime.now())
    )
    user = cursor.fetchone()
    
    if not user:
        cursor.close()
        conn.close()
        return False, "Token inválido o expirado"
    
    # Actualizar contraseña
    from utils.helpers import hash_password
    nuevo_hash = hash_password(nueva_contrasena)
    cursor.execute(
        "UPDATE usuarios SET contrasena = %s, reset_token = NULL, reset_token_expira = NULL WHERE id_usuario = %s",
        (nuevo_hash, user[0])
    )
    conn.commit()
    
    cursor.close()
    conn.close()
    return True, "Contraseña actualizada correctamente" 