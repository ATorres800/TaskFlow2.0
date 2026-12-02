# Utilidades de decoracion, helpers de sesion/rutas de Flask y servicios de autenticacion y admin
from functools import wraps
from flask import flash, redirect, render_template, request, session, url_for
from App import app
from Servicios.Autenticacion import autenticar_usuario, registrar_usuario
from werkzeug.security import generate_password_hash
from Servicios.Admin import (
    alternar_estado_usuario,
    asignar_profesor_curso,
    crear_curso,
    crear_usuario_admin,
    listar_cursos_admin,
    listar_estudiantes,
    listar_matriculas_admin,
    listar_profesores,
    listar_usuarios,
    matricular_estudiante,
    obtener_metricas_sistema,
    editar_usuario_admin
)

# Mapea cada rol a su vista principal correspondiente
RUTA_POR_ROL = {
    "Estudiante": "panel_estudiante",
    "Profesor": "panel_profesor",
    "Administrador": "panel_admin",
}


def rol_requerido(*roles_permitidos):
    """Restringe el acceso a una ruta segun la sesion y el rol del usuario."""
    roles_norm = {r.strip().lower() for r in roles_permitidos}

    def decorador(f):
        @wraps(f)
        def envoltura(*args, **kwargs):
            # Redirige al login si no existe una sesion activa
            if not session.get("IdUsuario") and not session.get("usuario"):
                return redirect(url_for("login"))

            # Verifica que el rol actual este autorizado para la ruta
            rol_actual = (session.get("Rol") or session.get("rol") or "").strip().lower()
            if rol_actual not in roles_norm:
                flash("No tienes permiso para acceder a esta vista.", "error")
                if rol_actual == "estudiante":
                    return redirect(url_for("panel_estudiante"))
                if rol_actual == "profesor":
                    return redirect(url_for("panel_profesor"))
                return redirect(url_for("login"))

            return f(*args, **kwargs)
        return envoltura
    return decorador


@app.route("/")
def inicio():
    """Envia al usuario autenticado a su panel o al login si no ha iniciado sesion."""
    if "IdUsuario" in session:
        destino = RUTA_POR_ROL.get(session.get("Rol"), "login")
        return redirect(url_for(destino))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    """Muestra el formulario de acceso y autentica las credenciales del usuario."""
    if request.method == "POST":
        nombre = request.form.get("usuario", "")
        contrasena = request.form.get("password", "")

        try:
            usuario = autenticar_usuario(nombre, contrasena)
        except PermissionError as err:
            flash(str(err), "error")
            return render_template("Login.html")

        if not usuario:
            flash("Usuario o contrasena invalidos.", "error")
            return render_template("Login.html")

        # Guarda los datos basicos de identidad y rol en la sesion
        session["IdUsuario"] = usuario["IdUsuario"]
        session["Nombre"] = usuario["Nombre"]
        session["Rol"] = usuario["Rol"]

        destino = RUTA_POR_ROL.get(usuario["Rol"], "login")
        return redirect(url_for(destino))

    return render_template("Login.html")


@app.route("/registro", methods=["GET", "POST"])
def registro():
    """Registra una nueva cuenta de usuario y redirige al inicio de sesion."""
    if request.method == "POST":
        nombre = request.form.get("usuario", "")
        contrasena = request.form.get("password", "")
        rol = request.form.get("rol", "Estudiante")

        try:
            registrar_usuario(nombre, contrasena, rol)
            flash("Cuenta creada correctamente. Ya puedes iniciar sesion.", "success")
            return redirect(url_for("login"))
        except ValueError as err:
            flash(str(err), "error")

    return render_template("Registro.html")


@app.route("/logout")
def logout():
    """Limpia la sesion actual y regresa a la pantalla de login."""
    session.clear()
    return redirect(url_for("login"))


