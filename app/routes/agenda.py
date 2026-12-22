from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from datetime import date, timedelta
from app.models import db, Aluno, Turma, Agendamento, Atendimento, Usuario, TIPOS_ATENDIMENTO, STATUS_AGENDAMENTO

bp = Blueprint("agenda", __name__, url_prefix="/agenda")

HORARIOS = [f"{h:02d}:{m:02d}" for h in range(7, 19) for m in (0, 30)]


def _segunda(d):
    return d - timedelta(days=d.weekday())


@bp.route("/")
@login_required
def index():
    semana_str = request.args.get("semana")
    try:
        inicio = date.fromisoformat(semana_str) if semana_str else _segunda(date.today())
    except ValueError:
        inicio = _segunda(date.today())

    fim  = inicio + timedelta(days=5)
    ant  = (inicio - timedelta(weeks=1)).isoformat()
    prox = (inicio + timedelta(weeks=1)).isoformat()
    prof_filtro = request.args.get("prof_id", type=int)

    query = Agendamento.query.filter(
        Agendamento.data >= inicio.isoformat(),
        Agendamento.data <= fim.isoformat()
    )
    if not current_user.is_coordenacao:
        query = query.filter_by(usuario_id=current_user.id)
    elif prof_filtro:
        query = query.filter_by(usuario_id=prof_filtro)

    agendamentos = query.order_by(Agendamento.data, Agendamento.hora_inicio).all()
    grade = {}
    for ag in agendamentos:
        grade.setdefault((ag.data, ag.hora_inicio), []).append(ag)

    dias = [inicio + timedelta(days=i) for i in range(6)]
    profissionais = Usuario.query.filter_by(ativo=True).order_by(Usuario.nome).all() if current_user.is_coordenacao else []

    return render_template("agenda/index.html",
                           dias=dias, horarios=HORARIOS, grade=grade,
                           semana_ini=inicio, ant=ant, prox=prox,
                           hoje=date.today().isoformat(),
                           profissionais=profissionais,
                           prof_filtro=prof_filtro)


@bp.route("/novo", methods=["GET", "POST"])
@login_required
def novo():
    turmas    = Turma.query.order_by(Turma.nome).all()
    alunos    = Aluno.query.filter_by(ativo=True).order_by(Aluno.nome).all()
    profs     = Usuario.query.filter_by(ativo=True).order_by(Usuario.nome).all() if current_user.is_coordenacao else []
    data_pre  = request.args.get("data", date.today().isoformat())
    hora_pre  = request.args.get("hora", "08:00")
    aluno_pre = request.args.get("aluno_id", type=int)

    if request.method == "POST":
        pid   = int(request.form.get("usuario_id", current_user.id)) if current_user.is_coordenacao else current_user.id
        pobj  = Usuario.query.get(pid)
        pnome = request.form.get("profissional") or (pobj.nome if pobj else current_user.nome)
        ag = Agendamento(
            aluno_id    = int(request.form["aluno_id"]),
            usuario_id  = pid,
            data        = request.form["data"],
            hora_inicio = request.form["hora_inicio"],
            hora_fim    = request.form["hora_fim"],
            tipo        = request.form.get("tipo", "Geral"),
            profissional= pnome,
            observacoes = request.form.get("observacoes", ""),
            status      = "Agendado",
        )
        db.session.add(ag)
        db.session.commit()
        flash("Agendamento criado com sucesso.", "success")
        return redirect(url_for("agenda.index"))

    return render_template("agenda/form.html",
                           ag=None, turmas=turmas, alunos=alunos,
                           profissionais=profs,
                           tipos=TIPOS_ATENDIMENTO, horarios=HORARIOS,
                           data_pre=data_pre, hora_pre=hora_pre,
                           aluno_pre=aluno_pre)


