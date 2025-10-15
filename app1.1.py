import streamlit as st
import sqlite3
import pandas as pd
import hashlib
import os
from datetime import datetime

# Configuración
st.set_page_config(
    page_title="Sistema de Películas",
    page_icon="🎬",
    layout="wide"
)

# Constantes
DB_FILE = "peliculas.db"

def init_database():
    """Inicializar base de datos simple"""
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        
        # Tabla de películas
        c.execute('''
            CREATE TABLE IF NOT EXISTS peliculas (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT,
                genero TEXT,
                idioma TEXT,
                traduccion TEXT,
                fecha TEXT,
                pais TEXT
            )
        ''')
        
        # Tabla de usuarios
        c.execute('''
            CREATE TABLE IF NOT EXISTS usuarios (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE,
                password TEXT,
                nombre TEXT
            )
        ''')
        
        # Usuario por defecto
        c.execute("SELECT COUNT(*) FROM usuarios WHERE username='admin'")
        if c.fetchone()[0] == 0:
            password_hash = hashlib.sha256("admin123".encode()).hexdigest()
            c.execute("INSERT INTO usuarios (username, password, nombre) VALUES (?, ?, ?)",
                     ("admin", password_hash, "Administrador"))
        
        # Datos de ejemplo
        c.execute("SELECT COUNT(*) FROM peliculas")
        if c.fetchone()[0] == 0:
            peliculas = [
                ("Inception", "Ciencia Ficción", "Inglés", "Sí", "2010-07-16", "USA"),
                ("El Laberinto del Fauno", "Fantasía", "Español", "Sí", "2006-10-11", "España"),
                ("Parasite", "Thriller", "Coreano", "Sí", "2019-05-30", "Corea del Sur")
            ]
            c.executemany("INSERT INTO peliculas (nombre, genero, idioma, traduccion, fecha, pais) VALUES (?, ?, ?, ?, ?, ?)", peliculas)
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        st.error(f"Error BD: {e}")
        return False

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def verificar_login(username, password):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        password_hash = hash_password(password)
        c.execute("SELECT nombre FROM usuarios WHERE username=? AND password=?", (username, password_hash))
        result = c.fetchone()
        conn.close()
        return result[0] if result else None
    except:
        return None

def obtener_peliculas():
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("SELECT * FROM peliculas")
        peliculas = c.fetchall()
        conn.close()
        return peliculas
    except:
        return []

def agregar_pelicula(nombre, genero, idioma, traduccion, fecha, pais):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("INSERT INTO peliculas (nombre, genero, idioma, traduccion, fecha, pais) VALUES (?, ?, ?, ?, ?, ?)",
                 (nombre, genero, idioma, traduccion, fecha, pais))
        conn.commit()
        conn.close()
        return True, "✅ Película agregada"
    except Exception as e:
        return False, f"❌ Error: {e}"

def eliminar_pelicula(pelicula_id):
    try:
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute("DELETE FROM peliculas WHERE id=?", (pelicula_id,))
        conn.commit()
        conn.close()
        return True, "✅ Película eliminada"
    except Exception as e:
        return False, f"❌ Error: {e}"

# ==================== FUNCIONES DE ACTUALIZACIÓN MASIVA ====================
def conectar_db():
    """Conectar a la base de datos"""
    return sqlite3.connect(DB_FILE)

def limpiar_tabla():
    """Limpiar tabla de películas"""
    conn = conectar_db()
    c = conn.cursor()
    c.execute("DELETE FROM peliculas")
    conn.commit()
    conn.close()
    return "🗑️ Tabla limpiada correctamente"

def importar_desde_csv(archivo_csv):
    """Importar datos desde archivo CSV"""
    try:
        # Leer CSV
        df = pd.read_csv(archivo_csv)
        
        conn = conectar_db()
        c = conn.cursor()
        
        registros_procesados = 0
        errores = []
        
        for _, fila in df.iterrows():
            try:
                # Mapear columnas automáticamente
                nombre = fila.get('nombre', fila.get('Nombre', fila.get('title', '')))
                genero = fila.get('genero', fila.get('Género', fila.get('genre', '')))
                idioma = fila.get('idioma', fila.get('Idioma', fila.get('language', '')))
                traduccion = fila.get('traduccion', fila.get('Traducción', fila.get('translation', 'No')))
                fecha = fila.get('fecha', fila.get('Fecha', fila.get('date', '')))
                pais = fila.get('pais', fila.get('País', fila.get('country', '')))
                
                # Validar datos esenciales
                if nombre and genero:
                    c.execute(
                        "INSERT INTO peliculas (nombre, genero, idioma, traduccion, fecha, pais) VALUES (?, ?, ?, ?, ?, ?)",
                        (nombre, genero, idioma, traduccion, fecha, pais)
                    )
                    registros_procesados += 1
                else:
                    errores.append(f"Fila {_+1}: Datos insuficientes")
                    
            except Exception as e:
                errores.append(f"Fila {_+1}: {str(e)}")
        
        conn.commit()
        conn.close()
        
        return True, f"✅ {registros_procesados} registros importados", errores
        
    except Exception as e:
        return False, f"❌ Error en importación: {str(e)}", []

