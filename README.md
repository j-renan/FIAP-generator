# FIAP Generator

Aplicação Flask para geração e acompanhamento de fichas individuais de avaliação periódica (FIAP).

## Requisitos

- Python 3.11 ou superior
- PostgreSQL 14 ou superior para uso persistente

## Configuração local (Windows / PowerShell)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edite `.env` e defina uma chave aleatória para `SECRET_KEY`. O exemplo configura
SSL como desativado para o PostgreSQL local (`localhost`); em uma instância
remota, configure `PGSSLMODE=require` e `PGCHANNELBINDING=require`:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Cole o resultado no arquivo `.env` e ajuste as variáveis `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` e `DB_PASSWORD` para sua instância PostgreSQL. Os valores do `.env.example` são apenas para desenvolvimento local; troque a senha antes de qualquer implantação. A aplicação conecta ao PostgreSQL usando o driver Psycopg 3.

## Banco e primeiro acesso

Com o banco escolhido acessível, aplique as migrações e crie a conta inicial:

```powershell
python -m flask --app app.py db upgrade
python -m flask --app app.py create-teacher
python app.py
```

O comando `create-teacher` solicita nome, e-mail e senha sem expor a senha no terminal. Não existe cadastro público de contas nesta etapa.

Ao migrar uma instalação existente para esta versão, os cursos e seus cadastros associados precisam ser atribuídos a um docente, pois os registros antigos não guardavam essa informação. Antes de executar `db upgrade`, defina `LEGACY_CATALOG_OWNER_EMAIL` com o e-mail do docente que deve receber todos os cadastros existentes:

```powershell
$env:LEGACY_CATALOG_OWNER_EMAIL = "docente@instituicao.edu.br"
python -m flask --app app.py db upgrade
Remove-Item Env:LEGACY_CATALOG_OWNER_EMAIL
```

Esse e-mail precisa pertencer a uma conta já cadastrada no banco. Configure a variável apenas no ambiente em que a migração será executada; ela não é necessária após concluir a migração. Depois, cada docente verá somente os cursos, unidades curriculares, turmas e alunos do seu próprio conjunto de cadastros. As fichas continuam visíveis somente ao docente que as criou.

Para alterar a senha de um docente já cadastrado, execute:

```powershell
python -m flask --app app.py update-teacher-password
```

O comando solicita o e-mail do docente e a nova senha duas vezes, sem exibi-la no terminal. A senha deve ter pelo menos 12 caracteres.

Acesse `http://127.0.0.1:5000`. Para habilitar cookies seguros em produção, configure `SESSION_COOKIE_SECURE=true` e publique o sistema somente atrás de HTTPS.

## Implantação na Vercel

A configuração em `vercel.json` direciona as requisições para `api/index.py`. Esse ponto de entrada separado evita que o runtime confunda o módulo `app.py` com o pacote Python `app`.

Configure na Vercel as variáveis `SECRET_KEY`, `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER` e `DB_PASSWORD` para sua instância PostgreSQL. Em produção, configure também `PGSSLMODE=require` e `PGCHANNELBINDING=require`, use `SESSION_COOKIE_SECURE=true` e uma chave secreta aleatória.

Na Vercel, o diretório de instância é criado em uma pasta temporária gravável. Esse armazenamento é efêmero; mantenha os dados persistentes no PostgreSQL.

## Testes

```powershell
pytest
```

## Funcionalidades implementadas

- Autenticação de docentes, painel inicial e alteração de senha pelo próprio usuário.
- Cadastro, edição e exclusão protegida de cursos, unidades curriculares e turmas.
- Turmas identificadas por ano, com consultas de alunos e FIAPs filtráveis por ano.
- Unidades curriculares e turmas vinculadas a cursos, com carga horária validada e limite de faltas calculado em 25%.
- Cadastro individual de alunos e importação de arquivos CSV/XLSX com validação e pré-visualização.
- Cadastro de FIAP com pré-visualização e confirmação antes de salvar.
- Exportação da ficha salva em PDF A4 no formato do modelo SENAI-SP.

As notas da média da classe e do aluno são inteiras, de 0 a 100. A carga horária e o limite máximo de faltas da ficha vêm da unidade curricular selecionada; o limite corresponde a 25% da carga horária. A turma e o docente são associados a partir do aluno e da sessão autenticada.

As pré-visualizações de importação e de FIAP são temporárias e expiram após 30 minutos. Para remover registros expirados automaticamente, agende diariamente o comando:

```powershell
python -m flask --app app.py cleanup-expired-previews
```
