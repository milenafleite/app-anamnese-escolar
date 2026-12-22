from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date
from app.models import db, Aluno, Atendimento, TIPOS_ATENDIMENTO

bp = Blueprint("atendimento", __name__, url_prefix="/atendimentos")


@bp.route("/aluno/<int:aluno_id>/novo", methods=["GET", "POST"])
@login_required
def novo(aluno_id):
    aluno = Aluno.query.get_or_404(aluno_id)
    if request.method == "POST":
        at = Atendimento(
            aluno_id         = aluno_id,
            usuario_id       = current_user.id,
            data_atendimento = request.form.get("data_atendimento", date.today().isoformat()),
            tipo             = request.form.get("tipo", "Geral"),
            profissional     = request.form.get("profissional", current_user.nome),
            anotacoes        = request.form.get("anotacoes", ""),
            realizado        = request.form.get("realizado", "1") == "1",
        )
        db.session.add(at)
        db.session.commit()
        flash("Atendimento registrado com sucesso.", "success")
        return redirect(url_for("alunos.perfil", aluno_id=aluno_id))
    return render_template("atendimento/form.html",
                           aluno=aluno, tipos=TIPOS_ATENDIMENTO)


@bp.route("/<int:at_id>/editar", methods=["GET", "POST"])
@login_required
def editar(at_id):
    at = Atendimento.query.get_or_404(at_id)
    # Só o próprio profissional ou coordenação pode editar
    if at.usuario_id != current_user.id and not current_user.is_coordenacao:
        flash("Sem permissão para editar este atendimento.", "danger")
        return redirect(url_for("alunos.perfil", aluno_id=at.aluno_id))
    if request.method == "POST":
        at.data_atendimento = request.form.get("data_atendimento")
        at.tipo             = request.form.get("tipo", "Geral")
        at.profissional     = request.form.get("profissional")
        at.anotacoes        = request.form.get("anotacoes", "")
        at.realizado        = request.form.get("realizado", "1") == "1"
        db.session.commit()
        flash("Atendimento atualizado.", "success")
        return redirect(url_for("alunos.perfil", aluno_id=at.aluno_id))
    return render_template("atendimento/form.html",
                           aluno=at.aluno, at=at, tipos=TIPOS_ATENDIMENTO)


@bp.route("/<int:at_id>/excluir", methods=["POST"])
@login_required
def excluir(at_id):
    at = Atendimento.query.get_or_404(at_id)
    if at.usuario_id != current_user.id and not current_user.is_coordenacao:
        flash("Sem permissão.", "danger")
        return redirect(url_for("dashboard.index"))
    aluno_id = at.aluno_id
    try:
        # Zera FK em agendamentos vinculados via SQL direto
        db.session.execute(
            db.text("UPDATE agendamentos SET atendimento_id = NULL WHERE atendimento_id = :id"),
            {"id": at_id}
        )
        db.session.flush()
        db.session.delete(at)
        db.session.commit()
        flash("Atendimento excluído.", "success")
    except Exception as e:
        db.session.rollback()
        flash(f"Erro ao excluir: {str(e)}", "danger")
    return redirect(url_for("alunos.perfil", aluno_id=aluno_id))


@bp.route("/")
@login_required
def lista():
    from app.models import Usuario
    # Busca todos os atendimentos
    query = Atendimento.query
    if not current_user.is_coordenacao:
        query = query.filter_by(usuario_id=current_user.id)

    # Filtros
    prof_id  = request.args.get("prof_id", type=int)
    tipo     = request.args.get("tipo", "")
    data_ini = request.args.get("data_ini", "")
    data_fim = request.args.get("data_fim", "")

    if prof_id:
        query = query.filter_by(usuario_id=prof_id)
    if tipo:
        query = query.filter_by(tipo=tipo)
    if data_ini:
        query = query.filter(Atendimento.data_atendimento >= data_ini)
    if data_fim:
        query = query.filter(Atendimento.data_atendimento <= data_fim)

    atendimentos = query.order_by(Atendimento.data_atendimento.desc()).all()

    # Agrupa por profissional para as abas
    por_profissional = {}
    for at in atendimentos:
        nome = at.profissional or "Sem profissional"
        por_profissional.setdefault(nome, []).append(at)

    # Lista de profissionais para o filtro (só coordenação/admin vê todos)
    if current_user.is_coordenacao:
        profissionais = Usuario.query.filter_by(ativo=True).order_by(Usuario.nome).all()
    else:
        profissionais = []

    return render_template("atendimento/lista.html",
                           atendimentos=atendimentos,
                           por_profissional=por_profissional,
                           profissionais=profissionais,
                           tipos=TIPOS_ATENDIMENTO,
                           prof_id=prof_id,
                           tipo=tipo,
                           data_ini=data_ini,
                           data_fim=data_fim)