def exportar_a_csv():
    """Exportar datos a CSV"""
    try:
        conn = conectar_db()
        df = pd.read_sql_query("SELECT * FROM peliculas", conn)
        conn.close()
        
        if df.empty:
            return None, "No hay datos para exportar"
        
        csv_data = df.to_csv(index=False)
        return csv_data, f"✅ {len(df)} registros listos para exportar"
        
    except Exception as e:
        return None, f"❌ Error en exportación: {str(e)}"

def actualizar_pelicula_masiva():
    """Interfaz para actualización masiva"""
    st.header("🔄 Herramientas de Actualización Masiva")
    
    tab1, tab2, tab3, tab4 = st.tabs(["📤 Exportar CSV", "📥 Importar CSV", "🔄 Actualizar Rápido", "🗑️ Limpiar Datos"])
    
    with tab1:
        st.subheader("Exportar Datos a CSV")
        
        if st.button("📥 Generar Archivo CSV"):
            csv_data, mensaje = exportar_a_csv()
            
            if csv_data:
                st.download_button(
                    label="⬇️ Descargar CSV Completo",
                    data=csv_data,
                    file_name=f"peliculas_export_{datetime.now().strftime('%Y%m%d')}.csv",
                    mime="text/csv"
                )
                st.success(mensaje)
            else:
                st.error(mensaje)
        
        # Mostrar vista previa
        peliculas = obtener_peliculas()
        if peliculas:
            st.subheader("📋 Vista Previa de Datos")
            # Convertir a DataFrame para mejor visualización
            df_preview = pd.DataFrame(peliculas, columns=['ID', 'Nombre', 'Género', 'Idioma', 'Traducción', 'Fecha', 'País'])
            st.dataframe(df_preview.head(10))
            st.write(f"Total de películas en base de datos: {len(peliculas)}")
    
    with tab2:
        st.subheader("Importar Datos desde CSV")
        
        st.info("""
        **📝 Formato esperado del CSV:**
        - nombre, genero, idioma, traduccion, fecha, pais
        - **Nombres alternativos aceptados:**
          - nombre / Nombre / title
          - genero / Género / genre  
          - idioma / Idioma / language
          - traduccion / Traducción / translation
          - fecha / Fecha / date
          - pais / País / country
        """)
        
        archivo_csv = st.file_uploader("Subir archivo CSV", type=['csv'])
        
        opciones_importacion = st.radio(
            "Modo de importación:",
            ["➕ Agregar nuevos registros", "🔄 Reemplazar todos los datos"]
        )
        
        if archivo_csv is not None:
            # Mostrar vista previa del CSV
            df_preview = pd.read_csv(archivo_csv)
            st.subheader("👀 Vista previa del archivo:")
            st.dataframe(df_preview.head())
            
            if st.button("🚀 Ejecutar Importación", type="primary"):
                with st.spinner("Importando datos..."):
                    if "Reemplazar" in opciones_importacion:
                        limpiar_tabla()
                    
                    success, mensaje, errores = importar_desde_csv(archivo_csv)
                    
                    if success:
                        st.success(mensaje)
                        if errores:
                            st.warning(f"⚠️ Se encontraron {len(errores)} errores:")
                            with st.expander("Ver detalles de errores"):
                                for error in errores[:10]:  # Mostrar solo primeros 10 errores
                                    st.write(f"• {error}")
                    else:
                        st.error(mensaje)
                
                st.rerun()
    
    with tab3:
        st.subheader("Actualización Rápida por Texto")
        st.write("Agregar múltiples películas usando formato simple")
        
        with st.form("agregar_rapido"):
            st.write("**📝 Formato por línea:** `nombre;género;idioma;traducción;fecha;país`")
            datos_texto = st.text_area(
                "Ingresa los datos (una película por línea):",
                height=200,
                placeholder="Ejemplo:\nEl Padrino;Drama;Inglés;Sí;1972-03-24;USA\nToy Story;Animación;Inglés;Sí;1995-11-22;USA\nAvatar;Ciencia Ficción;Inglés;Sí;2009-12-18;USA"
            )
            
            if st.form_submit_button("➕ Agregar Películas"):
                if datos_texto:
                    lineas = datos_texto.strip().split('\n')
                    conn = conectar_db()
                    c = conn.cursor()
                    
                    agregadas = 0
                    errores = []
                    
                    for i, linea in enumerate(lineas):
                        try:
                            datos = [d.strip() for d in linea.split(';')]
                            if len(datos) == 6:
                                nombre, genero, idioma, traduccion, fecha, pais = datos
                                if nombre and genero:
                                    c.execute(
                                        "INSERT INTO peliculas (nombre, genero, idioma, traduccion, fecha, pais) VALUES (?, ?, ?, ?, ?, ?)",
                                        (nombre, genero, idioma, traduccion, fecha, pais)
                                    )
                                    agregadas += 1
                                else:
                                    errores.append(f"Línea {i+1}: Nombre y género requeridos")
                            else:
                                errores.append(f"Línea {i+1}: Formato incorrecto (se esperaban 6 campos, se encontraron {len(datos)})")
                                
                        except Exception as e:
                            errores.append(f"Línea {i+1}: {str(e)}")
                    
                    conn.commit()
                    conn.close()
                    
                    st.success(f"✅ {agregadas} películas agregadas correctamente")
                    if errores:
                        st.warning(f"❌ {len(errores)} líneas con errores:")
                        for error in errores[:10]:
                            st.write(f"• {error}")
    
    with tab4:
        st.subheader("🗑️ Herramientas de Limpieza")
        st.warning("⚠️ Zona de peligro - Estas acciones no se pueden deshacer")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🧹 Limpiar Todos los Datos", type="primary"):
                if st.checkbox("✅ Confirmar que quiero eliminar TODOS los datos permanentemente"):
                    mensaje = limpiar_tabla()
                    st.success(mensaje)
                    st.rerun()
        
        with col2:
            if st.button("📊 Generar Datos de Ejemplo"):
                conn = conectar_db()
                c = conn.cursor()
                
                ejemplos = [
                    ("El Señor de los Anillos", "Fantasía", "Inglés", "Sí", "2001-12-19", "USA"),
                    ("Matrix", "Ciencia Ficción", "Inglés", "Sí", "1999-03-31", "USA"),
                    ("Coco", "Animación", "Español", "Sí", "2017-10-27", "México"),
                    ("Roma", "Drama", "Español", "Sí", "2018-08-30", "México"),
                    ("Shrek", "Animación", "Inglés", "Sí", "2001-05-18", "USA"),
                    ("El Hijo de la Novia", "Comedia", "Español", "No", "2001-08-16", "Argentina"),
                    ("Oldboy", "Thriller", "Coreano", "Sí", "2003-11-21", "Corea del Sur"),
                    ("Amélie", "Comedia", "Francés", "No", "2001-04-25", "Francia"),
                    ("Ciudad de Dios", "Drama", "Portugués", "Sí", "2002-08-30", "Brasil"),
                    ("El Viaje de Chihiro", "Animación", "Japonés", "Sí", "2001-07-20", "Japón")
                ]
                
                c.executemany(
                    "INSERT INTO peliculas (nombre, genero, idioma, traduccion, fecha, pais) VALUES (?, ?, ?, ?, ?, ?)",
                    ejemplos
                )
                conn.commit()
                conn.close()
                st.success("✅ 10 películas de ejemplo agregadas")
                st.rerun()

