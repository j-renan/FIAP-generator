import json
import time

from flask import abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from wtforms.fields.choices import SelectChoice
from werkzeug.exceptions import RequestEntityTooLarge

from . import bp
from .forms import StudentForm, StudentImportForm
from .import_service import StudentImportError, parse_student_file, validate_student_rows
from ..extensions import db
from ..models import ClassGroup, Course, Student, StudentImportBatch
from ..services import cleanup_expired_previews


IMPORT_PREVIEW_TTL_SECONDS = 30 * 60


def _set_class_choices(form):
    classes = db.session.scalars(
        select(ClassGroup)
        .join(ClassGroup.course)
        .where(Course.owner_id == current_user.id)
        .order_by(desc(ClassGroup.year), ClassGroup.name)
    ).all()
    form.class_id.choices = [SelectChoice("0", "Selecione uma turma")] + [
        SelectChoice(
            str(class_group.id),
            f"{class_group.year} — {class_group.name}",
        )
        for class_group in classes
    ]
    return classes


def _get_owned_class(class_id):
    class_group = db.session.scalar(
        select(ClassGroup)
        .join(ClassGroup.course)
        .where(
            ClassGroup.id == class_id,
            Course.owner_id == current_user.id,
        )
    )
    if class_group is None:
        abort(404)
    return class_group


def _get_owned_student(student_id):
    student = db.session.scalar(
        select(Student)
        .join(Student.class_group)
        .join(ClassGroup.course)
        .where(
            Student.id == student_id,
            Course.owner_id == current_user.id,
        )
    )
    if student is None:
        abort(404)
    return student


def _student_rows(students):
    return [
        {
            "id": student.id,
            "values": (
                student.name,
                str(student.class_group.year),
                student.class_group.name,
            ),
        }
        for student in students
    ]


def _render_students(form, edit_id=None, selected_year=None, selected_class_id=None):
    classes = db.session.scalars(
        select(ClassGroup)
        .join(ClassGroup.course)
        .where(Course.owner_id == current_user.id)
        .order_by(desc(ClassGroup.year), ClassGroup.name)
    ).all()
    years = sorted({class_group.year for class_group in classes}, reverse=True)
    filter_classes = [
        class_group for class_group in classes
        if selected_year is None or class_group.year == selected_year
    ]
    students = []
    if selected_year is not None and selected_class_id is not None:
        students = db.session.scalars(
            select(Student)
            .join(Student.class_group)
            .join(ClassGroup.course)
            .where(
                Student.class_id == selected_class_id,
                ClassGroup.year == selected_year,
                Course.owner_id == current_user.id,
            )
            .order_by(Student.name)
        ).all()
    return render_template(
        "students/list.html",
        form=form,
        classes=classes,
        records=students,
        rows=_student_rows(students),
        edit_id=edit_id,
        years=years,
        filter_classes=filter_classes,
        selected_year=selected_year,
        selected_class_id=selected_class_id,
    )


def _student_name_exists(name, class_id, excluding_id=None):
    statement = select(Student.id, Student.name).where(Student.class_id == class_id)
    if excluding_id is not None:
        statement = statement.where(Student.id != excluding_id)
    return any(
        existing_name.casefold() == name.casefold()
        for _, existing_name in db.session.execute(statement)
    )


def _get_owned_batch(batch_id):
    batch = db.session.scalar(
        select(StudentImportBatch).where(
            StudentImportBatch.id == batch_id,
            StudentImportBatch.user_id == current_user.id,
        )
    )
    if batch is None:
        abort(404)
    return batch


def _existing_names(class_id):
    return db.session.scalars(
        select(Student.name).where(Student.class_id == class_id)
    ).all()


def _load_batch_rows(batch):
    return json.loads(batch.rows_json)


def _update_batch_validation(batch, rows):
    batch.rows_json = json.dumps(rows, ensure_ascii=False)
    batch.has_errors = any(row["error"] for row in rows)


@bp.app_errorhandler(RequestEntityTooLarge)
def file_too_large(error):
    return render_template("students/upload_error.html"), 413


@bp.route("/", methods=["GET", "POST"])
@login_required
def list_students():
    form = StudentForm()
    classes = _set_class_choices(form)
    selected_year = request.args.get("year", type=int)
    selected_class_id = request.args.get("class_id", type=int)
    class_by_id = {class_group.id: class_group for class_group in classes}
    if selected_class_id is not None:
        class_group = class_by_id.get(selected_class_id)
        if class_group is None:
            abort(404)
        if selected_year is None:
            selected_year = class_group.year

    if form.validate_on_submit():
        if _student_name_exists(form.name.data, form.class_id.data):
            flash("Este aluno já está cadastrado na turma selecionada.", "error")
        else:
            _get_owned_class(form.class_id.data)
            student = Student(name=form.name.data, class_id=form.class_id.data)
            db.session.add(student)
            try:
                db.session.commit()
                flash("Aluno cadastrado com sucesso.", "success")
                class_group = db.session.get(ClassGroup, form.class_id.data)
                return redirect(
                    url_for(
                        "students.list_students",
                        year=class_group.year,
                        class_id=class_group.id,
                    )
                )
            except IntegrityError:
                db.session.rollback()
                flash("Este aluno já está cadastrado na turma selecionada.", "error")

    return _render_students(
        form,
        selected_year=selected_year,
        selected_class_id=selected_class_id,
    )


