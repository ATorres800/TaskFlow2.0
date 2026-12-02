# Modulos para variables de entorno, temporizador en segundo plano, navegador y app Flask
import os
import threading
import webbrowser
from App import app

# Ejecuta el servidor solo cuando este archivo se corre como script principal
if __name__ == "__main__":
    # Obtiene host, puerto y modo debug desde variables de entorno con valores por defecto
    host = os.getenv("FLASK_HOST", "localhost")
    port = int(os.getenv("FLASK_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "0").strip().lower() in ("1", "true", "yes")
    url = f"http://{host}:{port}/login"

    # Abre el navegador tras 1 segundo evitando duplicar la pestana en el recargador de debug
    if not debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    # Inicia el servidor web de Flask
    app.run(host=host, port=port, debug=debug)