from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from app.models import Usuario

bp = Blueprint("auth", __name__, url_prefix="/auth")


@bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard.index"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        senha = request.form.get("senha", "")
        lembrar = bool(request.form.get("lembrar"))

        usuario = Usuario.query.filter_by(email=email, ativo=True).first()

        if usuario and usuario.check_senha(senha):
            login_user(usuario, remember=lembrar)
            next_page = request.args.get("next")
            flash(f"Bem-vindo, {usuario.nome}!", "success")
            return redirect(next_page or url_for("dashboard.index"))
        else:
            flash("E-mail ou senha incorretos.", "danger")

    return render_template("auth/login.html")


@bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Você saiu do sistema.", "info")
    return redirect(url_for("auth.login"))


@bp.route("/minha-conta", methods=["GET", "POST"])
@login_required
def minha_conta():
    from app.models import db
    if request.method == "POST":
        nome          = request.form.get("nome", "").strip()
        senha_atual   = request.form.get("senha_atual", "")
        nova_senha    = request.form.get("nova_senha", "")
        conf_senha    = request.form.get("conf_senha", "")

        if nome:
            current_user.nome = nome

        if senha_atual:
            if not current_user.check_senha(senha_atual):
                flash("Senha atual incorreta.", "danger")
                return redirect(url_for("auth.minha_conta"))
            if nova_senha != conf_senha:
                flash("As senhas não coincidem.", "danger")
                return redirect(url_for("auth.minha_conta"))
            if len(nova_senha) < 6:
                flash("A nova senha deve ter ao menos 6 caracteres.", "danger")
                return redirect(url_for("auth.minha_conta"))
            current_user.set_senha(nova_senha)

        db.session.commit()
        flash("Dados atualizados com sucesso.", "success")
        return redirect(url_for("auth.minha_conta"))

    return render_template("auth/minha_conta.html")
