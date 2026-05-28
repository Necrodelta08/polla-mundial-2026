import streamlit as st
import pandas as pd
import gspread
from google.oauth2.service_account import Credentials

# --- 1. CONEXIÓN A GOOGLE SHEETS ---
# Configura los permisos
scopes = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]
# Intenta leer las credenciales secretas de la nube. Si no está en la nube, usa tu archivo local.
try:
    creds = Credentials.from_service_account_info(st.secrets["gcp_service_account"], scopes=scopes)
except Exception:
    creds = Credentials.from_service_account_file("credenciales.json", scopes=scopes)
cliente = gspread.authorize(creds)

# Conecta con tu archivo exacto en Google Drive
# OJO: Debe llamarse exactamente así en tu Drive
hoja = cliente.open("Base_Polla_2026").sheet1

def cargar_datos():
    """Descarga todos los datos de tu Google Sheet al instante."""
    registros = hoja.get_all_records()
    if not registros:
        # Si está vacío, crea las columnas base para que no dé error
        return pd.DataFrame(columns=["Grupo_Polla", "Jugador", "Tipo", "Aporte", "1er Puesto", "2do Puesto", "3er Puesto"])
    return pd.DataFrame(registros)

def guardar_nuevo_registro(registro):
    """Sube la nueva fila directamente a tu nube en Drive."""
    # Convertimos los valores a una lista en el orden exacto de las columnas
    fila = [
        registro["Grupo_Polla"], 
        registro["Jugador"], 
        registro["Tipo"], 
        registro["Aporte"], 
        registro["1er Puesto"], 
        registro["2do Puesto"], 
        registro["3er Puesto"]
    ]
    hoja.append_row(fila)


# --- 2. BASE DE DATOS MUNDIAL ---
equipos_mundial_2026 = {
    "México": "A", "Sudáfrica": "A", "Corea del Sur": "A", "República Checa": "A",
    "Canadá": "B", "Bosnia y Herzegovina": "B", "Qatar": "B", "Suiza": "B",
    "Brasil": "C", "Marruecos": "C", "Haití": "C", "Escocia": "C",
    "Estados Unidos": "D", "Paraguay": "D", "Australia": "D", "Turquía": "D",
    "Alemania": "E", "Curazao": "E", "Costa de Marfil": "E", "Ecuador": "E",
    "Países Bajos": "F", "Japón": "F", "Suecia": "F", "Túnez": "F",
    "Bélgica": "G", "Egipto": "G", "Irán": "G", "Nueva Zelanda": "G",
    "España": "H", "Cabo Verde": "H", "Arabia Saudita": "H", "Uruguay": "H",
    "Francia": "I", "Senegal": "I", "Irak": "I", "Noruega": "I",
    "Argentina": "J", "Argelia": "J", "Austria": "J", "Jordania": "J",
    "Portugal": "K", "RD Congo": "K", "Uzbekistán": "K", "Colombia": "K",
    "Inglaterra": "L", "Croacia": "L", "Ghana": "L", "Panamá": "L"
}

grupos_opuestos = ["A", "B", "D", "E", "G", "H", "J"] 
grupos_mismo_lado = ["C", "F", "I", "K", "L"]

def obtener_subcampeones_validos(campeon):
    if campeon == "---": return []
    grupo_c = equipos_mundial_2026[campeon]
    opciones = []
    for eq in sorted(equipos_mundial_2026.keys()):
        if eq == campeon: continue
        if equipos_mundial_2026[eq] == grupo_c and grupo_c in grupos_mismo_lado: continue
        opciones.append(eq)
    return opciones

def obtener_terceros_validos(campeon, subcampeon):
    if campeon == "---" or subcampeon == "---": return []
    grupo_c = equipos_mundial_2026[campeon]
    grupo_s = equipos_mundial_2026[subcampeon]
    opciones = []
    for eq in sorted(equipos_mundial_2026.keys()):
        if eq in (campeon, subcampeon): continue
        grupo_t = equipos_mundial_2026[eq]
        if grupo_c == grupo_s == grupo_t: continue
        if grupo_t in grupos_mismo_lado and (grupo_t == grupo_c or grupo_t == grupo_s): continue
        opciones.append(eq)
    return opciones


# --- 3. INTERFAZ GRÁFICA ---
st.set_page_config(page_title="Polla en la Nube 2026", page_icon="🏆", layout="wide")

# Cargamos datos directos del Drive
df_total = cargar_datos()

# PANEL LATERAL: Gestión y Costos
st.sidebar.header("📁 Gestión de Grupos")
nombre_grupo = st.sidebar.text_input("Nombre de la Polla/Grupo:", value="Trabajo").strip().upper()

