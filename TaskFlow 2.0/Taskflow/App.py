# Modulos estandar, carga de entorno y clase principal de Flask
import os
from pathlib import Path
from dotenv import load_dotenv
from flask import Flask

# Busca y carga el archivo .env desde la carpeta actual o el directorio padre
BASE_DIR = Path(__file__).resolve().parent
for env_path in (BASE_DIR / ".env", BASE_DIR.parent / ".env"):
    if env_path.exists():
        load_dotenv(env_path)
        break
else:
    load_dotenv()

# Inicializa la aplicacion Flask indicando las carpetas de plantillas y archivos estaticos
app = Flask(
    __name__,
    template_folder="Templates",
    static_folder="static",
)
# Configura la clave secreta de sesion y mensajes flash desde el entorno
app.secret_key = os.getenv("SECRET_KEY", "clave_secreta_temporal_cambiar")

# Importa las rutas y vistas para registrarlas en la instancia de Flask
import Views