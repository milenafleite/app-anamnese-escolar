from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.models import db, Aluno, Turma

bp = Blueprint("alunos", __name__, url_prefix="/alunos")


@bp.route("/")
@login_required
def lista():
    turma_id = request.args.get("turma_id", type=int)
    busca    = request.args.get("q", "").strip()

    query = Aluno.query.filter_by(ativo=True)
    if turma_id:
        query = query.filter_by(turma_id=turma_id)
    if busca:
        query = query.filter(Aluno.nome.ilike(f"%{busca}%"))

    alunos  = query.order_by(Aluno.nome).all()
    turmas  = Turma.query.order_by(Turma.nome).all()
    return render_template("alunos/lista.html",
                           alunos=alunos, turmas=turmas,
                           turma_id=turma_id, busca=busca)


@bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo():
    turmas = Turma.query.order_by(Turma.nome).all()
    if request.method == "POST":
        aluno = Aluno(
            nome                 = request.form["nome"].strip(),
            turma_id             = int(request.form["turma_id"]),
            data_nascimento      = request.form.get("data_nascimento", ""),
            responsavel_nome     = request.form.get("responsavel_nome", ""),
            responsavel_telefone = request.form.get("responsavel_telefone", ""),
            responsavel_email    = request.form.get("responsavel_email", ""),
            observacoes          = request.form.get("observacoes", ""),
        )
        db.session.add(aluno)
        db.session.commit()
        flash(f"Aluno '{aluno.nome}' cadastrado com sucesso.", "success")
        return redirect(url_for("alunos.lista"))
    return render_template("alunos/form.html", aluno=None, turmas=turmas)


@bp.route("/<int:aluno_id>/editar", methods=["GET", "POST"])
@login_required
def editar(aluno_id):
    aluno  = Aluno.query.get_or_404(aluno_id)
    turmas = Turma.query.order_by(Turma.nome).all()
    if request.method == "POST":
        aluno.nome                 = request.form["nome"].strip()
        aluno.turma_id             = int(request.form["turma_id"])
        aluno.data_nascimento      = request.form.get("data_nascimento", "")
        aluno.responsavel_nome     = request.form.get("responsavel_nome", "")
        aluno.responsavel_telefone = request.form.get("responsavel_telefone", "")
        aluno.responsavel_email    = request.form.get("responsavel_email", "")
        aluno.observacoes          = request.form.get("observacoes", "")
        db.session.commit()
        flash("Aluno atualizado com sucesso.", "success")
        return redirect(url_for("alunos.lista"))
    return render_template("alunos/form.html", aluno=aluno, turmas=turmas)


@bp.route("/<int:aluno_id>/excluir", methods=["POST"])
@login_required
def excluir(aluno_id):
    if not current_user.is_coordenacao:
        abort(403)
    aluno = Aluno.query.get_or_404(aluno_id)
    aluno.ativo = False          # soft delete
    db.session.commit()
    flash(f"Aluno '{aluno.nome}' removido.", "success")
    return redirect(url_for("alunos.lista"))


@bp.route("/<int:aluno_id>")
@login_required
def perfil(aluno_id):
    aluno       = Aluno.query.get_or_404(aluno_id)
    anamneses    = aluno.anamneses.order_by(None).all()
    atendimentos = aluno.atendimentos.order_by(None).all()
    agendamentos = aluno.agendamentos.order_by(None).all()
    return render_template("alunos/perfil.html",
                           aluno=aluno,
                           anamneses=anamneses,
                           atendimentos=atendimentos,
                           agendamentos=agendamentos)