@bp.route("/<int:record_id>/editar", methods=["GET", "POST"])
@login_required
def edit_student(record_id):
    student = _get_owned_student(record_id)
    form = StudentForm(obj=student)
    _set_class_choices(form)
    if form.validate_on_submit():
        if _student_name_exists(
            form.name.data, form.class_id.data, excluding_id=student.id
        ):
            flash("Este aluno já está cadastrado na turma selecionada.", "error")
        else:
            student.name = form.name.data
            student.class_id = form.class_id.data
            try:
                db.session.commit()
                flash("Aluno atualizado com sucesso.", "success")
                class_group = db.session.get(ClassGroup, form.class_id.data)
                return redirect(
                    url_for(
                        "students.list_students",
                        year=class_group.year,
                        class_id=class_group.id,
                    )
                )
            except IntegrityError:
                db.session.rollback()
                flash("Este aluno já está cadastrado na turma selecionada.", "error")

    return _render_students(
        form,
        edit_id=student.id,
        selected_year=student.class_group.year,
        selected_class_id=student.class_id,
    )


@bp.post("/<int:record_id>/excluir")
@login_required
def delete_student(record_id):
    student = _get_owned_student(record_id)
    class_id = student.class_id
    if student.evaluation_sheets:
        flash("O aluno possui fichas de avaliação e não pode ser excluído.", "error")
    else:
        db.session.delete(student)
        try:
            db.session.commit()
            flash("Aluno excluído.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("Não foi possível excluir o aluno porque existem registros vinculados.", "error")
    class_group = db.session.get(ClassGroup, class_id)
    return redirect(
        url_for(
            "students.list_students",
            year=class_group.year,
            class_id=class_id,
        )
    )


@bp.route("/importar", methods=["GET", "POST"])
@login_required
def import_students():
    cleanup_expired_previews()
    form = StudentImportForm()
    classes = _set_class_choices(form)
    if form.validate_on_submit():
        try:
            _get_owned_class(form.class_id.data)
            rows = parse_student_file(form.file.data)
        except StudentImportError as error:
            flash(str(error), "error")
            return render_template("students/import.html", form=form, classes=classes)

        rows = validate_student_rows(rows, _existing_names(form.class_id.data))
        batch = StudentImportBatch(
            user_id=current_user.id,
            class_id=form.class_id.data,
            rows_json=json.dumps(rows, ensure_ascii=False),
            has_errors=any(row["error"] for row in rows),
            expires_at=int(time.time()) + IMPORT_PREVIEW_TTL_SECONDS,
        )
        db.session.add(batch)
        db.session.commit()
        return redirect(url_for("students.preview_import", batch_id=batch.id))

    return render_template("students/import.html", form=form, classes=classes)


@bp.get("/importar/<string:batch_id>")
@login_required
def preview_import(batch_id):
    cleanup_expired_previews()
    batch = _get_owned_batch(batch_id)
    _get_owned_class(batch.class_id)
    rows = _load_batch_rows(batch)
    return render_template(
        "students/import.html",
        form=None,
        classes=[],
        batch=batch,
        rows=rows,
    )


@bp.post("/importar/<string:batch_id>/confirmar")
@login_required
def confirm_import(batch_id):
    cleanup_expired_previews()
    batch = _get_owned_batch(batch_id)
    _get_owned_class(batch.class_id)
    rows = _load_batch_rows(batch)

    if batch.has_errors:
        flash("Corrija os erros da planilha antes de confirmar a importação.", "error")
        return redirect(url_for("students.preview_import", batch_id=batch.id))

    rows = validate_student_rows(rows, _existing_names(batch.class_id))
    _update_batch_validation(batch, rows)
    if batch.has_errors:
        db.session.commit()
        flash("Os dados mudaram desde a prévia. Revise os erros antes de importar.", "error")
        return redirect(url_for("students.preview_import", batch_id=batch.id))

    students = [
        Student(name=row["name"], class_id=batch.class_id)
        for row in rows
    ]
    class_group = batch.class_group
    class_id = batch.class_id
    year = class_group.year
    db.session.add_all(students)
    db.session.delete(batch)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        flash(
            "Não foi possível importar. Os dados podem ter sido alterados desde a prévia; valide a planilha novamente.",
            "error",
        )
        return redirect(url_for("students.import_students"))

    flash(f"{len(students)} alunos importados com sucesso.", "success")
    return redirect(
        url_for("students.list_students", year=year, class_id=class_id)
    )


@bp.post("/importar/<string:batch_id>/descartar")
@login_required
def cancel_import(batch_id):
    cleanup_expired_previews()
    batch = _get_owned_batch(batch_id)
    db.session.delete(batch)
    db.session.commit()
    flash("Pré-visualização descartada.", "info")
    return redirect(url_for("students.import_students"))
