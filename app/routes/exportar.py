import os, io
from flask import Blueprint, render_template, request, send_file, flash, redirect, url_for
from flask_login import login_required
from app.models import Aluno, Anamnese, RespostaAnamnese, Atendimento

bp = Blueprint("exportar", __name__, url_prefix="/exportar")


@bp.route("/aluno/<int:aluno_id>")
@login_required
def escolher(aluno_id):
    aluno = Aluno.query.get_or_404(aluno_id)
    return render_template("exportar/escolher.html", aluno=aluno)


@bp.route("/aluno/<int:aluno_id>/pdf")
@login_required
def pdf(aluno_id):
    aluno       = Aluno.query.get_or_404(aluno_id)
    anamneses   = _get_anamneses(aluno_id)
    atendimentos = Atendimento.query.filter_by(aluno_id=aluno_id).order_by(
        Atendimento.data_atendimento.desc()).all()
    buf = _gerar_pdf(aluno, anamneses, atendimentos)
    nome = f"Prontuario_{aluno.nome.replace(' ','_')}.pdf"
    return send_file(buf, mimetype="application/pdf",
                     as_attachment=True, download_name=nome)


@bp.route("/aluno/<int:aluno_id>/docx")
@login_required
def docx(aluno_id):
    aluno        = Aluno.query.get_or_404(aluno_id)
    anamneses    = _get_anamneses(aluno_id)
    atendimentos = Atendimento.query.filter_by(aluno_id=aluno_id).order_by(
        Atendimento.data_atendimento.desc()).all()
    buf  = _gerar_docx(aluno, anamneses, atendimentos)
    nome = f"Prontuario_{aluno.nome.replace(' ','_')}.docx"
    return send_file(buf,
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                     as_attachment=True, download_name=nome)


# ── Helpers ────────────────────────────────────────────────────────────────

def _get_anamneses(aluno_id):
    result = []
    for an in Anamnese.query.filter_by(aluno_id=aluno_id).order_by(
            Anamnese.data_preenchimento.desc()).all():
        respostas = an.respostas.order_by(RespostaAnamnese.id).all()
        result.append((an, respostas))
    return result


