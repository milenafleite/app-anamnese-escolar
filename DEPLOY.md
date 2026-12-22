# 🚀 Guia de Deploy — Sistema Escolar Web

## Visão Geral do Sistema

O site foi construído com **Flask** (Python) e tem:
- Login com 3 níveis: Admin, Coordenação e Profissional
- Todas as funcionalidades do sistema desktop (alunos, anamnese, agenda, atendimentos, exportação)
- Banco PostgreSQL na nuvem
- Acesso de qualquer lugar pelo navegador

---

## Opção 1 — Railway (RECOMENDADO) ~R$25–40/mês

Railway é a forma mais simples de hospedar Flask + PostgreSQL.

### Passo 1 — Preparar o código no GitHub

1. Crie uma conta em https://github.com se não tiver
2. Crie um repositório novo (pode ser privado)
3. Instale o Git em https://git-scm.com
4. No terminal, dentro da pasta `escola_web`:

```bash
git init
git add .
git commit -m "Sistema Escolar Web v1.0"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/SEU_REPOSITORIO.git
git push -u origin main
```

### Passo 2 — Criar conta no Railway

1. Acesse https://railway.app e crie conta (pode usar conta GitHub)
2. Clique em **New Project**
3. Escolha **Deploy from GitHub repo**
4. Selecione o repositório criado

### Passo 3 — Adicionar banco PostgreSQL

1. No projeto Railway, clique em **New** → **Database** → **PostgreSQL**
2. O Railway cria o banco automaticamente

### Passo 4 — Configurar variáveis de ambiente

No painel do Railway, clique no seu serviço → **Variables** → adicione:

| Variável       | Valor                                           |
|----------------|-------------------------------------------------|
| SECRET_KEY     | (gere uma: python -c "import secrets; print(secrets.token_hex(32))") |
| DATABASE_URL   | (copie o valor de `DATABASE_URL` do serviço PostgreSQL) |
| ADMIN_EMAIL    | admin@suaescola.com                             |
| ADMIN_SENHA    | (defina uma senha forte)                               |
| ADMIN_NOME     | Administrador                                   |
| FLASK_ENV      | production                                      |

### Passo 5 — Deploy

O Railway faz o deploy automaticamente após cada `git push`.
Aguarde 2–3 minutos e acesse a URL gerada (ex: `suaescola.up.railway.app`).

### Passo 6 — Domínio personalizado (opcional)

Em **Settings** → **Domains** você pode adicionar seu próprio domínio
(ex: `sistema.suaescola.com.br`). Custa ~R$40/ano o domínio .com.br.

---

## Opção 2 — Render.com (plano gratuito disponível)

Tem plano gratuito mas o servidor "dorme" após 15 min sem uso
(demora ~30s para acordar). Bom para testar antes de pagar.

1. Acesse https://render.com e crie conta
2. New → Web Service → conecte o GitHub
3. Build Command: `pip install -r requirements.txt`
4. Start Command: `gunicorn run:app`
5. Adicione as variáveis de ambiente (igual ao Railway)
6. Crie um PostgreSQL em New → PostgreSQL

---

## Primeiros passos após o deploy

### Login inicial
- URL: `https://sua-url.railway.app`
- E-mail: o ADMIN_EMAIL que você configurou
- Senha: o ADMIN_SENHA que você configurou

### Criar usuários para a equipe
1. Faça login como admin
2. Menu **⚙️ Usuários** → **+ Novo Usuário**
3. Defina nome, e-mail, senha e papel (Coordenação ou Profissional)
4. Envie o e-mail e senha para cada profissional

### Níveis de acesso
| Papel          | O que pode fazer                                           |
|----------------|------------------------------------------------------------|
| **Admin**      | Tudo + gerenciar usuários                                  |
| **Coordenação**| Tudo (ver todos atendimentos, excluir registros)           |
| **Profissional**| Cadastrar alunos, anamneses, seus próprios atendimentos   |

---

## Atualizar o sistema no futuro

Toda vez que você precisar atualizar:

```bash
git add .
git commit -m "Descrição da atualização"
git push
```

O Railway faz o deploy automaticamente em ~2 minutos.

---

## Rodar localmente (para testar antes de subir)

```bash
# Instalar dependências
pip install -r requirements.txt

# Criar arquivo .env (copie o .env.example e edite)
cp .env.example .env

# Rodar
python run.py
```

Acesse: http://localhost:5000

---

## Custos estimados mensais

| Serviço        | Custo aproximado          |
|----------------|---------------------------|
| Railway (app)  | ~R$15–25/mês              |
| Railway (PostgreSQL) | ~R$15–20/mês        |
| Domínio .com.br (opcional) | ~R$3/mês     |
| **Total**      | **~R$30–48/mês**          |

---

## Suporte

Em caso de dúvidas sobre o deploy, a documentação oficial está em:
- Railway: https://docs.railway.app
- Flask: https://flask.palletsprojects.com
