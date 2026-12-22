# Escola Web — Anamnese e Acompanhamento Escolar

Sistema web para equipes escolares registrarem e acompanharem alunos: ficha de anamnese por faixa escolar, atendimentos, agenda, turmas e exportação de relatórios em PDF e Word, com acesso por login e papéis de usuário.

## Funcionalidades

- **Anamnese** — formulários por turma/faixa (do Maternal ao 9º ano), com modelos em JSON por série
- **Alunos e turmas** — cadastro, perfil e histórico de cada aluno
- **Atendimentos** — registro e edição de atendimentos por aluno
- **Agenda** — agendamentos da equipe com controle de realização
- **Exportação** — relatórios do aluno e de atendimentos em **PDF** (ReportLab) e **Word** (python-docx)
- **Usuários e papéis** — administração de usuários, login seguro com senhas em hash (Werkzeug) e Flask-Login
- **Dashboard** — visão geral da escola ao entrar no sistema

## Tecnologias

- **Python + Flask** — backend organizado em blueprints por área (auth, alunos, anamnese, atendimento, agenda, admin, exportar)
- **Flask-SQLAlchemy + PostgreSQL/SQLite** — banco de dados e migrações com Flask-Migrate
- **Flask-WTF/WTForms** — formulários validados
- **HTML, CSS e Jinja2** — interface
- **Docker, Gunicorn e Procfile** — deploy

## Como rodar localmente

```bash
pip install -r requirements.txt
cp .env.example .env   # preencha SECRET_KEY e ADMIN_SENHA
python run.py
```

As senhas e chaves ficam apenas no arquivo `.env`, que nunca vai para o repositório.

Projeto desenvolvido por [Milena Leite](https://github.com/milenafleite).