@bp.route("/<int:ag_id>/editar", methods=["GET", "POST"])
@login_required
def editar(ag_id):
    ag    = Agendamento.query.get_or_404(ag_id)
    turmas = Turma.query.order_by(Turma.nome).all()
    alunos = Aluno.query.filter_by(ativo=True).order_by(Aluno.nome).all()

    if request.method == "POST":
        acao = request.form.get("acao", "")

        if acao == "realizar":
            at = Atendimento(
                aluno_id         = ag.aluno_id,
                usuario_id       = current_user.id,
                data_atendimento = ag.data,
                tipo             = ag.tipo,
                profissional     = ag.profissional,
                anotacoes        = "Realizado em " + ag.data + " as " + ag.hora_inicio,
                realizado        = True,
            )
            db.session.add(at)
            db.session.flush()
            ag.status         = "Realizado"
            ag.atendimento_id = at.id
            db.session.commit()
            flash("Marcado como realizado.", "success")
            return redirect(url_for("agenda.index"))

        if acao == "nao_realizar":
            at = Atendimento(
                aluno_id         = ag.aluno_id,
                usuario_id       = current_user.id,
                data_atendimento = ag.data,
                tipo             = ag.tipo,
                profissional     = ag.profissional,
                anotacoes        = "Nao realizado em " + ag.data + " as " + ag.hora_inicio,
                realizado        = False,
            )
            db.session.add(at)
            db.session.flush()
            ag.status         = "Nao Realizado"
            ag.atendimento_id = at.id
            db.session.commit()
            flash("Marcado como nao realizado. Reagende o aluno.", "warning")
            return redirect(url_for("agenda.index"))

        ag.aluno_id    = int(request.form["aluno_id"])
        ag.data        = request.form["data"]
        ag.hora_inicio = request.form["hora_inicio"]
        ag.hora_fim    = request.form["hora_fim"]
        ag.tipo        = request.form.get("tipo", "Geral")
        ag.observacoes = request.form.get("observacoes", "")
        ag.status      = request.form.get("status", ag.status)
        if current_user.is_coordenacao and request.form.get("usuario_id"):
            ag.usuario_id   = int(request.form["usuario_id"])
            prof = Usuario.query.get(ag.usuario_id)
            ag.profissional = request.form.get("profissional") or (prof.nome if prof else ag.profissional)
        else:
            ag.profissional = request.form.get("profissional", ag.profissional)
        db.session.commit()
        flash("Agendamento atualizado.", "success")
        return redirect(url_for("agenda.index"))

    profs = Usuario.query.filter_by(ativo=True).order_by(Usuario.nome).all() if current_user.is_coordenacao else []
    return render_template("agenda/form.html",
                           ag=ag, turmas=turmas, alunos=alunos,
                           profissionais=profs,
                           tipos=TIPOS_ATENDIMENTO, horarios=HORARIOS,
                           status_opcoes=STATUS_AGENDAMENTO,
                           data_pre=ag.data, hora_pre=ag.hora_inicio,
                           aluno_pre=ag.aluno_id)


@bp.route("/<int:ag_id>/excluir", methods=["POST"])
@login_required
def excluir(ag_id):
    ag = Agendamento.query.get_or_404(ag_id)
    try:
        db.session.execute(
            db.text("UPDATE agendamentos SET atendimento_id = NULL WHERE id = :id"),
            {"id": ag_id}
        )
        db.session.flush()
        db.session.delete(ag)
        db.session.commit()
        flash("Agendamento excluido.", "success")
    except Exception as e:
        db.session.rollback()
        flash("Erro ao excluir: " + str(e), "danger")
    return redirect(url_for("agenda.index"))


@bp.route("/<int:ag_id>/nao-realizar", methods=["POST"])
@login_required
def nao_realizar(ag_id):
    ag = Agendamento.query.get_or_404(ag_id)
    at = Atendimento(
        aluno_id         = ag.aluno_id,
        usuario_id       = current_user.id,
        data_atendimento = ag.data,
        tipo             = ag.tipo,
        profissional     = ag.profissional,
        anotacoes        = "Nao realizado em " + ag.data,
        realizado        = False,
    )
    db.session.add(at)
    db.session.flush()
    ag.status         = "Nao Realizado"
    ag.atendimento_id = at.id
    db.session.commit()
    flash("Marcado como nao realizado. Reagende o aluno.", "warning")
    return redirect(url_for("agenda.index"))