# Filtramos la tabla de Drive según el grupo
df_grupo_actual = df_total[df_total["Grupo_Polla"] == nombre_grupo] if not df_total.empty else pd.DataFrame()

st.sidebar.divider()
st.sidebar.header("⚙️ Costos de Inscripción")
st.sidebar.markdown("Define las reglas monetarias de este grupo:")
costo_normal = st.sidebar.number_input("Entrada Normal ($):", min_value=0.0, value=5.0, step=1.0)
# ¡NUEVO!: Costo de reingreso penalizado
costo_reingreso = st.sidebar.number_input("Costo de Reingreso ($):", min_value=0.0, value=10.0, step=1.0)
premio_base = st.sidebar.number_input("Premio Base Añadido ($):", min_value=0.0, value=0.0, step=5.0)

# ¡NUEVA LÓGICA DE POZO!: Sumamos la columna de aportes, no multiplicamos
if not df_grupo_actual.empty and "Aporte" in df_grupo_actual.columns:
    # Nos aseguramos de sumar los valores como números
    total_aportes = pd.to_numeric(df_grupo_actual["Aporte"]).sum()
else:
    total_aportes = 0

pozo_total = premio_base + total_aportes

st.sidebar.divider()
st.sidebar.metric(label=f"💰 POZO ACUMULADO", value=f"${pozo_total:,.2f}")
st.sidebar.caption(f"Registros en {nombre_grupo}: {len(df_grupo_actual)}")


# PANTALLA PRINCIPAL
st.title(f"🏆 Polla Mundialista: Grupo {nombre_grupo}")

col1, col2 = st.columns([1, 1.5])

with col1:
    st.markdown("### 📝 Ingresa tu Predicción")
    nombre = st.text_input("Ingresa el Nombre del Jugador:")
    
    # --- SISTEMA DE REINGRESOS ---
    st.markdown("#### 💳 Tipo de Participación")
    tipo_participacion = st.radio(
        "¿Es una entrada nueva o un reingreso?", 
        [f"🌟 Entrada Normal (${costo_normal})", f"🔥 Reingreso/Rebuy (${costo_reingreso})"]
    )
    
    # Asignamos el valor económico que se irá a la base de datos
    if "Normal" in tipo_participacion:
        aporte_actual = costo_normal
        tipo_texto = "Normal"
    else:
        aporte_actual = costo_reingreso
        tipo_texto = "Reingreso"

    def fmt(eq): return f"{eq} (Gr.{equipos_mundial_2026[eq]})"

    lista_completa = sorted(list(equipos_mundial_2026.keys()))
    campeon = st.selectbox("🥇 1er Puesto (Campeón):", options=["---"] + lista_completa, format_func=lambda x: "--- Selecciona un equipo ---" if x == "---" else fmt(x))

    opciones_subcampeon = obtener_subcampeones_validos(campeon)
    subcampeon = st.selectbox("🥈 2do Puesto (Subcampeón):", options=["---"] + opciones_subcampeon, format_func=lambda x: "--- Primero elige al Campeón ---" if x == "---" else fmt(x), disabled=(campeon == "---"))

    opciones_tercero = obtener_terceros_validos(campeon, subcampeon)
    tercero = st.selectbox("🥉 3er Puesto:", options=["---"] + opciones_tercero, format_func=lambda x: "--- Primero elige al Subcampeón ---" if x == "---" else fmt(x), disabled=(subcampeon == "---"))

    if st.button("Subir a la Nube ☁️"):
        if not nombre_grupo:
            st.error("⚠️ Falta el nombre del Grupo.")
        elif not nombre.strip():
            st.error("⚠️ Falta el nombre del jugador.")
        elif "---" in [campeon, subcampeon, tercero]:
            st.error("⚠️ Completa el podio para participar.")
        else:
            nuevo_registro = {
                "Grupo_Polla": nombre_grupo,
                "Jugador": nombre.strip(),
                "Tipo": tipo_texto,
                "Aporte": aporte_actual,
                "1er Puesto": campeon,
                "2do Puesto": subcampeon,
                "3er Puesto": tercero
            }
            # Se va directo al Google Sheet
            guardar_nuevo_registro(nuevo_registro)
            st.success(f"¡Éxito! Predicción de {nombre} ({tipo_texto}) guardada en Google Drive.")
            st.rerun() 

with col2:
    st.markdown(f"### 📊 Tabla en Vivo")
    if not df_grupo_actual.empty:
        # Mostramos la tabla sin la columna interna del nombre de grupo
        st.dataframe(df_grupo_actual.drop(columns=["Grupo_Polla"]), use_container_width=True)
    else:
        st.info("La tabla está vacía. Comienza a registrar predicciones.")