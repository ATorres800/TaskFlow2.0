# Importa las funciones de acceso a SQL Server segun como se ejecute el modulo
try:
    from Servicios.BaseDatos import ejecutar_comando, ejecutar_consulta
except ModuleNotFoundError:
    from BaseDatos import ejecutar_comando, ejecutar_consulta


# --- CONSULTAS PARA PROFESOR ---

def listar_cursos_profesor(id_profesor):
    """Devuelve los cursos asignados a un profesor."""
    # Consulta los cursos donde el profesor figura como responsable
    return ejecutar_consulta(
        """
        SELECT IdCurso, IdProfesor, CodigoMateria, NombreMateria, Seccion
        FROM dbo.Curso
        WHERE IdProfesor = ?
        ORDER BY CodigoMateria, Seccion
        """,
        (int(id_profesor),),
    )


def listar_estudiantes_curso(id_curso, id_profesor):
    """Lista los estudiantes matriculados en un curso que pertenece al profesor."""
    # Valida que el curso pertenezca al profesor y obtiene sus estudiantes matriculados
    return ejecutar_consulta(
        """
        SELECT
            m.IdMatricula,
            m.IdEstudiante,
            u.Nombre
        FROM dbo.Matricula m
        INNER JOIN dbo.Curso c ON m.IdCurso = c.IdCurso
        INNER JOIN dbo.Usuario u ON m.IdEstudiante = u.IdUsuario
        WHERE m.IdCurso = ? AND c.IdProfesor = ?
        ORDER BY u.Nombre
        """,
        (int(id_curso), int(id_profesor)),
    )


def crear_actividad(id_curso, id_profesor, titulo, descripcion="", fecha_entrega=None, valor_actividad=100):
    """Crea una actividad academica en un curso del profesor y devuelve su ID."""
    # Limpia entradas y exige un titulo para la actividad
    titulo_limpio = (titulo or "").strip()
    descripcion_limpia = (descripcion or "").strip()
    fecha_limpia = (fecha_entrega or "").strip() or None

    if not titulo_limpio:
        raise ValueError("El titulo de la actividad es obligatorio.")

    # Verifica que el curso exista y pertenezca al profesor autenticado
    curso_valido = ejecutar_consulta(
        "SELECT IdCurso FROM dbo.Curso WHERE IdCurso = ? AND IdProfesor = ?",
        (int(id_curso), int(id_profesor)),
    )
    if not curso_valido:
        raise PermissionError("No tienes permiso para crear actividades en este curso.")

    # Inserta la actividad academica y retorna su identificador
    return ejecutar_comando(
        """
        INSERT INTO dbo.ActividadAcademica
            (IdCurso, Titulo, Descripcion, FechaEntrega, ValorActividad)
        OUTPUT INSERTED.IdActividad
        VALUES (?, ?, ?, ?, ?)
        """,
        (int(id_curso), titulo_limpio, descripcion_limpia, fecha_limpia, float(valor_actividad)),
        return_identity=True,
    )


def listar_actividades_curso(id_curso):
    """Lista las actividades academicas de un curso."""
    # Recupera las actividades del curso ordenadas por fecha de entrega
    return ejecutar_consulta(
        """
        SELECT
            IdActividad,
            IdCurso,
            Titulo,
            Descripcion,
            FechaEntrega,
            ValorActividad
        FROM dbo.ActividadAcademica
        WHERE IdCurso = ?
        ORDER BY FechaEntrega ASC, IdActividad DESC
        """,
        (int(id_curso),),
    )


def guardar_calificacion(id_actividad, id_matricula, puntuacion_obtenida, comentarios=""):
    """Inserta o actualiza la calificacion de una matricula en una actividad."""
    comentarios_limpios = (comentarios or "").strip()
    # Comprueba si ya existe una nota para esa actividad y matricula
    existente = ejecutar_consulta(
        """
        SELECT IdCalificacion
        FROM dbo.Calificacion
        WHERE IdActividad = ? AND IdMatricula = ?
        """,
        (int(id_actividad), int(id_matricula)),
    )

    # Actualiza el registro existente si ya habia calificacion
    if existente:
        ejecutar_comando(
            """
            UPDATE dbo.Calificacion
            SET PuntuacionObtenida = ?, Comentarios = ?
            WHERE IdActividad = ? AND IdMatricula = ?
            """,
            (float(puntuacion_obtenida), comentarios_limpios, int(id_actividad), int(id_matricula)),
        )
        return existente[0]["IdCalificacion"]

    # Inserta una nueva calificacion si aun no estaba registrada
    return ejecutar_comando(
        """
        INSERT INTO dbo.Calificacion
            (IdActividad, IdMatricula, PuntuacionObtenida, Comentarios)
        OUTPUT INSERTED.IdCalificacion
        VALUES (?, ?, ?, ?)
        """,
        (int(id_actividad), int(id_matricula), float(puntuacion_obtenida), comentarios_limpios),
        return_identity=True,
    )


# --- CONSULTAS PARA ESTUDIANTE ---

def listar_cursos_estudiante(id_estudiante):
    """Devuelve los cursos en los que esta matriculado el estudiante."""
    # Une matriculas y cursos para listar las materias asignadas al estudiante
    return ejecutar_consulta(
        """
        SELECT
            m.IdMatricula,
            c.IdCurso,
            c.CodigoMateria,
            c.NombreMateria,
            c.Seccion
        FROM dbo.Matricula m
        INNER JOIN dbo.Curso c ON m.IdCurso = c.IdCurso
        WHERE m.IdEstudiante = ?
        ORDER BY c.CodigoMateria, c.Seccion
        """,
        (int(id_estudiante),),
    )


def listar_actividades_y_notas_estudiante(id_estudiante):
    """Consulta las actividades de los cursos matriculados junto con su calificacion si existe."""
    # Usa LEFT JOIN en calificaciones para mostrar actividades aun sin calificar
    return ejecutar_consulta(
        """
        SELECT
            a.IdActividad,
            a.IdCurso,
            c.CodigoMateria,
            c.NombreMateria,
            c.Seccion,
            a.Titulo,
            a.Descripcion,
            a.FechaEntrega,
            a.ValorActividad,
            cal.PuntuacionObtenida,
            cal.Comentarios
        FROM dbo.Matricula m
        INNER JOIN dbo.Curso c ON m.IdCurso = c.IdCurso
        INNER JOIN dbo.ActividadAcademica a ON a.IdCurso = c.IdCurso
        LEFT JOIN dbo.Calificacion cal
            ON cal.IdActividad = a.IdActividad AND cal.IdMatricula = m.IdMatricula
        WHERE m.IdEstudiante = ?
        ORDER BY a.FechaEntrega ASC, a.IdActividad DESC
        """,
        (int(id_estudiante),),
    )