# Importa los servicios de tareas personales del estudiante
try:
    from Taskflow.Servicios.TareasPersonales import (
        actualizar_tarea,
        crear_tarea,
        eliminar_cuenta_estudiante,
        eliminar_tarea,
        listar_tareas,
    )
except ModuleNotFoundError:
    from Servicios.TareasPersonales import (
        actualizar_tarea,
        crear_tarea,
        eliminar_cuenta_estudiante,
        eliminar_tarea,
        listar_tareas,
    )


def _obtener_id_estudiante():
    """Obtiene el identificador del estudiante desde la sesion activa."""
    return session.get("IdEstudiante") or session.get("IdUsuario")

# Importa los servicios academicos para vistas de estudiante y profesor
try:
    from Taskflow.Servicios.ServiciosAcademicos import (
        crear_actividad,
        guardar_calificacion,
        listar_actividades_curso,
        listar_actividades_y_notas_estudiante,
        listar_cursos_estudiante,
        listar_cursos_profesor,
        listar_estudiantes_curso,
    )
except ModuleNotFoundError:
    from Servicios.ServiciosAcademicos import (
        crear_actividad,
        guardar_calificacion,
        listar_actividades_curso,
        listar_actividades_y_notas_estudiante,
        listar_cursos_estudiante,
        listar_cursos_profesor,
        listar_estudiantes_curso,
    )


@app.route("/estudiante")
@rol_requerido("Estudiante")
def panel_estudiante():
    """Renderiza el panel del estudiante con tareas filtradas, cursos y actividades."""
    id_estudiante = _obtener_id_estudiante()
    estado = request.args.get("filtro_estado", "")
    prioridad = request.args.get("filtro_prioridad", "")

    tareas = listar_tareas(
        id_estudiante,
        estado=estado,
        prioridad=prioridad,
    )
    cursos_matriculados = listar_cursos_estudiante(id_estudiante)
    actividades_academicas = listar_actividades_y_notas_estudiante(id_estudiante)

    return render_template(
        "Estudiante.html",
        lista_tareas=tareas,
        cursos_matriculados=cursos_matriculados,
        actividades_academicas=actividades_academicas,
        filtro_estado=estado,
        filtro_prioridad=prioridad,
    )


@app.route("/estudiante/tareas/crear", methods=["POST"])
@rol_requerido("Estudiante")
def crear_tarea_estudiante():
    """Procesa la creacion de una nueva tarea personal del estudiante."""
    try:
        crear_tarea(
            id_estudiante=_obtener_id_estudiante(),
            titulo=request.form.get("titulo", ""),
            descripcion=request.form.get("descripcion", ""),
            prioridad=request.form.get("prioridad", "Media"),
            fecha_vencimiento=request.form.get("fecha", ""),
        )
        flash("Tarea creada correctamente.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("panel_estudiante"))


@app.route("/estudiante/tareas/<int:id_tarea>/editar", methods=["POST"])
@rol_requerido("Estudiante")
def editar_tarea_estudiante(id_tarea):
    """Actualiza los datos o el estado de una tarea personal existente."""
    try:
        actualizada = actualizar_tarea(
            id_tarea_personal=id_tarea,
            id_estudiante=_obtener_id_estudiante(),
            titulo=request.form.get("titulo", ""),
            descripcion=request.form.get("descripcion", ""),
            prioridad=request.form.get("prioridad", "Media"),
            estado=request.form.get("estado", "Pendiente"),
            fecha_vencimiento=request.form.get("fecha", ""),
        )
        if actualizada:
            flash("Tarea actualizada.", "success")
        else:
            flash("No se encontro la tarea.", "error")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("panel_estudiante"))


@app.route("/estudiante/tareas/<int:id_tarea>/eliminar", methods=["POST"])
@rol_requerido("Estudiante")
def eliminar_tarea_estudiante(id_tarea):
    """Elimina una tarea personal perteneciente al estudiante."""
    if eliminar_tarea(id_tarea, _obtener_id_estudiante()):
        flash("Tarea eliminada.", "success")
    else:
        flash("No se pudo eliminar la tarea.", "error")
    return redirect(url_for("panel_estudiante"))


