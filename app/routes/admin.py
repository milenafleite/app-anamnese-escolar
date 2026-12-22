from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.models import db, Usuario, PAPEIS, PAPEL_ADMIN

bp = Blueprint("admin", __name__, url_prefix="/admin")


def _requer_admin():
    if not current_user.is_admin:
        abort(403)


@bp.route("/usuarios")
@login_required
def usuarios():
    _requer_admin()
    lista = Usuario.query.order_by(Usuario.nome).all()
    return render_template("admin/usuarios.html", usuarios=lista, papeis=PAPEIS)


@bp.route("/usuarios/novo", methods=["GET", "POST"])
@login_required
def novo_usuario():
    _requer_admin()
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        if Usuario.query.filter_by(email=email).first():
            flash("Já existe um usuário com este e-mail.", "danger")
            return redirect(url_for("admin.novo_usuario"))

        u = Usuario(
            nome  = request.form["nome"].strip(),
            email = email,
            papel = request.form["papel"],
            ativo = True,
        )
        u.set_senha(request.form["senha"])
        db.session.add(u)
        db.session.commit()
        flash(f"Usuário '{u.nome}' criado com sucesso.", "success")
        return redirect(url_for("admin.usuarios"))

    return render_template("admin/form_usuario.html", usuario=None, papeis=PAPEIS)


@bp.route("/usuarios/<int:uid>/editar", methods=["GET", "POST"])
@login_required
def editar_usuario(uid):
    _requer_admin()
    u = Usuario.query.get_or_404(uid)
    if request.method == "POST":
        u.nome  = request.form["nome"].strip()
        u.papel = request.form["papel"]
        u.ativo = bool(request.form.get("ativo"))
        nova_senha = request.form.get("nova_senha", "").strip()
        if nova_senha:
            u.set_senha(nova_senha)
        db.session.commit()
        flash("Usuário atualizado.", "success")
        return redirect(url_for("admin.usuarios"))
    return render_template("admin/form_usuario.html", usuario=u, papeis=PAPEIS)


@bp.route("/usuarios/<int:uid>/excluir", methods=["POST"])
@login_required
def excluir_usuario(uid):
    _requer_admin()
    u = Usuario.query.get_or_404(uid)
    if u.id == current_user.id:
        flash("Você não pode excluir a si mesmo.", "danger")
        return redirect(url_for("admin.usuarios"))
    u.ativo = False
    db.session.commit()
    flash(f"Usuário '{u.nome}' desativado.", "success")
    return redirect(url_for("admin.usuarios"))
