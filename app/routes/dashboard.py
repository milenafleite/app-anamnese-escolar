from flask import Blueprint, render_template
from flask_login import login_required, current_user
from datetime import date
from app.models import Aluno, Turma, Agendamento, Atendimento

bp = Blueprint("dashboard", __name__)


@bp.route("/")
@login_required
def index():
    hoje = date.today().isoformat()

    # Dados gerais
    total_alunos = Aluno.query.filter_by(ativo=True).count()
    total_turmas = Turma.query.count()

    # Agendamentos de hoje
    agend_hoje = Agendamento.query.filter_by(data=hoje).order_by(
        Agendamento.hora_inicio).all()

    # Se profissional, filtra só os seus
    if not current_user.is_coordenacao:
        agend_hoje = [a for a in agend_hoje
                      if a.usuario_id == current_user.id]

    # Últimos atendimentos
    query_atend = Atendimento.query
    if not current_user.is_coordenacao:
        query_atend = query_atend.filter_by(usuario_id=current_user.id)
    ultimos_atend = query_atend.order_by(
        Atendimento.criado_em.desc()).limit(5).all()

    return render_template("dashboard.html",
                           total_alunos=total_alunos,
                           total_turmas=total_turmas,
                           agend_hoje=agend_hoje,
                           ultimos_atend=ultimos_atend,
                           hoje=hoje)
