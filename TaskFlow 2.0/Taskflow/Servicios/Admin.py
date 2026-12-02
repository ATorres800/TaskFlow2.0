# Importa las utilidades de acceso a SQL Server según el contexto de ejecución del paquete
try:
    from Servicios.BaseDatos import ejecutar_comando, ejecutar_consulta
except ModuleNotFoundError:
    from BaseDatos import ejecutar_comando, ejecutar_consulta

# Utilidad para hashear contraseñas de forma segura antes de guardarlas
from werkzeug.security import generate_password_hash


def listar_usuarios():
    """Devuelve todos los usuarios registrados."""
    # Consulta todos los usuarios ordenados por rol y nombre
    return ejecutar_consulta(
        """
        SELECT IdUsuario, Nombre, Rol, Activo
        FROM dbo.Usuario
        ORDER BY Rol, Nombre
        """
    )


def listar_profesores():
    """Devuelve los usuarios con rol de profesor activos."""
    # Filtra los usuarios cuyo rol corresponde a profesor sin importar mayúsculas/minúsculas
    return ejecutar_consulta(
        """
        SELECT IdUsuario, Nombre, Rol, Activo
        FROM dbo.Usuario
        WHERE LOWER(Rol) = 'profesor'
        ORDER BY Nombre
        """
    )


def listar_estudiantes():
    """Devuelve los usuarios con rol de estudiante."""
    # Filtra los usuarios cuyo rol corresponde a estudiante
    return ejecutar_consulta(
        """
        SELECT IdUsuario, Nombre, Rol, Activo
        FROM dbo.Usuario
        WHERE LOWER(Rol) = 'estudiante'
        ORDER BY Nombre
        """
    )


def listar_cursos_admin():
    """Lista todos los cursos junto con el profesor asignado si existe."""
    # Une cursos con usuarios mediante LEFT JOIN para incluir cursos sin profesor asignado
    return ejecutar_consulta(
        """
        SELECT
            c.IdCurso,
            c.IdProfesor,
            c.CodigoMateria,
            c.NombreMateria,
            c.Seccion,
            u.Nombre AS NombreProfesor
        FROM dbo.Curso c
        LEFT JOIN dbo.Usuario u ON c.IdProfesor = u.IdUsuario
        ORDER BY c.CodigoMateria, c.Seccion
        """
    )


def crear_curso(codigo_materia, nombre_materia, seccion, id_profesor=None):
    """Crea un curso nuevo y opcionalmente lo asigna a un profesor."""
    # Limpia espacios en blanco y valida los campos obligatorios del curso
    codigo_limpio = (codigo_materia or "").strip()
    nombre_limpio = (nombre_materia or "").strip()
    seccion_limpia = (seccion or "").strip()

    if not codigo_limpio or not nombre_limpio or not seccion_limpia:
        raise ValueError("Codigo, nombre de materia y seccion son obligatorios.")

    # Convierte el ID del profesor a entero si viene informado
    profesor_id = int(id_profesor) if id_profesor else None

    # Inserta el curso y retorna el ID generado
    return ejecutar_comando(
        """
        INSERT INTO dbo.Curso (IdProfesor, CodigoMateria, NombreMateria, Seccion)
        OUTPUT INSERTED.IdCurso
        VALUES (?, ?, ?, ?)
        """,
        (profesor_id, codigo_limpio, nombre_limpio, seccion_limpia),
        return_identity=True,
    )


def asignar_profesor_curso(id_curso, id_profesor):
    """Asigna o cambia el profesor de un curso existente."""
    if not id_curso:
        raise ValueError("Debes seleccionar un curso.")

    profesor_id = int(id_profesor) if id_profesor else None

    # Actualiza la asignación del profesor en el curso indicado
    ejecutar_comando(
        """
        UPDATE dbo.Curso
        SET IdProfesor = ?
        WHERE IdCurso = ?
        """,
        (profesor_id, int(id_curso)),
    )


