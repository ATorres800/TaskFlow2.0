# Funciones de Werkzeug para crear y verificar hashes seguros de contraseñas
from werkzeug.security import check_password_hash, generate_password_hash

# Importa las utilidades de conexión y consulta a la base de datos según la ruta del módulo
try:
    from Servicios.BaseDatos import ejecutar_comando, ejecutar_consulta
except ModuleNotFoundError:
    from BaseDatos import ejecutar_comando, ejecutar_consulta

# Roles permitidos en el sistema para validación de cuentas
ROLES_VALIDOS = ("Estudiante", "Profesor", "Administrador")


def registrar_usuario(nombre, contrasena, rol="Estudiante"):
    #Registra un nuevo usuario activo con contraseña encriptada.
    # Limpia espacios en blanco y valida campos obligatorios y rol permitido
    nombre = (nombre or "").strip()
    rol = (rol or "").strip()

    if not nombre or not contrasena:
        raise ValueError("El nombre y la contrasena son obligatorios.")

    if rol not in ROLES_VALIDOS:
        raise ValueError("Rol invalido. Debe ser Estudiante, Profesor o Administrador.")

    # Evita registrar dos cuentas con el mismo nombre de usuario
    existente = ejecutar_consulta(
        "SELECT IdUsuario FROM dbo.Usuario WHERE Nombre = ?",
        (nombre,),
        fetch_one=True,
    )
    if existente:
        raise ValueError("Ya existe un usuario registrado con ese nombre.")

    # Genera el hash de la contraseña e inserta el usuario con estado activo (1)
    hash_pass = generate_password_hash(contrasena)

    nuevo_id = ejecutar_comando(
        """
        INSERT INTO dbo.Usuario (Nombre, ContrasenaHash, Rol, Activo)
        OUTPUT INSERTED.IdUsuario
        VALUES (?, ?, ?, 1)
        """,
        (nombre, hash_pass, rol),
        return_identity=True,
    )
    return nuevo_id


def autenticar_usuario(nombre, contrasena):
    #Valida credenciales y estado de cuenta para iniciar sesión.
    # Verifica que se hayan enviado nombre y contraseña
    nombre = (nombre or "").strip()
    if not nombre or not contrasena:
        return None

    # Busca al usuario por nombre en la base de datos
    usuario = ejecutar_consulta(
        """
        SELECT IdUsuario, Nombre, ContrasenaHash, Rol, Activo
        FROM dbo.Usuario
        WHERE Nombre = ?
        """,
        (nombre,),
        fetch_one=True,
    )

    if not usuario:
        return None

    # Impide el acceso si la cuenta está desactivada por el administrador
    if not usuario["Activo"]:
        raise PermissionError("La cuenta esta desactivada.")

    # Comprueba la contraseña ingresada contra el hash almacenado
    if not check_password_hash(usuario["ContrasenaHash"], contrasena):
        return None

    # Retorna únicamente los datos básicos necesarios para la sesión
    return {
        "IdUsuario": usuario["IdUsuario"],
        "Nombre": usuario["Nombre"],
        "Rol": usuario["Rol"],
    }