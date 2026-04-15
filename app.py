import streamlit as st
from modules.auth import verificar_login, registrar_auditoria, verificar_permiso
from modules.oficios import crear_oficio, buscar_oficios, editar_oficio, cancelar_oficio, cargar_funcionarios
from modules.busqueda import busqueda_avanzada
from modules.reportes import menu_reportes
from modules.dashboard import mostrar_dashboard
from modules.auditoria import mostrar_bitacora
from modules.gestion_usuarios import mostrar_gestion_usuarios
from modules.usuarios import es_super_usuario, es_administrador
from utils.alertas import mostrar_alerta_exito, mostrar_alerta_error, mostrar_alerta_info, mostrar_modal_confirmacion

# Configuración de la página
st.set_page_config(
    page_title="Sistema de Gestión de Oficios",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Inicializar estado de sesión
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'usuario' not in st.session_state:
    st.session_state.usuario = None
if 'nivel' not in st.session_state:
    st.session_state.nivel = None
if 'nivel_texto' not in st.session_state:
    st.session_state.nivel_texto = None
if 'show_recuperacion' not in st.session_state:
    st.session_state.show_recuperacion = False

# ==================== LOGIN ====================
if not st.session_state.logged_in:
    st.title("🔐 Sistema de Gestión de Oficios")
    
    tab1, tab2 = st.tabs(["Iniciar Sesión", "Recuperar Contraseña"])
    
    with tab1:
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.image("https://cdn-icons-png.flaticon.com/512/295/295128.png", width=100)
            usuario = st.text_input("Usuario")
            password = st.text_input("Contraseña", type="password")
            
            if st.button("Iniciar Sesión", use_container_width=True):
                user, error = verificar_login(usuario, password)
                if user:
                    st.session_state.logged_in = True
                    st.session_state.usuario = user['nombre_usuario']
                    st.session_state.nivel = user['nivel']
                    st.session_state.nivel_texto = user['nivel_texto']
                    registrar_auditoria(usuario, "LOGIN", "usuarios", user['id_usuario'])
                    mostrar_alerta_exito(f"¡Bienvenido {usuario}!")
                    st.rerun()
                else:
                    mostrar_alerta_error(error)
    
    with tab2:
        st.subheader("🔐 Recuperar contraseña")
        email_rec = st.text_input("Ingresa tu correo electrónico")
        
        col1, col2 = st.columns(2)
        with col1:
            if st.button("Enviar link de recuperación", use_container_width=True):
                from modules.recuperacion import solicitar_recuperacion
                exito, mensaje = solicitar_recuperacion(email_rec)
                if exito:
                    mostrar_alerta_exito(mensaje)
                else:
                    mostrar_alerta_error(mensaje)
        with col2:
            if st.button("Cancelar", use_container_width=True):
                st.session_state.show_recuperacion = False
                st.rerun()
    
    st.stop()

# ==================== BARRA LATERAL ====================
st.sidebar.title(f"📋 Bienvenido, {st.session_state.usuario}")

# Mostrar nivel con emoji (usando st.session_state.nivel directamente)
nivel_emoji = {1: "👑", 2: "🔧", 3: "👤"}
nivel_actual = st.session_state.nivel if st.session_state.nivel else 3
nivel_texto = st.session_state.nivel_texto if st.session_state.nivel_texto else "usuario_comun"
st.sidebar.markdown(f"**{nivel_emoji.get(nivel_actual, '👤')} Nivel:** {nivel_texto.upper()}")

# Menú según nivel
if nivel_actual == 1:  # Super Usuario
    menu_options = [
        "🏠 Dashboard",
        "📝 Nuevo Oficio",
        "🔍 Búsqueda Avanzada",
        "✏️ Editar Oficio",
        "❌ Cancelar Oficio",
        "📊 Reportes",
        "📋 Auditoría",
        "👥 Gestión de Usuarios"
    ]
elif nivel_actual == 2:  # Administrador
    menu_options = [
        "🏠 Dashboard",
        "📝 Nuevo Oficio",
        "🔍 Búsqueda Avanzada",
        "✏️ Editar Oficio",
        "❌ Cancelar Oficio",
        "📊 Reportes",
        "📋 Auditoría",
        "👥 Gestión de Usuarios"
    ]
else:  # Usuario Común (nivel 3)
    menu_options = [
        "🏠 Dashboard",
        "📝 Nuevo Oficio",
        "🔍 Búsqueda Avanzada",
        "✏️ Editar Oficio",
        "❌ Cancelar Oficio",
        "📊 Reportes"
    ]

menu = st.sidebar.selectbox("Módulos", menu_options)

if st.sidebar.button("🚪 Cerrar Sesión"):
    registrar_auditoria(st.session_state.usuario, "LOGOUT", "sesion")
    st.session_state.logged_in = False
    st.session_state.usuario = None
    st.session_state.nivel = None
    st.session_state.nivel_texto = None
    mostrar_alerta_info("Sesión cerrada correctamente")
    st.rerun()

# ==================== RUTAS DE MÓDULOS ====================
if menu == "🏠 Dashboard":
    mostrar_dashboard()

elif menu == "📝 Nuevo Oficio":
    # Todos los usuarios pueden crear oficios (nivel 1, 2 y 3)
    if nivel_actual <= 3:
        st.title("📝 Registrar nuevo oficio")
        
        with st.form("form_nuevo_oficio"):
            col1, col2 = st.columns(2)
            with col1:
                numero_oficio = st.text_input("Número de oficio *")
                fecha_emision = st.date_input("Fecha de emisión *")
            with col2:
                dependencia_origen = st.text_input("Dependencia de origen *")
                funcionarios_df = cargar_funcionarios()
                if not funcionarios_df.empty:
                    funcionario_opciones = dict(zip(funcionarios_df['id_funcionario'], funcionarios_df['nombre_completo']))
                    funcionario_id = st.selectbox("Funcionario responsable *", options=list(funcionario_opciones.keys()), format_func=lambda x: funcionario_opciones[x])
                else:
                    funcionario_id = None
            
            asunto = st.text_area("Asunto del oficio *", height=100)
            
            submitted = st.form_submit_button("Guardar oficio", use_container_width=True)
            
            if submitted:
                if all([numero_oficio, asunto, dependencia_origen, funcionario_id]):
                    exito, mensaje = crear_oficio(numero_oficio, fecha_emision, asunto, dependencia_origen, funcionario_id)
                    if exito:
                        mostrar_alerta_exito(mensaje)
                        registrar_auditoria(st.session_state.usuario, "CREAR", "oficios", None, None, mensaje)
                        st.balloons()
                        st.rerun()
                    else:
                        mostrar_alerta_error(mensaje)
                else:
                    mostrar_alerta_error("Completa todos los campos obligatorios")
    else:
        mostrar_alerta_error("No tienes permiso para crear oficios")

elif menu == "🔍 Búsqueda Avanzada":
    busqueda_avanzada()

elif menu == "✏️ Editar Oficio":
    if nivel_actual <= 3:
        st.title("✏️ Editar oficio existente")
        
        numero_buscar = st.text_input("Número de oficio a editar")
        if numero_buscar:
            df = buscar_oficios(filtro_numero=numero_buscar)
            if not df.empty:
                oficio = df.iloc[0]
                oficio_id = int(oficio['id_oficio'])
                
                st.subheader(f"Editando: {oficio['numero_oficio']}")
                
                with st.form("form_editar"):
                    # ⚠️ ADVERTENCIA DENTRO DEL FORMULARIO
                    st.warning("⚠️ Revisa los cambios antes de guardar. Esta acción quedará registrada en la bitácora.")
                    
                    nuevo_numero = st.text_input("Número de oficio", value=oficio['numero_oficio'])
                    nuevo_asunto = st.text_area("Asunto", value=oficio['asunto'] if oficio['asunto'] else "")
                    nueva_dependencia = st.text_input("Dependencia de origen", value=oficio['dependencia_origen'] if oficio['dependencia_origen'] else "")
                    
                    funcionarios_df = cargar_funcionarios()
                    if not funcionarios_df.empty:
                        funcionario_opciones = dict(zip(funcionarios_df['id_funcionario'], funcionarios_df['nombre_completo']))
                        funcionario_id = st.selectbox("Funcionario responsable", options=list(funcionario_opciones.keys()), format_func=lambda x: funcionario_opciones[x])
                    else:
                        funcionario_id = 1
                    
                    submitted = st.form_submit_button("💾 Guardar cambios", use_container_width=True)
                    
                    if submitted:
                        exito, mensaje = editar_oficio(oficio_id, nuevo_numero, nuevo_asunto, nueva_dependencia, funcionario_id)
                        if exito:
                            mostrar_alerta_exito(mensaje)
                            registrar_auditoria(st.session_state.usuario, "EDITAR", "oficios", oficio_id, 
                                               f"Antes: {oficio['numero_oficio']}", f"Después: {nuevo_numero}")
                            st.rerun()
                        else:
                            mostrar_alerta_error(mensaje)
            else:
                mostrar_alerta_error("No se encontró el oficio")
    else:
        mostrar_alerta_error("No tienes permiso para editar oficios")
        
        
elif menu == "❌ Cancelar Oficio":
    if nivel_actual <= 3:
        st.title("❌ Cancelar oficio")
        
        numero_cancelar = st.text_input("Número de oficio a cancelar")
        if numero_cancelar:
            df = buscar_oficios(filtro_numero=numero_cancelar)
            if not df.empty:
                oficio = df.iloc[0]
                oficio_id = int(oficio['id_oficio'])
                
                if oficio['estado'] == 'C':
                    mostrar_alerta_advertencia("Este oficio ya está cancelado")
                else:
                    st.info(f"**Oficio a cancelar:** {oficio['numero_oficio']} - {oficio['asunto']}")
                    
                    with st.form("form_cancelar"):
                        # ⚠️ ADVERTENCIA DENTRO DEL FORMULARIO
                        st.warning("⚠️ Esta acción no se puede deshacer. El oficio quedará marcado como cancelado.")
                        
                        razon = st.text_area("Razón de cancelación *", height=100)
                        submitted = st.form_submit_button("❌ Confirmar cancelación", type="primary", use_container_width=True)
                        
                        if submitted:
                            if razon:
                                exito, mensaje = cancelar_oficio(oficio_id, razon, st.session_state.usuario)
                                if exito:
                                    mostrar_alerta_exito(mensaje)
                                    registrar_auditoria(st.session_state.usuario, "CANCELAR", "oficios", oficio_id, None, razon)
                                    st.rerun()
                                else:
                                    mostrar_alerta_error(mensaje)
                            else:
                                mostrar_alerta_error("Debes ingresar una razón")
            else:
                mostrar_alerta_error("No se encontró el oficio")
    else:
        mostrar_alerta_error("No tienes permiso para cancelar oficios")

elif menu == "📊 Reportes":
    menu_reportes()

elif menu == "📋 Auditoría":
    if nivel_actual <= 2:  # Super Usuario y Administrador
        mostrar_bitacora()
    else:
        mostrar_alerta_error("No tienes permiso para ver la auditoría")

elif menu == "👥 Gestión de Usuarios":
    if nivel_actual <= 2:  # Super Usuario y Administrador
        mostrar_gestion_usuarios()
    else:
        mostrar_alerta_error("No tienes permiso para gestionar usuarios")