def _gerar_pdf(aluno, anamneses, atendimentos):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle, PageBreak

    VERDE   = colors.HexColor("#1B5E20")
    LARANJA = colors.HexColor("#E8671A")
    VERDE_C = colors.HexColor("#E8F5E9")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=2*cm, bottomMargin=2*cm,
                            leftMargin=2*cm, rightMargin=2*cm)
    styles = getSampleStyleSheet()
    st_title = ParagraphStyle("T", parent=styles["Title"],   fontSize=18, textColor=VERDE)
    st_h1    = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, textColor=VERDE, spaceBefore=12)
    st_h2    = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=11, textColor=LARANJA, spaceBefore=8)
    st_body  = ParagraphStyle("B", parent=styles["Normal"],   fontSize=10, leading=15)
    st_sub   = ParagraphStyle("S", parent=styles["Normal"],   fontSize=9,  textColor=colors.HexColor("#5A7A5A"))

    story = [Paragraph("Prontuário Escolar", st_title),
             HRFlowable(width="100%", color=LARANJA, thickness=2),
             Spacer(1, 6)]

    info = [
        ["Aluno:", aluno.nome,                            "Turma:", aluno.turma.nome],
        ["Responsável:", aluno.responsavel_nome or "—",  "Telefone:", aluno.responsavel_telefone or "—"],
        ["Nascimento:", aluno.data_nascimento or "—",    "E-mail:",  aluno.responsavel_email or "—"],
    ]
    tbl = Table(info, colWidths=[3*cm, 6.5*cm, 3*cm, 5*cm])
    tbl.setStyle(TableStyle([
        ("FONTSIZE",  (0,0), (-1,-1), 9),
        ("FONTNAME",  (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",  (2,0), (2,-1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0,0), (0,-1), VERDE),
        ("TEXTCOLOR", (2,0), (2,-1), VERDE),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [VERDE_C, colors.white]),
        ("TOPPADDING",  (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 12))

    for i, (an, respostas) in enumerate(anamneses):
        if i > 0:
            story.append(PageBreak())
        story.append(Paragraph("Anamnese Escolar", st_h1))
        story.append(Paragraph(f"Data: {an.data_preenchimento}  |  Preenchido por: {an.preenchido_por or chr(8212)}", st_sub))
        story.append(Spacer(1, 6))
        secao_atual = None
        for r in respostas:
            if r.secao != secao_atual:
                secao_atual = r.secao
                story.append(Paragraph(r.secao, st_h2))
            story.append(Paragraph(f"<b>{r.pergunta}</b>", st_body))
            story.append(Paragraph(r.resposta or chr(8212), st_sub))
            story.append(Spacer(1, 3))

        # Assinatura ao final de cada anamnese
        story.append(Spacer(1, 24))
        story.append(HRFlowable(width="100%", color=colors.HexColor("#C8E6C8"), thickness=0.5))
        story.append(Spacer(1, 10))
        story.append(Paragraph("Confirmação de Presença e Ciência", st_h1))
        story.append(Paragraph(
            "Declaro que estive presente neste atendimento e fui informado(a) sobre o que foi realizado.",
            st_body
        ))
        story.append(Spacer(1, 28))
        assin = Table([
            ["_" * 45, "", "_" * 22],
            ["Assinatura do Responsável", "", "Data"],
        ], colWidths=[9*cm, 1.5*cm, 7*cm])
        assin.setStyle(TableStyle([
            ("FONTSIZE",  (0,0), (-1,-1), 9),
            ("FONTNAME",  (0,1), (-1,1), "Helvetica-Bold"),
            ("TEXTCOLOR", (0,1), (-1,1), VERDE),
            ("ALIGN",     (0,0), (-1,-1), "CENTER"),
            ("TOPPADDING", (0,1), (-1,1), 4),
        ]))
        story.append(assin)
        story.append(Spacer(1, 24))
        assin2 = Table([
            ["_" * 45, "", "_" * 22],
            ["Assinatura do Profissional", "", "CPF / Registro"],
        ], colWidths=[9*cm, 1.5*cm, 7*cm])
        assin2.setStyle(TableStyle([
            ("FONTSIZE",  (0,0), (-1,-1), 9),
            ("FONTNAME",  (0,1), (-1,1), "Helvetica-Bold"),
            ("TEXTCOLOR", (0,1), (-1,1), VERDE),
            ("ALIGN",     (0,0), (-1,-1), "CENTER"),
            ("TOPPADDING", (0,1), (-1,1), 4),
        ]))
        story.append(assin2)

    if atendimentos:
        story.append(PageBreak())
        story.append(Paragraph("Atendimentos", st_h1))
        story.append(HRFlowable(width="100%", color=LARANJA, thickness=1))
        for at in atendimentos:
            story.append(Spacer(1, 6))
            story.append(Paragraph(f"<b>{at.data_atendimento}</b> — {at.tipo}  |  {at.profissional or '—'}", st_body))
            story.append(Paragraph(at.anotacoes or "—", st_sub))
            story.append(HRFlowable(width="100%", color=colors.HexColor("#C8E6C8"), thickness=0.5))

    doc.build(story)
    buf.seek(0)
    return buf


def _gerar_docx(aluno, anamneses, atendimentos):
    from docx import Document
    from docx.shared import Pt, RGBColor, Cm
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    VERDE   = RGBColor(0x1B, 0x5E, 0x20)
    LARANJA = RGBColor(0xE8, 0x67, 0x1A)

    doc = Document()
    for section in doc.sections:
        section.top_margin    = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin   = Cm(2.5)
        section.right_margin  = Cm(2.5)

    h = doc.add_heading("Prontuário Escolar", 0)
    for run in h.runs:
        run.font.color.rgb = VERDE

    doc.add_heading("Dados do Aluno", 1)
    tbl = doc.add_table(rows=3, cols=4)
    tbl.style = "Table Grid"
    dados = [
        ["Aluno", aluno.nome, "Turma", aluno.turma.nome],
        ["Responsável", aluno.responsavel_nome or "—", "Telefone", aluno.responsavel_telefone or "—"],
        ["Nascimento",  aluno.data_nascimento or "—",  "E-mail",   aluno.responsavel_email or "—"],
    ]
    for i, linha in enumerate(dados):
        cells = tbl.rows[i].cells
        for j, val in enumerate(linha):
            cells[j].text = val
            run = cells[j].paragraphs[0].runs[0]
            if j % 2 == 0:
                run.bold = True
                run.font.color.rgb = VERDE

    for i, (an, respostas) in enumerate(anamneses):
        doc.add_page_break()
        doc.add_heading("Anamnese Escolar", 1)
        p = doc.add_paragraph()
        p.add_run(f"Data: {an.data_preenchimento}  |  Preenchido por: {an.preenchido_por or chr(8212)}").italic = True
        secao_atual = None
        for r in respostas:
            if r.secao != secao_atual:
                secao_atual = r.secao
                h2 = doc.add_heading(r.secao, 2)
                for rr in h2.runs:
                    rr.font.color.rgb = LARANJA
            pq = doc.add_paragraph()
            pq.add_run(r.pergunta).bold = True
            doc.add_paragraph(r.resposta or chr(8212))

        # Assinatura ao final de cada anamnese
        doc.add_paragraph()
        h_ass = doc.add_heading("Confirmação de Presença e Ciência", 2)
        for run in h_ass.runs:
            run.font.color.rgb = VERDE
        doc.add_paragraph("Declaro que estive presente neste atendimento e fui informado(a) sobre o que foi realizado.")
        doc.add_paragraph()
        doc.add_paragraph()
        tbl_a = doc.add_table(rows=2, cols=3)
        tbl_a.cell(0,0).text = "_" * 38
        tbl_a.cell(0,2).text = "_" * 18
        tbl_a.cell(1,0).text = "Assinatura do Responsável"
        tbl_a.cell(1,2).text = "Data"
        for j in [0, 2]:
            run = tbl_a.cell(1,j).paragraphs[0].runs[0]
            run.bold = True
            run.font.color.rgb = VERDE
        doc.add_paragraph()
        doc.add_paragraph()
        tbl_b = doc.add_table(rows=2, cols=3)
        tbl_b.cell(0,0).text = "_" * 38
        tbl_b.cell(0,2).text = "_" * 18
        tbl_b.cell(1,0).text = "Assinatura do Profissional"
        tbl_b.cell(1,2).text = "CPF / Registro"
        for j in [0, 2]:
            run = tbl_b.cell(1,j).paragraphs[0].runs[0]
            run.bold = True
            run.font.color.rgb = VERDE

    if atendimentos:
        doc.add_page_break()
        doc.add_heading("Atendimentos", 1)
        for at in atendimentos:
            p = doc.add_paragraph()
            p.add_run(f"{at.data_atendimento} — {at.tipo}  |  {at.profissional or '—'}").bold = True
            doc.add_paragraph(at.anotacoes or "—")

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf


@bp.route("/atendimento/<int:at_id>/pdf")
@login_required
def atendimento_pdf(at_id):
    at = Atendimento.query.get_or_404(at_id)
    buf = _gerar_pdf_atendimento(at)
    nome = f"Atendimento_{at.aluno.nome.replace(' ','_')}_{at.data_atendimento}.pdf"
    return send_file(buf, mimetype="application/pdf",
                     as_attachment=True, download_name=nome)


@bp.route("/atendimento/<int:at_id>/docx")
@login_required
def atendimento_docx(at_id):
    at = Atendimento.query.get_or_404(at_id)
    buf = _gerar_docx_atendimento(at)
    nome = f"Atendimento_{at.aluno.nome.replace(' ','_')}_{at.data_atendimento}.docx"
    return send_file(buf,
                     mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                     as_attachment=True, download_name=nome)


def _gerar_pdf_atendimento(at):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Table, TableStyle

    VERDE   = colors.HexColor("#1B5E20")
    LARANJA = colors.HexColor("#F7941D")
    VERDE_C = colors.HexColor("#E8F5E9")

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4,
                            topMargin=2*cm, bottomMargin=2*cm,
                            leftMargin=2*cm, rightMargin=2*cm)
    styles = getSampleStyleSheet()
    st_title = ParagraphStyle("T",  parent=styles["Title"],   fontSize=18, textColor=VERDE)
    st_h1    = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=14, textColor=VERDE, spaceBefore=12)
    st_body  = ParagraphStyle("B",  parent=styles["Normal"],   fontSize=10, leading=16)
    st_sub   = ParagraphStyle("S",  parent=styles["Normal"],   fontSize=9,  textColor=colors.HexColor("#5A7A5A"), leading=14)

    aluno = at.aluno
    story = [
        Paragraph("Raiz Colégio Curso", st_title),
        Paragraph("Registro de Atendimento", ParagraphStyle("sub", parent=styles["Normal"], fontSize=13, textColor=LARANJA)),
        HRFlowable(width="100%", color=LARANJA, thickness=2),
        Spacer(1, 10),
    ]

    # Dados do aluno
    info = [
        ["Aluno:",       aluno.nome,                          "Turma:",    aluno.turma.nome],
        ["Responsável:", aluno.responsavel_nome or "—",      "Telefone:", aluno.responsavel_telefone or "—"],
        ["Nascimento:",  aluno.data_nascimento or "—",       "E-mail:",   aluno.responsavel_email or "—"],
    ]
    tbl = Table(info, colWidths=[3*cm, 6.5*cm, 3*cm, 5*cm])
    tbl.setStyle(TableStyle([
        ("FONTSIZE",  (0,0), (-1,-1), 9),
        ("FONTNAME",  (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",  (2,0), (2,-1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0,0), (0,-1), VERDE),
        ("TEXTCOLOR", (2,0), (2,-1), VERDE),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [VERDE_C, colors.white]),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 16))

    # Dados do atendimento
    story.append(Paragraph("Dados do Atendimento", st_h1))
    story.append(HRFlowable(width="100%", color=LARANJA, thickness=1))
    story.append(Spacer(1, 8))

    det = [
        ["Data:",         at.data_atendimento],
        ["Tipo:",         at.tipo],
        ["Profissional:", at.profissional or "—"],
    ]
    tbl2 = Table(det, colWidths=[4*cm, 13.5*cm])
    tbl2.setStyle(TableStyle([
        ("FONTSIZE",  (0,0), (-1,-1), 10),
        ("FONTNAME",  (0,0), (0,-1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0,0), (0,-1), VERDE),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [VERDE_C, colors.white]),
    ]))
    story.append(tbl2)
    story.append(Spacer(1, 16))

    # Anotações
    story.append(Paragraph("Anotações / Evolução", st_h1))
    story.append(HRFlowable(width="100%", color=LARANJA, thickness=1))
    story.append(Spacer(1, 8))
    anotacoes = (at.anotacoes or "Sem anotações registradas.").replace(chr(10), "<br/>")
    story.append(Paragraph(anotacoes, st_body))

    # Seção de assinatura
    story.append(Spacer(1, 24))
    story.append(Paragraph("Confirmação de Presença e Ciência", st_h1))
    story.append(HRFlowable(width="100%", color=LARANJA, thickness=1))
    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "Declaro que estive presente neste atendimento e fui informado(a) sobre o que foi realizado.",
        ParagraphStyle("decl", parent=styles["Normal"], fontSize=10, leading=16, textColor=colors.HexColor("#3A2A0A"))
    ))
    story.append(Spacer(1, 30))

    # Linha de assinatura do responsável
    assin = Table([
        ["_" * 45, "", "_" * 25],
        ["Assinatura do Responsável", "", "Data"],
    ], colWidths=[9*cm, 1.5*cm, 7*cm])
    assin.setStyle(TableStyle([
        ("FONTSIZE",  (0,0), (-1,-1), 9),
        ("FONTNAME",  (0,1), (-1,1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0,1), (-1,1), VERDE),
        ("ALIGN",     (0,0), (-1,-1), "CENTER"),
        ("TOPPADDING", (0,1), (-1,1), 4),
    ]))
    story.append(assin)
    story.append(Spacer(1, 30))

    # Linha de assinatura do profissional
    assin2 = Table([
        ["_" * 45, "", "_" * 25],
        ["Assinatura do Profissional", "", "CPF / Registro"],
    ], colWidths=[9*cm, 1.5*cm, 7*cm])
    assin2.setStyle(TableStyle([
        ("FONTSIZE",  (0,0), (-1,-1), 9),
        ("FONTNAME",  (0,1), (-1,1), "Helvetica-Bold"),
        ("TEXTCOLOR", (0,1), (-1,1), VERDE),
        ("ALIGN",     (0,0), (-1,-1), "CENTER"),
        ("TOPPADDING", (0,1), (-1,1), 4),
    ]))
    story.append(assin2)
    story.append(Spacer(1, 16))

    # Rodapé
    story.append(HRFlowable(width="100%", color=colors.HexColor("#C8E6C8"), thickness=0.5))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"Raiz Colégio Curso  ·  Documento gerado em {at.data_atendimento}  ·  {at.profissional or ''}",
        ParagraphStyle("rodape", parent=styles["Normal"], fontSize=8, textColor=colors.HexColor("#9E9E9E"), alignment=1)
    ))

    doc.build(story)
    buf.seek(0)
    return buf


