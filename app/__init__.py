import os
import json
from flask import Flask
from flask_login import LoginManager
from flask_migrate import Migrate
from dotenv import load_dotenv

from app.models import db, Usuario, Turma, PAPEL_ADMIN

load_dotenv()

login_manager = LoginManager()
migrate       = Migrate()

TURMAS_PADRAO = [
    ("Maternal I",  "maternal_i.json"),
    ("Maternal II", "maternal_ii.json"),
    ("Pré I",       "pre_i.json"),
    ("Pré II",      "pre_ii.json"),
    ("1º Ano",      "1_ano.json"),
    ("2º Ano",      "2_ano.json"),
    ("3º Ano",      "3_ano.json"),
    ("4º Ano",      "4_ano.json"),
    ("5º Ano",      "5_ano.json"),
    ("6º Ano",      "6_ano.json"),
    ("7º Ano",      "7_ano.json"),
    ("8º Ano",      "8_ano.json"),
    ("9º Ano",      "9_ano.json"),
]


def create_app(config=None):
    app = Flask(__name__,
                template_folder="templates",
                static_folder="static")

    # ── Configurações ──────────────────────────────────────────────────────
    app.config["SECRET_KEY"]            = os.environ.get("SECRET_KEY", "dev-secret-key")
    app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get("DATABASE_URL", "sqlite:///escola.db")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
    app.config["WTF_CSRF_ENABLED"]      = True
    # Pasta de templates JSON
    app.config["TEMPLATES_DIR"] = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "templates_json"
    )

    if config:
        app.config.update(config)

    # ── Extensões ──────────────────────────────────────────────────────────
    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    login_manager.login_view     = "auth.login"
    login_manager.login_message  = "Faça login para acessar o sistema."
    login_manager.login_message_category = "warning"

    @login_manager.user_loader
    def load_user(user_id):
        return Usuario.query.get(int(user_id))

    # ── Blueprints ─────────────────────────────────────────────────────────
    from app.routes.auth        import bp as auth_bp
    from app.routes.dashboard   import bp as dash_bp
    from app.routes.alunos      import bp as alunos_bp
    from app.routes.anamnese    import bp as anamnese_bp
    from app.routes.atendimento import bp as atend_bp
    from app.routes.agenda      import bp as agenda_bp
    from app.routes.admin       import bp as admin_bp
    from app.routes.exportar    import bp as exportar_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dash_bp)
    app.register_blueprint(alunos_bp)
    app.register_blueprint(anamnese_bp)
    app.register_blueprint(atend_bp)
    app.register_blueprint(agenda_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(exportar_bp)

    # ── Seed inicial ───────────────────────────────────────────────────────
    with app.app_context():
        try:
            db.create_all()
        except Exception:
            db.session.rollback()
        # Adiciona colunas novas que possam não existir no banco
        try:
            db.session.execute(db.text(
                "ALTER TABLE atendimentos ADD COLUMN IF NOT EXISTS realizado BOOLEAN DEFAULT TRUE"
            ))
            db.session.commit()
        except Exception:
            db.session.rollback()
        try:
            _seed(app)
        except Exception:
            db.session.rollback()

    return app


def _seed(app):
    """Cria turmas padrão e admin inicial se não existirem."""
    # Turmas
    for nome, template in TURMAS_PADRAO:
        if not Turma.query.filter_by(nome=nome).first():
            db.session.add(Turma(nome=nome, template_arquivo=template))

    # Admin
    admin_email = os.environ.get("ADMIN_EMAIL", "admin@escola.com")
    admin_senha = os.environ.get("ADMIN_SENHA")
    if admin_senha and not Usuario.query.filter_by(email=admin_email).first():
        admin = Usuario(
            nome  = os.environ.get("ADMIN_NOME", "Administrador"),
            email = admin_email,
            papel = PAPEL_ADMIN,
        )
        admin.set_senha(admin_senha)
        db.session.add(admin)

    db.session.commit()
