import streamlit as st
import time

def mostrar_alerta_exito(mensaje, duracion=3):
    """Muestra una alerta de éxito con temporizador"""
    alerta = st.success(mensaje)
    time.sleep(duracion)
    alerta.empty()

def mostrar_alerta_error(mensaje, duracion=3):
    """Muestra una alerta de error"""
    alerta = st.error(mensaje)
    time.sleep(duracion)
    alerta.empty()

def mostrar_alerta_advertencia(mensaje, duracion=3):
    """Muestra una alerta de advertencia"""
    alerta = st.warning(mensaje)
    time.sleep(duracion)
    alerta.empty()

def mostrar_alerta_info(mensaje, duracion=3):
    """Muestra una alerta informativa"""
    alerta = st.info(mensaje)
    time.sleep(duracion)
    alerta.empty()

def confirmar_accion(pregunta):
    """
    Muestra un diálogo de confirmación usando checkboxes.
    Esta función NO usa st.button() y es segura para usar dentro de formularios.
    Retorna True si se confirma, False si se cancela.
    """
    col1, col2 = st.columns(2)
    with col1:
        confirmar = st.checkbox("✅ Confirmar acción", key="confirmar_check")
    with col2:
        cancelar = st.checkbox("❌ Cancelar", key="cancelar_check")
    
    if confirmar:
        return True
    if cancelar:
        return False
    return None

def mostrar_modal_confirmacion(pregunta):
    """
    Muestra un modal de confirmación.
    Esta versión es segura para usar dentro de formularios.
    """
    st.warning(pregunta)
    col1, col2 = st.columns(2)
    with col1:
        if st.button("✅ Confirmar", key="confirmar_btn_modal", use_container_width=True):
            return True
    with col2:
        if st.button("❌ Cancelar", key="cancelar_btn_modal", use_container_width=True):
            return False
    return None