@app.route("/cuenta/eliminar", methods=["POST"])
@rol_requerido("Administrador")
def eliminar_cuenta():
    """Elimina las tareas personales y el registro del usuario indicado."""
    if eliminar_cuenta_estudiante(_obtener_id_estudiante()):
        session.clear()
        flash("Tu cuenta ha sido eliminada.", "success")
        return redirect(url_for("registro"))
    flash("No se pudo eliminar la cuenta.", "error")
    return redirect(url_for("panel_estudiante"))

# Reimporta los servicios academicos usados por las rutas del profesor
try:
    from Taskflow.Servicios.ServiciosAcademicos import (
        crear_actividad,
        guardar_calificacion,
        listar_actividades_curso,
        listar_cursos_profesor,
        listar_estudiantes_curso,
    )
except ModuleNotFoundError:
    from Servicios.ServiciosAcademicos import (
        crear_actividad,
        guardar_calificacion,
        listar_actividades_curso,
        listar_cursos_profesor,
        listar_estudiantes_curso,
    )


def _obtener_id_profesor():
    """Obtiene el identificador del profesor desde la sesion activa."""
    return session.get("IdProfesor") or session.get("IdUsuario")


@app.route("/profesor")
@rol_requerido("Profesor")
def panel_profesor():
    """Muestra los cursos del profesor y los estudiantes/actividades del curso activo."""
    id_profesor = _obtener_id_profesor()
    cursos = listar_cursos_profesor(id_profesor)

    # Selecciona el curso solicitado por query string o el primero disponible
    curso_param = request.args.get("id_curso", type=int)
    curso_seleccionado = None
    if cursos:
        curso_seleccionado = next(
            (c for c in cursos if c["IdCurso"] == curso_param),
            cursos[0],
        )

    estudiantes = []
    actividades = []
    if curso_seleccionado:
        id_curso_actual = curso_seleccionado["IdCurso"]
        estudiantes = listar_estudiantes_curso(id_curso_actual, id_profesor)
        actividades = listar_actividades_curso(id_curso_actual)

    return render_template(
        "Profesor.html",
        cursos=cursos,
        curso_seleccionado=curso_seleccionado,
        estudiantes=estudiantes,
        actividades=actividades,
    )


@app.route("/profesor/actividades/crear", methods=["POST"])
@rol_requerido("Profesor")
def crear_actividad_profesor():
    """Crea una nueva actividad en un curso asignado al profesor."""
    id_curso = request.form.get("id_curso", type=int)
    try:
        crear_actividad(
            id_curso=id_curso,
            id_profesor=_obtener_id_profesor(),
            titulo=request.form.get("titulo", ""),
            descripcion=request.form.get("descripcion", ""),
            fecha_entrega=request.form.get("fecha_entrega", ""),
            valor_actividad=request.form.get("valor_actividad", 100),
        )
        flash("Actividad academica creada correctamente.", "success")
    except (ValueError, PermissionError) as err:
        flash(str(err), "error")
    return redirect(url_for("panel_profesor", id_curso=id_curso))


@app.route("/profesor/calificaciones/guardar", methods=["POST"])
@rol_requerido("Profesor")
def guardar_calificacion_profesor():
    """Registra o actualiza la calificacion de un estudiante en una actividad."""
    id_curso = request.form.get("id_curso", type=int)
    id_actividad = request.form.get("id_actividad", type=int)
    id_matricula = request.form.get("id_matricula", type=int)
    puntuacion_raw = request.form.get("puntuacion_obtenida", "").strip()
    comentarios = request.form.get("comentarios", "")

    if not id_actividad or not id_matricula:
        flash("Debes seleccionar una actividad y un estudiante.", "error")
        return redirect(url_for("panel_profesor", id_curso=id_curso))

    try:
        puntuacion = float(puntuacion_raw)
        guardar_calificacion(
            id_actividad=id_actividad,
            id_matricula=id_matricula,
            puntuacion_obtenida=puntuacion,
            comentarios=comentarios,
        )
        flash("Calificacion guardada correctamente.", "success")
    except ValueError:
        flash("La puntuacion debe ser un numero valido.", "error")

    return redirect(url_for("panel_profesor", id_curso=id_curso))


