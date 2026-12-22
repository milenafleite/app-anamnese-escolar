from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

# ── Papéis de usuário ──────────────────────────────────────────────────────
PAPEL_ADMIN       = "admin"
PAPEL_COORDENACAO = "coordenacao"
PAPEL_PROFISSIONAL = "profissional"

PAPEIS = {
    PAPEL_ADMIN:        "Administrador",
    PAPEL_COORDENACAO:  "Coordenação",
    PAPEL_PROFISSIONAL: "Profissional",
}


# ══════════════════════════════════════════════════════════════════════════════
class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id         = db.Column(db.Integer, primary_key=True)
    nome       = db.Column(db.String(120), nullable=False)
    email      = db.Column(db.String(120), unique=True, nullable=False)
    senha_hash = db.Column(db.String(256), nullable=False)
    papel      = db.Column(db.String(20), nullable=False, default=PAPEL_PROFISSIONAL)
    ativo      = db.Column(db.Boolean, default=True)
    criado_em  = db.Column(db.DateTime, default=datetime.utcnow)

    # Relacionamentos
    atendimentos  = db.relationship("Atendimento",  back_populates="profissional_rel", lazy="dynamic")
    agendamentos  = db.relationship("Agendamento",  back_populates="profissional_rel", lazy="dynamic")

    def set_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def check_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)

    @property
    def is_admin(self):
        return self.papel == PAPEL_ADMIN

    @property
    def is_coordenacao(self):
        return self.papel in (PAPEL_ADMIN, PAPEL_COORDENACAO)

    @property
    def papel_display(self):
        return PAPEIS.get(self.papel, self.papel)

    def __repr__(self):
        return f"<Usuario {self.email}>"


# ══════════════════════════════════════════════════════════════════════════════
class Turma(db.Model):
    __tablename__ = "turmas"

    id                = db.Column(db.Integer, primary_key=True)
    nome              = db.Column(db.String(60), unique=True, nullable=False)
    template_arquivo  = db.Column(db.String(60), nullable=False)

    alunos = db.relationship("Aluno", back_populates="turma", lazy="dynamic")

    def __repr__(self):
        return f"<Turma {self.nome}>"


# ══════════════════════════════════════════════════════════════════════════════
class Aluno(db.Model):
    __tablename__ = "alunos"

    id                   = db.Column(db.Integer, primary_key=True)
    nome                 = db.Column(db.String(120), nullable=False)
    data_nascimento      = db.Column(db.String(20))
    turma_id             = db.Column(db.Integer, db.ForeignKey("turmas.id"), nullable=False)
    responsavel_nome     = db.Column(db.String(120))
    responsavel_telefone = db.Column(db.String(30))
    responsavel_email    = db.Column(db.String(120))
    observacoes          = db.Column(db.Text)
    ativo                = db.Column(db.Boolean, default=True)
    criado_em            = db.Column(db.DateTime, default=datetime.utcnow)

    turma        = db.relationship("Turma", back_populates="alunos")
    anamneses    = db.relationship("Anamnese",    back_populates="aluno", lazy="dynamic", cascade="all,delete")
    atendimentos = db.relationship("Atendimento", back_populates="aluno",  lazy="dynamic", cascade="all,delete")
    agendamentos = db.relationship("Agendamento", back_populates="aluno",  lazy="dynamic", cascade="all,delete")

    def __repr__(self):
        return f"<Aluno {self.nome}>"


# ══════════════════════════════════════════════════════════════════════════════
class Anamnese(db.Model):
    __tablename__ = "anamneses"

    id                 = db.Column(db.Integer, primary_key=True)
    aluno_id           = db.Column(db.Integer, db.ForeignKey("alunos.id"), nullable=False)
    data_preenchimento = db.Column(db.String(20), default=lambda: date.today().isoformat())
    preenchido_por     = db.Column(db.String(120))
    observacoes_gerais = db.Column(db.Text)
    criado_em          = db.Column(db.DateTime, default=datetime.utcnow)

    aluno     = db.relationship("Aluno", back_populates="anamneses")
    respostas = db.relationship("RespostaAnamnese", back_populates="anamnese",
                                lazy="dynamic", cascade="all,delete")

    def __repr__(self):
        return f"<Anamnese aluno={self.aluno_id} data={self.data_preenchimento}>"


class RespostaAnamnese(db.Model):
    __tablename__ = "respostas_anamnese"

    id          = db.Column(db.Integer, primary_key=True)
    anamnese_id = db.Column(db.Integer, db.ForeignKey("anamneses.id"), nullable=False)
    secao       = db.Column(db.String(120), nullable=False)
    pergunta    = db.Column(db.Text, nullable=False)
    resposta    = db.Column(db.Text)

    anamnese = db.relationship("Anamnese", back_populates="respostas")


# ══════════════════════════════════════════════════════════════════════════════
class Atendimento(db.Model):
    __tablename__ = "atendimentos"

    id               = db.Column(db.Integer, primary_key=True)
    aluno_id         = db.Column(db.Integer, db.ForeignKey("alunos.id"),    nullable=False)
    usuario_id       = db.Column(db.Integer, db.ForeignKey("usuarios.id"))
    data_atendimento = db.Column(db.String(20), nullable=False)
    tipo             = db.Column(db.String(60),  default="Geral")
    profissional     = db.Column(db.String(120))
    anotacoes        = db.Column(db.Text)
    realizado        = db.Column(db.Boolean, default=True)
    criado_em        = db.Column(db.DateTime, default=datetime.utcnow)

    aluno            = db.relationship("Aluno",    back_populates="atendimentos")
    profissional_rel = db.relationship("Usuario",  back_populates="atendimentos")

    def __repr__(self):
        return f"<Atendimento aluno={self.aluno_id} data={self.data_atendimento}>"


# ══════════════════════════════════════════════════════════════════════════════
STATUS_AGENDAMENTO = ["Agendado", "Realizado", "Nao Realizado", "Cancelado", "Falta"]
TIPOS_ATENDIMENTO  = [
    "Geral", "Pedagógico", "Psicológico", "Fonoaudiológico",
    "Orientação Familiar", "Conselho de Classe",
    "Acompanhamento Especial", "Diretoria", "Outro",
]

class Agendamento(db.Model):
    __tablename__ = "agendamentos"

    id             = db.Column(db.Integer, primary_key=True)
    aluno_id       = db.Column(db.Integer, db.ForeignKey("alunos.id"),    nullable=False)
    usuario_id     = db.Column(db.Integer, db.ForeignKey("usuarios.id"))
    data           = db.Column(db.String(20), nullable=False)
    hora_inicio    = db.Column(db.String(6),  nullable=False)
    hora_fim       = db.Column(db.String(6),  nullable=False)
    tipo           = db.Column(db.String(60),  default="Geral")
    profissional   = db.Column(db.String(120))
    observacoes    = db.Column(db.Text)
    status         = db.Column(db.String(20),  default="Agendado")
    atendimento_id = db.Column(db.Integer, db.ForeignKey("atendimentos.id"), nullable=True)
    criado_em      = db.Column(db.DateTime, default=datetime.utcnow)

    aluno            = db.relationship("Aluno",    back_populates="agendamentos")
    profissional_rel = db.relationship("Usuario",  back_populates="agendamentos")

    def __repr__(self):
        return f"<Agendamento aluno={self.aluno_id} {self.data} {self.hora_inicio}>"