def matricular_estudiante(id_estudiante, id_curso):
    """Matricula a un estudiante en un curso evitando duplicados."""
    if not id_estudiante or not id_curso:
        raise ValueError("Debes seleccionar un estudiante y un curso.")

    # Verifica si la matrícula ya existe para evitar registros duplicados
    existente = ejecutar_consulta(
        """
        SELECT IdMatricula
        FROM dbo.Matricula
        WHERE IdEstudiante = ? AND IdCurso = ?
        """,
        (int(id_estudiante), int(id_curso)),
    )
    if existente:
        raise ValueError("El estudiante ya esta matriculado en este curso.")

    # Registra la nueva matrícula y devuelve su ID
    return ejecutar_comando(
        """
        INSERT INTO dbo.Matricula (IdEstudiante, IdCurso)
        OUTPUT INSERTED.IdMatricula
        VALUES (?, ?)
        """,
        (int(id_estudiante), int(id_curso)),
        return_identity=True,
    )


def listar_matriculas_admin():
    """Lista las matriculas actuales con estudiante y curso."""
    # Combina matrículas, usuarios y cursos para mostrar nombres y códigos legibles
    return ejecutar_consulta(
        """
        SELECT
            m.IdMatricula,
            m.IdEstudiante,
            m.IdCurso,
            u.Nombre AS NombreEstudiante,
            c.CodigoMateria,
            c.NombreMateria,
            c.Seccion
        FROM dbo.Matricula m
        INNER JOIN dbo.Usuario u ON m.IdEstudiante = u.IdUsuario
        INNER JOIN dbo.Curso c ON m.IdCurso = c.IdCurso
        ORDER BY c.CodigoMateria, c.Seccion, u.Nombre
        """
    )


def alternar_estado_usuario(id_usuario):
    """Activa o desactiva la columna Activo de un usuario."""
    # Consulta el estado actual del usuario antes de invertirlo
    usuarios = ejecutar_consulta(
        "SELECT Activo FROM dbo.Usuario WHERE IdUsuario = ?",
        (int(id_usuario),),
    )
    if not usuarios:
        raise ValueError("Usuario no encontrado.")

    estado_actual = bool(usuarios[0]["Activo"])
    nuevo_estado = 0 if estado_actual else 1

    # Guarda el nuevo estado sin eliminar el registro de la base de datos
    ejecutar_comando(
        "UPDATE dbo.Usuario SET Activo = ? WHERE IdUsuario = ?",
        (nuevo_estado, int(id_usuario)),
    )


# Conjunto de roles permitidos en formato Título
ROLES_VALIDOS = {"Estudiante", "Profesor", "Administrador"}


def crear_usuario_admin(nombre, contrasena, rol, activo=1):
    """Crea un usuario nuevo con contrasena hasheada y rol en formato Titulo."""
    # Normaliza nombre y rol, y valida datos obligatorios
    nombre_limpio = (nombre or "").strip()
    rol_limpio = (rol or "").strip().capitalize()
    clave = contrasena or ""

    if not nombre_limpio or not clave:
        raise ValueError("Nombre y contrasena son obligatorios.")

    if rol_limpio not in ROLES_VALIDOS:
        raise ValueError("Rol no valido. Usa Estudiante, Profesor o Administrador.")

    # Impide crear dos usuarios con el mismo nombre
    existente = ejecutar_consulta(
        "SELECT IdUsuario FROM dbo.Usuario WHERE Nombre = ?",
        (nombre_limpio,),
    )
    if existente:
        raise ValueError("Ya existe un usuario con ese nombre.")

    # Hashea la contraseña y convierte el estado inicial a 1 o 0
    contrasena_hash = generate_password_hash(clave)
    estado_activo = 1 if str(activo) in ("1", "True", "true", "on") else 0

    return ejecutar_comando(
        """
        INSERT INTO dbo.Usuario (Nombre, ContrasenaHash, Rol, Activo)
        OUTPUT INSERTED.IdUsuario
        VALUES (?, ?, ?, ?)
        """,
        (nombre_limpio, contrasena_hash, rol_limpio, estado_activo),
        return_identity=True,
    )


