import os, json
from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from datetime import date
from app.models import db, Aluno, Anamnese, RespostaAnamnese

bp = Blueprint("anamnese", __name__, url_prefix="/anamnese")


def _carregar_template(template_arquivo):
    path = os.path.join(current_app.config["TEMPLATES_DIR"], template_arquivo)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


@bp.route("/aluno/<int:aluno_id>/novo", methods=["GET", "POST"])
@login_required
def novo(aluno_id):
    aluno    = Aluno.query.get_or_404(aluno_id)
    template = _carregar_template(aluno.turma.template_arquivo)

    if request.method == "POST":
        anamnese = Anamnese(
            aluno_id           = aluno_id,
            data_preenchimento = date.today().isoformat(),
            preenchido_por     = request.form.get("preenchido_por", current_user.nome),
            observacoes_gerais = request.form.get("observacoes_gerais", ""),
        )
        db.session.add(anamnese)
        db.session.flush()  # gera o id antes de adicionar respostas

        for secao in template["secoes"]:
            for pergunta in secao["perguntas"]:
                campo = f"resp_{secao['titulo']}_{pergunta}"
                resposta = request.form.get(campo, "")
                db.session.add(RespostaAnamnese(
                    anamnese_id = anamnese.id,
                    secao       = secao["titulo"],
                    pergunta    = pergunta,
                    resposta    = resposta,
                ))

        db.session.commit()
        flash("Anamnese salva com sucesso!", "success")
        return redirect(url_for("alunos.perfil", aluno_id=aluno_id))

    return render_template("anamnese/formulario.html",
                           aluno=aluno, template=template)


@bp.route("/<int:anamnese_id>")
@login_required
def ver(anamnese_id):
    anamnese = Anamnese.query.get_or_404(anamnese_id)
    # Agrupa respostas por seção
    secoes = {}
    for r in anamnese.respostas.order_by(RespostaAnamnese.id).all():
        secoes.setdefault(r.secao, []).append(r)
    return render_template("anamnese/visualizar.html",
                           anamnese=anamnese, secoes=secoes)


@bp.route("/<int:anamnese_id>/excluir", methods=["POST"])
@login_required
def excluir(anamnese_id):
    if not current_user.is_coordenacao:
        from flask import abort; abort(403)
    anamnese = Anamnese.query.get_or_404(anamnese_id)
    aluno_id = anamnese.aluno_id
    db.session.delete(anamnese)
    db.session.commit()
    flash("Anamnese excluída.", "success")
    return redirect(url_for("alunos.perfil", aluno_id=aluno_id))