# ==================== INTERFAZ PRINCIPAL ====================
def pagina_login():
    st.title("🎬 Sistema de Gestión de Películas")
    st.subheader("Inicio de Sesión")
    
    with st.form("login"):
        user = st.text_input("Usuario")
        pwd = st.text_input("Contraseña", type="password")
        
        if st.form_submit_button("Entrar"):
            if user and pwd:
                nombre = verificar_login(user, pwd)
                if nombre:
                    st.session_state.update({
                        'logged_in': True,
                        'user': user,
                        'nombre': nombre
                    })
                    st.success(f"Bienvenido {nombre}!")
                    st.rerun()
                else:
                    st.error("Credenciales incorrectas")
            else:
                st.warning("Completa ambos campos")
    
    st.info("**Demo:** usuario: **admin** | contraseña: **admin123**")

def pagina_principal():
    st.title("🎬 Gestión de Películas")
    st.write(f"👤 Usuario: **{st.session_state.nombre}**")
    
    if st.button("🚪 Cerrar Sesión"):
        st.session_state.clear()
        st.rerun()
    
    st.markdown("---")
    
    # Navegación principal con todas las opciones
    opcion = st.radio(
        "Navegación", 
        ["📊 Dashboard", "🎭 Ver Películas", "➕ Agregar Individual", "🔄 Actualización Masiva"], 
        horizontal=True
    )
    
    if opcion == "📊 Dashboard":
        mostrar_dashboard()
    elif opcion == "🎭 Ver Películas":
        mostrar_peliculas()
    elif opcion == "➕ Agregar Individual":
        agregar_pelicula_form()
    elif opcion == "🔄 Actualización Masiva":
        actualizar_pelicula_masiva()