@app.route("/admin")
@rol_requerido("administrador")
def panel_admin():
    """Carga y renderiza el panel administrativo con cursos, matriculas, usuarios y metricas."""
    return render_template(
        "Admin.html",
        cursos=listar_cursos_admin(),
        profesores=listar_profesores(),
        estudiantes=listar_estudiantes(),
        matriculas=listar_matriculas_admin(),
        usuarios=listar_usuarios(),
        metricas=obtener_metricas_sistema(),
    )


@app.route("/admin/cursos/crear", methods=["POST"])
@rol_requerido("administrador")
def crear_curso_admin():
    """Procesa la creacion de un nuevo curso desde el panel de administracion."""
    try:
        crear_curso(
            codigo_materia=request.form.get("codigo_materia", ""),
            nombre_materia=request.form.get("nombre_materia", ""),
            seccion=request.form.get("seccion", ""),
            id_profesor=request.form.get("id_profesor", ""),
        )
        flash("Curso creado correctamente.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("panel_admin"))


@app.route("/admin/cursos/asignar-profesor", methods=["POST"])
@rol_requerido("administrador")
def asignar_profesor_admin():
    """Asigna o actualiza el profesor de un curso existente."""
    try:
        asignar_profesor_curso(
            id_curso=request.form.get("id_curso", ""),
            id_profesor=request.form.get("id_profesor", ""),
        )
        flash("Profesor asignado al curso correctamente.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("panel_admin"))


@app.route("/admin/matriculas/crear", methods=["POST"])
@rol_requerido("administrador")
def matricular_estudiante_admin():
    """Matricula a un estudiante en un curso seleccionado."""
    try:
        matricular_estudiante(
            id_estudiante=request.form.get("id_estudiante", ""),
            id_curso=request.form.get("id_curso", ""),
        )
        flash("Estudiante matriculado correctamente.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("panel_admin"))


@app.route("/admin/usuarios/<int:id_usuario>/estado", methods=["POST"])
@rol_requerido("administrador")
def cambiar_estado_usuario_admin(id_usuario):
    """Activa o desactiva la cuenta de un usuario."""
    try:
        alternar_estado_usuario(id_usuario)
        flash("Estado del usuario actualizado.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("panel_admin"))

@app.route("/admin/usuarios/crear", methods=["POST"])
@rol_requerido("administrador")
def crear_usuario_admin_route():
    """Crea un nuevo usuario desde el panel de administracion."""
    try:
        crear_usuario_admin(
            nombre=request.form.get("nombre", ""),
            contrasena=request.form.get("contrasena", ""),
            rol=(request.form.get("rol", "") or "").strip().upper(),
            activo=request.form.get("activo", "1"),
        )
        flash("Usuario creado correctamente.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("panel_admin"))


@app.route("/admin/usuarios/<int:id_usuario>/editar", methods=["POST"])
@rol_requerido("administrador")
def editar_usuario_admin_route(id_usuario):
    """Actualiza los datos de un usuario existente desde el panel de administracion."""
    try:
        editar_usuario_admin(
            id_usuario=id_usuario,
            nombre=request.form.get("nombre", ""),
            rol=request.form.get("rol", ""),
            activo=request.form.get("activo", "1"),
            contrasena=request.form.get("contrasena", ""),
        )
        flash("Usuario actualizado correctamente.", "success")
    except ValueError as err:
        flash(str(err), "error")
    return redirect(url_for("panel_admin"))