def obtener_metricas_sistema():
    """Calcula metricas generales y de progreso desde las tablas existentes."""
    # Obtiene datos base de usuarios, cursos y matrículas
    usuarios = listar_usuarios()
    cursos = listar_cursos_admin()
    matriculas = listar_matriculas_admin()

    # Calcula totales y desglose por rol
    total_usuarios = len(usuarios)
    usuarios_activos = sum(1 for u in usuarios if bool(u.get("Activo")))
    total_estudiantes = sum(1 for u in usuarios if (u.get("Rol") or "").lower() == "estudiante")
    total_profesores = sum(1 for u in usuarios if (u.get("Rol") or "").lower() == "profesor")
    total_admins = sum(1 for u in usuarios if (u.get("Rol") or "").lower() == "administrador")

    # Calcula cobertura de cursos con profesor asignado
    cursos_con_profesor = sum(1 for c in cursos if c.get("IdProfesor") is not None)
    pct_cursos_asignados = round((cursos_con_profesor / len(cursos)) * 100, 1) if cursos else 0.0

    # Consulta actividades y calificaciones registradas para estimar el avance
    stats_eval = ejecutar_consulta(
        """
        SELECT
            COUNT(DISTINCT a.IdActividad) AS TotalActividades,
            COUNT(cal.IdCalificacion) AS TotalCalificaciones
        FROM dbo.ActividadAcademica a
        LEFT JOIN dbo.Calificacion cal ON cal.IdActividad = a.IdActividad
        """
    )

    total_actividades = int((stats_eval[0].get("TotalActividades") or 0)) if stats_eval else 0
    total_calificaciones = int((stats_eval[0].get("TotalCalificaciones") or 0)) if stats_eval else 0
    total_esperadas = len(matriculas) * total_actividades
    pct_avance_evaluaciones = (
        round((total_calificaciones / total_esperadas) * 100, 1) if total_esperadas > 0 else 0.0
    )

    return {
        "total_usuarios": total_usuarios,
        "usuarios_activos": usuarios_activos,
        "total_estudiantes": total_estudiantes,
        "total_profesores": total_profesores,
        "total_admins": total_admins,
        "total_cursos": len(cursos),
        "cursos_con_profesor": cursos_con_profesor,
        "pct_cursos_asignados": pct_cursos_asignados,
        "total_matriculas": len(matriculas),
        "total_actividades": total_actividades,
        "total_calificaciones": total_calificaciones,
        "pct_avance_evaluaciones": pct_avance_evaluaciones,
    }


def editar_usuario_admin(id_usuario, nombre, rol, activo=1, contrasena=None):
    """Actualiza datos de un usuario existente sin eliminar registros."""
    # Limpia y valida los campos recibidos desde el formulario de edición
    nombre_limpio = (nombre or "").strip()
    rol_limpio = (rol or "").strip().capitalize()
    clave_nueva = (contrasena or "").strip()

    if not id_usuario:
        raise ValueError("Usuario no valido.")

    if not nombre_limpio:
        raise ValueError("El nombre de usuario es obligatorio.")

    if rol_limpio not in ROLES_VALIDOS:
        raise ValueError("Rol no valido. Usa Estudiante, Profesor o Administrador.")

    # Confirma que el usuario exista y que no haya otro con el mismo nombre
    usuario_actual = ejecutar_consulta(
        "SELECT IdUsuario FROM dbo.Usuario WHERE IdUsuario = ?",
        (id_usuario,),
    )
    if not usuario_actual:
        raise ValueError("No se encontro el usuario indicado.")

    duplicado = ejecutar_consulta(
        "SELECT IdUsuario FROM dbo.Usuario WHERE Nombre = ? AND IdUsuario <> ?",
        (nombre_limpio, id_usuario),
    )
    if duplicado:
        raise ValueError("Ya existe otro usuario con ese nombre.")

    estado_activo = 1 if str(activo) in ("1", "True", "true", "on") else 0

    # Solo actualiza la contraseña si se ingresó una nueva
    if clave_nueva:
        contrasena_hash = generate_password_hash(clave_nueva)
        return ejecutar_comando(
            """
            UPDATE dbo.Usuario
            SET Nombre = ?, Rol = ?, Activo = ?, ContrasenaHash = ?
            WHERE IdUsuario = ?
            """,
            (nombre_limpio, rol_limpio, estado_activo, contrasena_hash, id_usuario),
        )

    return ejecutar_comando(
        """
        UPDATE dbo.Usuario
        SET Nombre = ?, Rol = ?, Activo = ?
        WHERE IdUsuario = ?
        """,
        (nombre_limpio, rol_limpio, estado_activo, id_usuario),
    )