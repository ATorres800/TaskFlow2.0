# Modulos estandar y externos para variables de entorno, rutas y conexion ODBC
import os
from pathlib import Path
import pyodbc
from dotenv import load_dotenv

# Busca y carga el archivo .env en la carpeta actual o en carpetas superiores
BASE_DIR = Path(__file__).resolve().parent
for env_path in (BASE_DIR / ".env", BASE_DIR.parent / ".env", BASE_DIR.parent.parent / ".env"):
    if env_path.exists():
        load_dotenv(env_path)
        break
else:
    load_dotenv()


def obtener_conexion():
    """Crea y devuelve una conexion a Microsoft SQL Server usando .env."""
    # Lee los parametros de conexion desde las variables de entorno
    driver = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")
    server = os.getenv("DB_SERVER")
    database = os.getenv("DB_NAME")
    user = os.getenv("DB_USER", "")
    password = os.getenv("DB_PASSWORD", "")
    trusted = os.getenv("DB_TRUSTED_CONNECTION", "no").strip().lower()

    # Verifica que existan el servidor y la base de datos configurados
    if not server or not database:
        raise ValueError("Faltan DB_SERVER o DB_NAME en el archivo .env")

    # Construye la cadena de conexion con autenticacion de Windows o con usuario/contrasena
    if trusted in ("yes", "true", "1"):
        conn_str = (
            f"DRIVER={{{driver}}};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"Trusted_Connection=yes;"
            f"TrustServerCertificate=yes;"
        )
    else:
        conn_str = (
            f"DRIVER={{{driver}}};"
            f"SERVER={server};"
            f"DATABASE={database};"
            f"UID={user};"
            f"PWD={password};"
            f"TrustServerCertificate=yes;"
        )

    # Abre la conexion con tiempo de espera de 5 segundos
    return pyodbc.connect(conn_str, timeout=5)


def ejecutar_consulta(query, params=None, fetch_one=False):
    """Ejecuta un SELECT parametrizado y devuelve lista de dicts o un dict."""
    params = params or ()
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)
        # Obtiene los nombres de las columnas para armar diccionarios
        columnas = [col[0] for col in cursor.description] if cursor.description else []

        # Devuelve un solo registro o toda la lista de resultados
        if fetch_one:
            fila = cursor.fetchone()
            return dict(zip(columnas, fila)) if fila else None

        filas = cursor.fetchall()
        return [dict(zip(columnas, fila)) for fila in filas]


def ejecutar_comando(query, params=None, return_identity=False):
    """Ejecuta INSERT, UPDATE o DELETE parametrizado y confirma la transaccion."""
    params = params or ()
    with obtener_conexion() as conn:
        cursor = conn.cursor()
        cursor.execute(query, params)

        # Recupera el ID generado si se solicita (por ejemplo con OUTPUT INSERTED.Id...)
        nuevo_id = None
        if return_identity:
            row = cursor.fetchone()
            if row and row[0] is not None:
                nuevo_id = int(row[0])

        # Confirma los cambios en la base de datos
        conn.commit()
        return nuevo_id if return_identity else cursor.rowcount