def mostrar_dashboard():
    st.header("📊 Dashboard")
    
    peliculas = obtener_peliculas()
    if not peliculas:
        st.info("No hay películas registradas. Usa las herramientas de actualización para agregar datos.")
        return
    
    # Métricas principales
    st.subheader("📈 Métricas Principales")
    col1, col2, col3, col4 = st.columns(4)
    with col1: 
        st.metric("Total Películas", len(peliculas))
    with col2: 
        generos = len(set(p[2] for p in peliculas))
        st.metric("Géneros Diferentes", generos)
    with col3: 
        idiomas = len(set(p[3] for p in peliculas))
        st.metric("Idiomas", idiomas)
    with col4: 
        con_traduccion = sum(1 for p in peliculas if p[4] == "Sí")
        st.metric("Con Traducción", con_traduccion)
    
    # Últimas películas agregadas
    st.subheader("🎬 Últimas Películas")
    for pelicula in peliculas[-5:]:  # Mostrar últimas 5
        id_peli, nombre, genero, idioma, traduccion, fecha, pais = pelicula
        
        with st.container():
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**{nombre}**")
                st.write(f"*{genero}* | 🌍 {pais} | 🗣️ {idioma} | 🔄 {traduccion}")
            with col2:
                st.write(f"📅 {fecha}")
            st.markdown("---")

def mostrar_peliculas():
    st.header("🎭 Lista Completa de Películas")
    
    peliculas = obtener_peliculas()
    
    if not peliculas:
        st.info("No hay películas registradas")
        return
    
    # Búsqueda simple
    busqueda = st.text_input("🔍 Buscar por nombre")
    if busqueda:
        peliculas = [p for p in peliculas if busqueda.lower() in p[1].lower()]
    
    # Mostrar en formato tabla mejorada
    for pelicula in peliculas:
        id_peli, nombre, genero, idioma, traduccion, fecha, pais = pelicula
        
        with st.container():
            col1, col2, col3 = st.columns([3, 2, 1])
            with col1:
                st.subheader(nombre)
                st.write(f"**Género:** {genero} | **Idioma:** {idioma} | **País:** {pais}")
            with col2:
                st.write(f"**Traducción:** {traduccion} | **Fecha:** {fecha}")
            with col3:
                st.write(f"**ID:** {id_peli}")
            st.markdown("---")
    
    st.info(f"📊 Mostrando {len(peliculas)} películas")

def agregar_pelicula_form():
    st.header("➕ Agregar Película Individual")
    
    with st.form("agregar_pelicula"):
        nombre = st.text_input("Nombre de la película*")
        genero = st.text_input("Género*")
        idioma = st.text_input("Idioma Original*")
        traduccion = st.selectbox("Traducción Disponible*", ["Sí", "No"])
        fecha = st.date_input("Fecha de Estreno*")
        pais = st.text_input("País de Origen*")
        
        if st.form_submit_button("✅ Agregar Película"):
            if all([nombre, genero, idioma, pais]):
                success, msg = agregar_pelicula(
                    nombre, genero, idioma, traduccion,
                    fecha.strftime("%Y-%m-%d"), pais
                )
                if success:
                    st.success(msg)
                else:
                    st.error(msg)
            else:
                st.warning("Por favor completa todos los campos obligatorios (*)")

def main():
    # Inicializar estado
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
    
    # Inicializar bases de datos
    if not init_database():
        st.error("Error crítico: No se pudieron inicializar las bases de datos")
        return
    
    # Mostrar interfaz
    if not st.session_state.logged_in:
        pagina_login()
    else:
        pagina_principal()

if __name__ == "__main__":
    main()