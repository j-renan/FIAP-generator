# Manual de utilização — FIAP Generator

Este manual apresenta os principais fluxos para docentes: configurar os cadastros, manter a lista de alunos, criar fichas de avaliação e alterar a própria senha.

> As capturas de tela usam dados fictícios apenas para ilustrar as telas e não representam registros reais.

## 1. Acessar o sistema

Entre pelo endereço disponibilizado pela sua unidade. Informe o e-mail e a senha da sua conta e selecione **Entrar**. O acesso é criado pela administração; não há cadastro público de usuários.

![Tela de acesso ao sistema](manual-images/01-login.png)

Após entrar, o painel apresenta atalhos e a navegação principal à esquerda. Use **Sair** para encerrar sua sessão.

![Painel inicial e navegação](manual-images/02-dashboard.png)

## 2. Preparar os cadastros

Antes de incluir alunos ou fichas, cadastre os dados nesta ordem:

1. **Cursos:** abra **Cursos**, informe o nome e selecione **Salvar curso**.
2. **Unidades curriculares:** abra **Unidades curriculares**, informe o nome, selecione o curso e informe a carga horária. O limite máximo de faltas é calculado automaticamente como 25% da carga horária.
3. **Turmas:** abra **Turmas**, informe o nome, o ano e o curso associado.

Os registros existentes aparecem na tabela abaixo do formulário. Use **Editar** para atualizar um registro. A exclusão pode ser impedida quando há dados vinculados.

Os cursos, unidades curriculares, turmas e alunos são particulares da conta que os cadastrou. Para criar fichas, use apenas os cadastros disponíveis na sua própria conta.

![Cadastro de cursos](manual-images/03-courses.png)

![Cadastro de unidades curriculares e limite de faltas](manual-images/04-units.png)

![Cadastro de turmas](manual-images/05-classes.png)

## 3. Cadastrar e consultar alunos

Em **Alunos**, é possível cadastrar um aluno por vez: informe o nome, selecione a turma e escolha **Salvar aluno**. Para consultar a lista, selecione o ano e a turma nos filtros e clique em **Buscar alunos**.

![Cadastro e consulta de alunos](manual-images/06-students.png)

### Importar uma planilha

1. Em **Alunos**, escolha **Importar planilha**.
2. Selecione a turma de destino e um arquivo `.csv` ou `.xlsx`.
3. A planilha deve estar em UTF-8 se for CSV, conter a coluna **nome** na primeira aba, ter no máximo 1.000 alunos e não exceder 5 MB.
4. Selecione **Validar planilha** e confira a prévia.
5. Se todos os registros estiverem válidos, escolha **Confirmar importação**. Se houver erros, corrija a planilha e envie-a novamente. Também é possível descartar a prévia.

![Importação de alunos](manual-images/07-import.png)

## 4. Criar e exportar uma ficha FIAP

1. Abra **Fichas FIAP** e selecione **Nova ficha**.
2. Escolha primeiro a **Turma**; isso carrega os alunos disponíveis.
3. Selecione o aluno e a unidade curricular. A data vem preenchida com o dia atual, e o docente é associado à conta conectada.
4. Preencha a média da classe, a nota do aluno e as horas/faltas atingidas. As notas devem ser números inteiros de 0 a 100. A carga horária e o limite máximo de faltas vêm da unidade curricular.
5. Preencha, se necessário, os campos de empresa e acompanhamento do aluno.
6. Selecione **Pré-visualizar ficha**. Revise as informações; escolha **Confirmar e salvar** para gravar a ficha ou **Descartar pré-visualização** para cancelá-la.

![Lista de fichas de avaliação](manual-images/08-fiaps.png)

![Preenchimento da nova ficha](manual-images/09-fiap-form.png)

![Revisão da ficha antes de salvar](manual-images/10-fiap-preview.png)

As fichas salvas ficam disponíveis em **Fichas FIAP** e são visíveis somente ao docente que as criou. Selecione **Abrir** para consultar uma ficha e, na tela de detalhes, escolha **Exportar PDF** para baixar o documento. As prévias não salvas expiram após 30 minutos.

## 5. Alterar sua senha

Com a sessão iniciada, selecione o ícone de configurações ao lado do seu nome, no rodapé da navegação. Informe a senha atual, digite a nova senha e confirme-a. A nova senha deve ter pelo menos 12 caracteres; as duas entradas precisam ser iguais.

![Configurações da conta para alterar a senha](manual-images/11-password-settings.png)

## Dicas

- Se as opções de aluno não aparecerem ao criar uma ficha, confirme se a turma escolhida já possui alunos cadastrados.
- Se não houver turmas ou unidades curriculares para selecionar, faça os cadastros correspondentes primeiro.
- Para problemas com a conta, procure a coordenação da sua unidade.
