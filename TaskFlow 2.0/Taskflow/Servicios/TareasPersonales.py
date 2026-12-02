# Importa las funciones de acceso a SQL Server segun como se ejecute el modulo
try:
    from Servicios.BaseDatos import ejecutar_comando, ejecutar_consulta
except ModuleNotFoundError:
    from BaseDatos import ejecutar_comando, ejecutar_consulta

# Catalogos de estados y prioridades permitidos para las tareas personales
ESTADOS_VALIDOS = ("Pendiente", "En progreso", "Completada")
PRIORIDADES_VALIDAS = ("Baja", "Media", "Alta")


def listar_tareas(id_estudiante, estado=None, prioridad=None):
    """Lista las tareas personales del estudiante con filtros opcionales."""
    # Construye la consulta base filtrando por el estudiante propietario
    sql = """
        SELECT
            IdTareaPersonal,
            IdEstudiante,
            Titulo,
            Descripcion,
            Estado,
            Prioridad,
            FechaVencimiento
        FROM dbo.TareaPersonal
        WHERE IdEstudiante = ?
    """
    params = [int(id_estudiante)]

    # Agrega filtros opcionales si vienen en el catalogo valido
    if estado and estado in ESTADOS_VALIDOS:
        sql += " AND Estado = ?"
        params.append(estado)

    if prioridad and prioridad in PRIORIDADES_VALIDAS:
        sql += " AND Prioridad = ?"
        params.append(prioridad)

    # Ordena primero las no completadas, luego por prioridad y finalmente por ID descendente
    sql += """
        ORDER BY
            CASE Estado WHEN 'Completada' THEN 1 ELSE 0 END,
            CASE Prioridad WHEN 'Alta' THEN 1 WHEN 'Media' THEN 2 ELSE 3 END,
            IdTareaPersonal DESC
    """
    return ejecutar_consulta(sql, tuple(params))


def crear_tarea(
    id_estudiante,
    titulo,
    descripcion="",
    estado="Pendiente",
    prioridad="Media",
    fecha_vencimiento=None,
):
    """Crea una tarea personal y devuelve su ID."""
    # Limpia entradas y normaliza estado, prioridad y fecha vacia
    titulo_limpio = (titulo or "").strip()
    descripcion_limpia = (descripcion or "").strip()
    estado_limpio = estado if estado in ESTADOS_VALIDOS else "Pendiente"
    prioridad_limpia = prioridad if prioridad in PRIORIDADES_VALIDAS else "Media"
    fecha_limpia = (fecha_vencimiento or "").strip() or None

    if not titulo_limpio:
        raise ValueError("El titulo de la tarea es obligatorio.")

    # Inserta la tarea en dbo.TareaPersonal y devuelve el ID generado
    return ejecutar_comando(
        """
        INSERT INTO dbo.TareaPersonal
            (IdEstudiante, Titulo, Descripcion, Estado, Prioridad, FechaVencimiento)
        OUTPUT INSERTED.IdTareaPersonal
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            int(id_estudiante),
            titulo_limpio,
            descripcion_limpia,
            estado_limpio,
            prioridad_limpia,
            fecha_limpia,
        ),
        return_identity=True,
    )


def actualizar_tarea(
    id_tarea_personal,
    id_estudiante,
    titulo,
    descripcion="",
    estado="Pendiente",
    prioridad="Media",
    fecha_vencimiento=None,
):
    """Actualiza una tarea solo si pertenece al estudiante indicado."""
    # Limpia y valida los campos antes de actualizar el registro
    titulo_limpio = (titulo or "").strip()
    descripcion_limpia = (descripcion or "").strip()
    estado_limpio = estado if estado in ESTADOS_VALIDOS else "Pendiente"
    prioridad_limpia = prioridad if prioridad in PRIORIDADES_VALIDAS else "Media"
    fecha_limpia = (fecha_vencimiento or "").strip() or None

    if not titulo_limpio:
        raise ValueError("El titulo de la tarea es obligatorio.")

    # Condiciona el UPDATE por IdTareaPersonal e IdEstudiante para evitar modificar tareas ajenas
    filas = ejecutar_comando(
        """
        UPDATE dbo.TareaPersonal
        SET Titulo = ?,
            Descripcion = ?,
            Estado = ?,
            Prioridad = ?,
            FechaVencimiento = ?
        WHERE IdTareaPersonal = ? AND IdEstudiante = ?
        """,
        (
            titulo_limpio,
            descripcion_limpia,
            estado_limpio,
            prioridad_limpia,
            fecha_limpia,
            int(id_tarea_personal),
            int(id_estudiante),
        ),
    )
    return filas > 0


def eliminar_tarea(id_tarea_personal, id_estudiante):
    """Elimina una tarea solo si pertenece al estudiante indicado."""
    # Borra unicamente si la tarea coincide con el estudiante autenticado
    filas = ejecutar_comando(
        """
        DELETE FROM dbo.TareaPersonal
        WHERE IdTareaPersonal = ? AND IdEstudiante = ?
        """,
        (int(id_tarea_personal), int(id_estudiante)),
    )
    return filas > 0


def eliminar_cuenta_estudiante(id_estudiante):
    """Elimina las tareas personales y la cuenta del estudiante."""
    # Elimina primero las tareas dependientes para respetar la integridad referencial
    ejecutar_comando(
        "DELETE FROM dbo.TareaPersonal WHERE IdEstudiante = ?",
        (int(id_estudiante),),
    )
    # Luego elimina el registro del usuario en dbo.Usuario
    filas = ejecutar_comando(
        "DELETE FROM dbo.Usuario WHERE IdUsuario = ?",
        (int(id_estudiante),),
    )
    return filas > 0