def _gerar_docx_atendimento(at):
    from docx import Document
    from docx.shared import Pt, RGBColor, Cm

    VERDE   = RGBColor(0x1B, 0x5E, 0x20)
    LARANJA = RGBColor(0xF7, 0x94, 0x1D)

    aluno = at.aluno
    doc = Document()
    for section in doc.sections:
        section.top_margin    = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin   = Cm(2.5)
        section.right_margin  = Cm(2.5)

    h = doc.add_heading("Raiz Colégio Curso", 0)
    for run in h.runs:
        run.font.color.rgb = VERDE

    sub = doc.add_paragraph("Registro de Atendimento")
    for run in sub.runs:
        run.font.color.rgb = LARANJA
        run.font.size = Pt(13)
        run.bold = True

    doc.add_heading("Dados do Aluno", 1)
    tbl = doc.add_table(rows=3, cols=4)
    tbl.style = "Table Grid"
    dados = [
        ["Aluno",       aluno.nome,                      "Turma",    aluno.turma.nome],
        ["Responsável", aluno.responsavel_nome or "—",  "Telefone", aluno.responsavel_telefone or "—"],
        ["Nascimento",  aluno.data_nascimento or "—",   "E-mail",   aluno.responsavel_email or "—"],
    ]
    for i, linha in enumerate(dados):
        cells = tbl.rows[i].cells
        for j, val in enumerate(linha):
            cells[j].text = val
            run = cells[j].paragraphs[0].runs[0]
            if j % 2 == 0:
                run.bold = True
                run.font.color.rgb = VERDE

    doc.add_heading("Dados do Atendimento", 1)
    tbl2 = doc.add_table(rows=3, cols=2)
    tbl2.style = "Table Grid"
    det = [
        ["Data",         at.data_atendimento],
        ["Tipo",         at.tipo],
        ["Profissional", at.profissional or "—"],
    ]
    for i, (label, val) in enumerate(det):
        cells = tbl2.rows[i].cells
        cells[0].text = label
        cells[1].text = val
        run = cells[0].paragraphs[0].runs[0]
        run.bold = True
        run.font.color.rgb = VERDE

    doc.add_heading("Anotações / Evolução", 1)
    doc.add_paragraph(at.anotacoes or "Sem anotações registradas.")

    # Seção de assinatura
    doc.add_paragraph()
    h_ass = doc.add_heading("Confirmação de Presença e Ciência", 1)
    for run in h_ass.runs:
        run.font.color.rgb = VERDE

    doc.add_paragraph(
        "Declaro que estive presente neste atendimento e fui informado(a) sobre o que foi realizado."
    )

    # Espaço para assinatura responsável
    doc.add_paragraph()
    doc.add_paragraph()
    tbl_ass = doc.add_table(rows=2, cols=3)
    tbl_ass.cell(0,0).text = "_" * 40
    tbl_ass.cell(0,2).text = "_" * 20
    tbl_ass.cell(1,0).text = "Assinatura do Responsável"
    tbl_ass.cell(1,2).text = "Data"
    for j in [0, 2]:
        run = tbl_ass.cell(1,j).paragraphs[0].runs[0]
        run.bold = True
        run.font.color.rgb = VERDE

    doc.add_paragraph()
    doc.add_paragraph()
    tbl_ass2 = doc.add_table(rows=2, cols=3)
    tbl_ass2.cell(0,0).text = "_" * 40
    tbl_ass2.cell(0,2).text = "_" * 20
    tbl_ass2.cell(1,0).text = "Assinatura do Profissional"
    tbl_ass2.cell(1,2).text = "CPF / Registro"
    for j in [0, 2]:
        run = tbl_ass2.cell(1,j).paragraphs[0].runs[0]
        run.bold = True
        run.font.color.rgb = VERDE

    doc.add_paragraph()
    rodape = doc.add_paragraph(
        f"Raiz Colégio Curso  ·  Documento gerado em {at.data_atendimento}  ·  {at.profissional or ''}"
    )
    for run in rodape.runs:
        run.font.size = Pt(8)
        run.font.color.rgb = RGBColor(0x9E, 0x9E, 0x9E)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf
