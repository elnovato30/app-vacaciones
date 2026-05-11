import streamlit as st
import pandas as pd
from datetime import date, timedelta
import os

ARCHIVO = "solicitudes_vacaciones.csv"
MAX_PERSONAS_POR_DIA = 2

USUARIOS = {
    "operador1": {"clave": "1234", "rol": "trabajador", "nombre": "Juan Pérez"},
    "operador2": {"clave": "1234", "rol": "trabajador", "nombre": "Carlos Rojas"},
    "operador3": {"clave": "1234", "rol": "trabajador", "nombre": "Pedro Soto"},
    "jefe": {"clave": "admin", "rol": "jefatura", "nombre": "Jefatura"},
    "rrhh": {"clave": "rrhh", "rol": "rrhh", "nombre": "RRHH"}
}


def cargar_datos():
    if os.path.exists(ARCHIVO):
        return pd.read_csv(ARCHIVO)

    return pd.DataFrame(columns=[
        "usuario", "nombre", "fecha_inicio", "fecha_fin",
        "dias", "comentario", "estado"
    ])


def guardar_datos(df):
    df.to_csv(ARCHIVO, index=False)


def calcular_dias(inicio, fin):
    return (fin - inicio).days + 1


def generar_fechas(inicio, fin):
    fechas = []
    dia = inicio
    while dia <= fin:
        fechas.append(dia)
        dia += timedelta(days=1)
    return fechas


def calendario_aprobados(df):
    registros = []

    for _, fila in df.iterrows():
        if fila["estado"] == "Aprobado":
            inicio = pd.to_datetime(fila["fecha_inicio"]).date()
            fin = pd.to_datetime(fila["fecha_fin"]).date()

            for dia in generar_fechas(inicio, fin):
                registros.append({
                    "Fecha": dia,
                    "Trabajador": fila["nombre"],
                    "Estado": fila["estado"]
                })

    return pd.DataFrame(registros)


def verificar_tope(df, inicio, fin):
    calendario = calendario_aprobados(df)
    fechas_solicitadas = generar_fechas(inicio, fin)

    problemas = []

    for dia in fechas_solicitadas:
        if not calendario.empty:
            cantidad = len(calendario[calendario["Fecha"] == dia])

            if cantidad >= MAX_PERSONAS_POR_DIA:
                problemas.append(dia)

    return problemas


def color_estado(estado):
    if estado == "Aprobado":
        return "🟢 Aprobado"
    elif estado == "Pendiente":
        return "🟡 Pendiente"
    elif estado == "Rechazado":
        return "🔴 Rechazado"
    return estado


st.set_page_config(
    page_title="Sistema de Vacaciones",
    page_icon="📅",
    layout="wide"
)

st.markdown("""
<style>
.main {
    background-color: #f4f6f8;
}
.card {
    padding: 20px;
    border-radius: 15px;
    background-color: white;
    box-shadow: 0px 2px 10px rgba(0,0,0,0.08);
    margin-bottom: 15px;
}
.titulo {
    font-size: 30px;
    font-weight: bold;
    color: #1f2937;
}
.subtitulo {
    font-size: 18px;
    color: #4b5563;
}
</style>
""", unsafe_allow_html=True)

st.markdown("<div class='titulo'>📅 Sistema de Solicitud de Vacaciones</div>", unsafe_allow_html=True)
st.markdown("<div class='subtitulo'>Control de vacaciones, aprobación de jefatura y calendario operacional</div>", unsafe_allow_html=True)

if "usuario" not in st.session_state:
    st.session_state.usuario = None


if st.session_state.usuario is None:
    st.subheader("Inicio de sesión")

    usuario = st.text_input("Usuario")
    clave = st.text_input("Contraseña", type="password")

    if st.button("Ingresar"):
        if usuario in USUARIOS and clave == USUARIOS[usuario]["clave"]:
            st.session_state.usuario = usuario
            st.rerun()
        else:
            st.error("Usuario o contraseña incorrectos")

    st.info("Usuarios de prueba: operador1 / 1234 | jefe / admin | rrhh / rrhh")


else:
    usuario_actual = st.session_state.usuario
    datos_usuario = USUARIOS[usuario_actual]
    nombre = datos_usuario["nombre"]
    rol = datos_usuario["rol"]

    st.sidebar.success(f"Usuario: {nombre}")
    st.sidebar.write(f"Rol: {rol}")

    if st.sidebar.button("Cerrar sesión"):
        st.session_state.usuario = None
        st.rerun()

    datos = cargar_datos()

    total_solicitudes = len(datos)
    pendientes = len(datos[datos["estado"] == "Pendiente"])
    aprobadas = len(datos[datos["estado"] == "Aprobado"])
    rechazadas = len(datos[datos["estado"] == "Rechazado"])

    col1, col2, col3, col4 = st.columns(4)

    col1.metric("Solicitudes", total_solicitudes)
    col2.metric("Pendientes", pendientes)
    col3.metric("Aprobadas", aprobadas)
    col4.metric("Rechazadas", rechazadas)

    st.divider()

    if rol == "trabajador":
        st.header("📝 Solicitar vacaciones")

        fecha_inicio = st.date_input("Fecha de inicio", min_value=date.today())
        fecha_fin = st.date_input("Fecha de término", min_value=fecha_inicio)
        comentario = st.text_area("Comentario")

        dias = calcular_dias(fecha_inicio, fecha_fin)
        st.info(f"Días solicitados: {dias}")

        problemas = verificar_tope(datos, fecha_inicio, fecha_fin)

        if problemas:
            st.warning("Hay fechas con dotación al límite:")
            for p in problemas:
                st.write(f"⚠️ {p}")

        if st.button("Enviar solicitud"):
            nueva = {
                "usuario": usuario_actual,
                "nombre": nombre,
                "fecha_inicio": fecha_inicio,
                "fecha_fin": fecha_fin,
                "dias": dias,
                "comentario": comentario,
                "estado": "Pendiente"
            }

            datos = pd.concat([datos, pd.DataFrame([nueva])], ignore_index=True)
            guardar_datos(datos)

            st.success("Solicitud enviada correctamente a jefatura")
            st.rerun()

        st.header("📌 Mis solicitudes")

        mis_solicitudes = datos[datos["usuario"] == usuario_actual].copy()

        if mis_solicitudes.empty:
            st.write("No tienes solicitudes registradas.")
        else:
            mis_solicitudes["estado_visual"] = mis_solicitudes["estado"].apply(color_estado)
            st.dataframe(mis_solicitudes, use_container_width=True)

    if rol in ["jefatura", "rrhh"]:
        st.header("✅ Solicitudes pendientes de aprobación")

        solicitudes_pendientes = datos[datos["estado"] == "Pendiente"]

        if solicitudes_pendientes.empty:
            st.write("No hay solicitudes pendientes.")
        else:
            for indice, fila in solicitudes_pendientes.iterrows():
                with st.container():
                    st.markdown("<div class='card'>", unsafe_allow_html=True)

                    st.subheader(f"Solicitud de {fila['nombre']}")
                    st.write(f"📅 Desde: {fila['fecha_inicio']}")
                    st.write(f"📅 Hasta: {fila['fecha_fin']}")
                    st.write(f"🧮 Días: {fila['dias']}")
                    st.write(f"💬 Comentario: {fila['comentario']}")

                    inicio = pd.to_datetime(fila["fecha_inicio"]).date()
                    fin = pd.to_datetime(fila["fecha_fin"]).date()
                    problemas = verificar_tope(datos, inicio, fin)

                    if problemas:
                        st.warning("Atención: estas fechas ya tienen dotación al límite.")
                        for p in problemas:
                            st.write(f"⚠️ {p}")

                    col_aprobar, col_rechazar = st.columns(2)

                    with col_aprobar:
                        if st.button("Aprobar", key=f"aprobar_{indice}"):
                            datos.loc[indice, "estado"] = "Aprobado"
                            guardar_datos(datos)
                            st.success("Solicitud aprobada")
                            st.rerun()

                    with col_rechazar:
                        if st.button("Rechazar", key=f"rechazar_{indice}"):
                            datos.loc[indice, "estado"] = "Rechazado"
                            guardar_datos(datos)
                            st.error("Solicitud rechazada")
                            st.rerun()

                    st.markdown("</div>", unsafe_allow_html=True)

        st.header("📋 Todas las solicitudes")

        if datos.empty:
            st.write("No existen solicitudes registradas.")
        else:
            datos_mostrar = datos.copy()
            datos_mostrar["estado_visual"] = datos_mostrar["estado"].apply(color_estado)
            st.dataframe(datos_mostrar, use_container_width=True)

        st.header("📅 Calendario de vacaciones aprobadas")

        calendario = calendario_aprobados(datos)

        if calendario.empty:
            st.write("No hay vacaciones aprobadas.")
        else:
            st.dataframe(calendario, use_container_width=True)

            resumen = calendario.groupby("Fecha")["Trabajador"].apply(
                lambda x: ", ".join(x)
            ).reset_index()

            resumen.columns = ["Fecha", "Trabajadores de vacaciones"]

            st.subheader("Resumen por fecha")
            st.dataframe(resumen, use_container_width=True)

            st.subheader("Dotación fuera por día")
            cantidad_por_dia = calendario.groupby("Fecha").size().reset_index(name="Cantidad")
            st.bar_chart(cantidad_por_dia.set_index("Fecha"))

        st.header("📤 Exportar información")

        if not datos.empty:
            csv = datos.to_csv(index=False).encode("utf-8")

            st.download_button(
                label="Descargar solicitudes en CSV",
                data=csv,
                file_name="solicitudes_vacaciones.csv",
                mime="text/csv"
            )

        st.header("⚙️ Configuración operacional")
        st.info(f"Tope actual permitido: máximo {MAX_PERSONAS_POR_DIA} personas de vacaciones por día.")
