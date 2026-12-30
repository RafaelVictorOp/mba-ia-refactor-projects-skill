# LMS API — Projeto 2

API de demonstração em Node.js, Express 4 e SQLite em memória. A cada inicialização o banco é recriado com dois cursos e uma matrícula. Use somente dados fictícios.

## Execução local

Testado com Node.js 22.23.5. Na pasta `ecommerce-api-legacy`, execute em Bash

```bash
npm ci
npm test
export ADMIN_TOKEN="$(node -p "require('node:crypto').randomBytes(32).toString('hex')")"
npm start
```

A porta padrão é 3000. Use `PORT` para alterá-la. O token administrativo é compartilhado pelas duas operações restritas. Gere um valor aleatório e mantenha-o fora do repositório. A configuração aceita entre 32 e 256 caracteres alfanuméricos ou os símbolos `._~-`. Sem token configurado, a aplicação inicia e bloqueia as operações administrativas com 503. Com o servidor configurado, credenciais ausentes ou inválidas retornam 401.

## Requisições

Os exemplos abaixo pressupõem um cliente com o mesmo `ADMIN_TOKEN` do servidor. No [api.http](api.http), o REST Client lê a variável do ambiente do editor. Se necessário, inicie o editor pelo terminal que exportou a variável.

```bash
curl -i http://localhost:3000/api/checkout \
  -H 'Content-Type: application/json' \
  -d '{"usr":"Ana","eml":"ana@example.test","c_id":2,"card":"4-test"}'

curl -i http://localhost:3000/api/admin/financial-report \
  -H "Authorization: Bearer $ADMIN_TOKEN"

curl -i -X DELETE http://localhost:3000/api/users/2 \
  -H "Authorization: Bearer $ADMIN_TOKEN"
```

O checkout público simula aprovação quando o campo `card` começa com 4. A recusa mantém o cadastro do aluno. O campo `pwd` é opcional e a API não oferece login de alunos. O e-mail associa a compra ao cadastro existente sem comprovar titularidade. Não use cartões ou credenciais reais.

A exclusão preserva as matrículas e os pagamentos, limpa a referência ao aluno e mostra `Unknown` no relatório. Por compatibilidade, a mensagem de exclusão ainda é a do legado, inclusive para um ID ausente.

## Arquitetura

- `src/app.js` inicializa a aplicação, combina as dependências e monta as rotas.
- `src/routes` e `src/controllers` recebem as requisições e produzem respostas HTTP.
- `src/services` cuida do checkout e da derivação de senhas.
- `src/models` concentra as consultas e gravações. `src/database.js` cria o banco e controla transações.
- `src/config` e `src/middlewares` concentram configuração, acesso administrativo e tratamento de erros.

Consulte a [auditoria original](../reports/audit-project-2.md) e o [relatório de validação](docs/refactoring/validation-report.md).
