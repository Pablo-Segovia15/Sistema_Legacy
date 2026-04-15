import streamlit as st
import pandas as pd
from modules.usuarios import (
    listar_usuarios, crear_usuario, eliminar_usuario, 
    cambiar_nivel_usuario, cambiar_contrasena, transferir_super_usuario,
    es_super_usuario, es_administrador, puede_crear_administradores,
    puede_eliminar_administradores, obtener_estadisticas_usuarios,
    obtener_nivel_por_nombre
)
from modules.auditoria import registrar_auditoria
from utils.alertas import mostrar_alerta_exito, mostrar_alerta_error, mostrar_alerta_info

def mostrar_gestion_usuarios():
    """Interfaz principal de gestión de usuarios"""
    st.title("👥 Gestión de Usuarios")
    st.markdown("---")
    
    usuario_actual = st.session_state.usuario
    
    # Obtener nivel del usuario actual con manejo de errores
    nivel_actual = obtener_nivel_por_nombre(usuario_actual)
    
    # Si no se pudo obtener el nivel, intentar obtener de session_state
    if nivel_actual is None:
        nivel_valor = st.session_state.get('nivel', 3)
        nivel_texto = st.session_state.get('nivel_texto', 'usuario_comun')
    else:
        nivel_valor = nivel_actual.get('nivel', 3)
        nivel_texto = nivel_actual.get('nivel_texto', 'usuario_comun')
        if nivel_texto is None:
            nivel_texto = {1: 'super_usuario', 2: 'administrador', 3: 'usuario_comun'}.get(nivel_valor, 'usuario_comun')
    
    # Mostrar estadísticas
    st.subheader("📊 Estadísticas de usuarios")
    df_stats = obtener_estadisticas_usuarios()
    if not df_stats.empty:
        col1, col2, col3 = st.columns(3)
        for idx, row in df_stats.iterrows():
            if row['nivel'] == 1:
                col1.metric("👑 Super Usuario", row['cantidad'])
            elif row['nivel'] == 2:
                col2.metric("🔧 Administradores", row['cantidad'])
            else:
                col3.metric("👤 Usuarios Comunes", row['cantidad'])
    
    st.markdown("---")
    
    # Mostrar información del usuario actual
    nivel_texto_upper = nivel_texto.upper() if nivel_texto else "USUARIO COMUN"
    st.info(f"👋 Tu nivel actual: **{nivel_texto_upper}** (Nivel {nivel_valor})")
    
    # Pestañas para las diferentes acciones
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📋 Lista de Usuarios", 
        "➕ Crear Usuario", 
        "🔑 Cambiar Contraseña",
        "⬆️ Cambiar Nivel",
        "👑 Transferir Super Usuario"
    ])
    
    # ==================== TAB 1: LISTA DE USUARIOS ====================
    with tab1:
        st.subheader("Usuarios del sistema")
        
        df_usuarios = listar_usuarios(usuario_actual)
        
        if df_usuarios.empty:
            st.info("No hay otros usuarios en el sistema")
        else:
            # Mostrar tabla
            df_display = df_usuarios[['id_usuario', 'nombre_usuario', 'nivel_texto', 'fecha_creacion']]
            df_display.columns = ['ID', 'Usuario', 'Nivel', 'Fecha Creación']
            st.dataframe(df_display, use_container_width=True)
            
            # Eliminar usuario (solo para administradores y super usuario)
            if nivel_valor <= 2:
                st.subheader("🗑️ Eliminar usuario")
                col1, col2 = st.columns([3, 1])
                with col1:
                    usuario_a_eliminar = st.selectbox(
                        "Seleccionar usuario a eliminar",
                        options=df_usuarios['nombre_usuario'].tolist(),
                        key="eliminar_select"
                    )
                with col2:
                    if st.button("Eliminar", type="primary", use_container_width=True):
                        # Confirmación fuera del form
                        st.warning(f"⚠️ ¿Estás seguro de que deseas eliminar al usuario '{usuario_a_eliminar}'?")
                        col_confirm, col_cancel = st.columns(2)
                        with col_confirm:
                            if st.button("✅ Sí, eliminar", key="confirm_eliminar"):
                                usuario_id_raw = df_usuarios[df_usuarios['nombre_usuario'] == usuario_a_eliminar]['id_usuario'].values[0]
                                usuario_id = int(usuario_id_raw)
                                exito, mensaje = eliminar_usuario(usuario_actual, usuario_id)
                                if exito:
                                    mostrar_alerta_exito(mensaje)
                                    st.rerun()
                                else:
                                    mostrar_alerta_error(mensaje)
                        with col_cancel:
                            if st.button("❌ No, cancelar", key="cancel_eliminar"):
                                mostrar_alerta_info("Eliminación cancelada")
    
    # ==================== TAB 2: CREAR USUARIO ====================
    with tab2:
        st.subheader("Crear nuevo usuario")
        
        # Determinar qué niveles puede crear
        niveles_permitidos = []
        if nivel_valor == 1:  # Super Usuario
            niveles_permitidos = [
                {"valor": 2, "texto": "Administrador"},
                {"valor": 3, "texto": "Usuario Común"}
            ]
        elif nivel_valor == 2:  # Administrador
            niveles_permitidos = [
                {"valor": 3, "texto": "Usuario Común"}
            ]
        else:
            st.error("No tienes permiso para crear usuarios")
        
        if niveles_permitidos:
            with st.form("form_crear_usuario"):
                nuevo_nombre = st.text_input("Nombre de usuario *")
                nuevo_email = st.text_input("Correo electrónico *")
                nueva_password = st.text_input("Contraseña *", type="password")
                nueva_password_confirm = st.text_input("Confirmar contraseña *", type="password")
                
                nivel_seleccionado = st.selectbox(
                    "Nivel",
                    options=[n["valor"] for n in niveles_permitidos],
                    format_func=lambda x: next(n["texto"] for n in niveles_permitidos if n["valor"] == x)
                )
                
                submitted = st.form_submit_button("Crear usuario", use_container_width=True)
                
                if submitted:
                    if not nuevo_nombre or not nueva_password or not nuevo_email:
                        mostrar_alerta_error("Completa todos los campos")
                    elif nueva_password != nueva_password_confirm:
                        mostrar_alerta_error("Las contraseñas no coinciden")
                    elif len(nueva_password) < 4:
                        mostrar_alerta_error("La contraseña debe tener al menos 4 caracteres")
                    elif "@" not in nuevo_email or "." not in nuevo_email:
                        mostrar_alerta_error("Ingresa un correo electrónico válido")
                    else:
                        exito, mensaje = crear_usuario(
                            usuario_actual, 
                            nuevo_nombre, 
                            nueva_password, 
                            nivel_seleccionado,
                            nuevo_email
                        )
                        if exito:
                            mostrar_alerta_exito(mensaje)
                            st.rerun()
                        else:
                            mostrar_alerta_error(mensaje)
    
    # ==================== TAB 3: CAMBIAR CONTRASEÑA ====================
    with tab3:
        st.subheader("Cambiar contraseña de un usuario")
        
        df_usuarios = listar_usuarios(usuario_actual)
        
        if df_usuarios.empty:
            st.info("No hay otros usuarios disponibles")
        else:
            with st.form("form_cambiar_contrasena"):
                usuario_seleccionado = st.selectbox(
                    "Seleccionar usuario",
                    options=df_usuarios['nombre_usuario'].tolist(),
                    key="pass_select"
                )
                nueva_password = st.text_input("Nueva contraseña", type="password")
                nueva_password_confirm = st.text_input("Confirmar nueva contraseña", type="password")
                
                submitted = st.form_submit_button("Cambiar contraseña", use_container_width=True)
                
                if submitted:
                    if not nueva_password:
                        mostrar_alerta_error("Ingresa una nueva contraseña")
                    elif nueva_password != nueva_password_confirm:
                        mostrar_alerta_error("Las contraseñas no coinciden")
                    else:
                        usuario_id_raw = df_usuarios[df_usuarios['nombre_usuario'] == usuario_seleccionado]['id_usuario'].values[0]
                        usuario_id = int(usuario_id_raw)
                        exito, mensaje = cambiar_contrasena(usuario_actual, usuario_id, nueva_password)
                        if exito:
                            mostrar_alerta_exito(mensaje)
                        else:
                            mostrar_alerta_error(mensaje)
    
    # ==================== TAB 4: CAMBIAR NIVEL ====================
    with tab4:
        if nivel_valor <= 2:
            st.subheader("Cambiar nivel de un usuario")
            
            df_usuarios = listar_usuarios(usuario_actual)
            
            if df_usuarios.empty:
                st.info("No hay otros usuarios disponibles")
            else:
                with st.form("form_cambiar_nivel"):
                    usuario_seleccionado = st.selectbox(
                        "Seleccionar usuario",
                        options=df_usuarios['nombre_usuario'].tolist(),
                        key="nivel_select"
                    )
                    
                    # Opciones de nivel según permisos
                    if nivel_valor == 1:  # Super Usuario
                        opciones_nivel = [
                            {"valor": 2, "texto": "Administrador"},
                            {"valor": 3, "texto": "Usuario Común"}
                        ]
                    else:  # Administrador
                        opciones_nivel = [
                            {"valor": 3, "texto": "Usuario Común"}
                        ]
                    
                    nuevo_nivel = st.selectbox(
                        "Nuevo nivel",
                        options=[n["valor"] for n in opciones_nivel],
                        format_func=lambda x: next(n["texto"] for n in opciones_nivel if n["valor"] == x)
                    )
                    
                    submitted = st.form_submit_button("Cambiar nivel", use_container_width=True)
                    
                    if submitted:
                        usuario_id_raw = df_usuarios[df_usuarios['nombre_usuario'] == usuario_seleccionado]['id_usuario'].values[0]
                        usuario_id = int(usuario_id_raw)
                        exito, mensaje = cambiar_nivel_usuario(usuario_actual, usuario_id, nuevo_nivel)
                        if exito:
                            mostrar_alerta_exito(mensaje)
                            st.rerun()
                        else:
                            mostrar_alerta_error(mensaje)
        else:
            st.info("Solo administradores y super usuario pueden cambiar niveles")
    
    # ==================== TAB 5: TRANSFERIR SUPER USUARIO ====================
    with tab5:
        if nivel_valor == 1:
            st.subheader("👑 Transferir puesto de Super Usuario")
            st.warning("⚠️ Al transferir tu puesto, te convertirás en Administrador. Solo puede haber un Super Usuario.")
            
            df_usuarios = listar_usuarios(usuario_actual)
            usuarios_disponibles = df_usuarios[df_usuarios['nivel'] > 1]['nombre_usuario'].tolist() if not df_usuarios.empty else []
            
            if usuarios_disponibles:
                with st.form("form_transferir_super"):
                    nuevo_super = st.selectbox(
                        "Seleccionar nuevo Super Usuario",
                        options=usuarios_disponibles
                    )
                    
                    st.markdown("**Confirmación requerida:**")
                    confirmar = st.checkbox("Entiendo que después de esta acción ya no seré Super Usuario")
                    
                    submitted = st.form_submit_button("Transferir Super Usuario", type="primary", use_container_width=True)
                    
                    if submitted:
                        if not confirmar:
                            mostrar_alerta_error("Debes confirmar la transferencia")
                        else:
                            usuario_id_raw = df_usuarios[df_usuarios['nombre_usuario'] == nuevo_super]['id_usuario'].values[0]
                            usuario_id = int(usuario_id_raw)
                            exito, mensaje = transferir_super_usuario(usuario_actual, usuario_id)
                            if exito:
                                mostrar_alerta_exito(mensaje)
                                st.info("🔐 Por favor, cierra sesión y vuelve a iniciar con tu nuevo rol")
                                if st.button("Cerrar sesión ahora", key="cerrar_sesion_super"):
                                    st.session_state.logged_in = False
                                    st.session_state.usuario = None
                                    st.session_state.nivel = None
                                    st.rerun()
                            else:
                                mostrar_alerta_error(mensaje)
            else:
                st.info("No hay usuarios disponibles para transferir el puesto")
        else:
            st.info("👑 Solo el Super Usuario puede transferir su puesto")