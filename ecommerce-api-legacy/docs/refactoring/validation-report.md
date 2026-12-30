# Projeto 2 — Validação da segunda rodada

Em 29/12/2026, o projeto passou nos 13 testes locais e nas três chamadas HTTP pelo processo iniciado com `npm start`. A [auditoria](../../../reports/audit-project-2.md) e o [HLD](hld-as-is.md) descrevem o legado em d61895d. A segunda rodada começou em 1e37c1a com as alterações locais da primeira, sem commit intermediário. A skill permaneceu intacta.

## Comparação com a primeira rodada

| Verificação | Primeira rodada | Segunda rodada |
| --- | --- | --- |
| Estrutura | AppManager e módulos auxiliares | Routes, controllers, models, services, config e middlewares |
| Testes | 4 passaram, incluindo o comportamento de ignorar falha de auditoria | 13 passaram, incluindo rollback em caso de falha da auditoria |
| Boot | Entry point em loopback | Entry point em loopback e `npm start` em porta efêmera |
| Checkout | 400 para recusa, 404 para curso ausente, 200 para compra | Mantidos. Entrada malformada retorna 400 e falha de banco retorna 500 |
| Relatório e exclusão | Acesso público | 200 com token, 401 sem credencial válida, 503 se o servidor não tiver token |
| Consulta financeira | 10 consultas no cenário de três cursos e três matrículas | 1 consulta no mesmo cenário |
| Exclusão | ID órfão na matrícula | Chave estrangeira com referência nula, mantendo receita e aluno identificado como Unknown |

## Verificação individual

Os locais abaixo são relativos a `ecommerce-api-legacy/`. Cada resultado se limita ao fluxo testado.

| Achado | Correção e evidência |
| --- | --- |
| ARC-001 | `src/routes/index.js:5–12` e `src/middlewares/admin.js:1–16` protegem as duas rotas com um token administrativo. Testes com token válido, incorreto, ausente e servidor sem configuração. |
| ARC-002 | `src/app.js:1–33` monta a aplicação. `src/controllers/lms.js:21–37` coordena HTTP. Os models executam SQL sem Express. O AppManager foi removido. |
| ARC-003 | `src/config/index.js:1–9` carrega a configuração de ambiente. Credenciais literais e log de cartão removidos. Testes inspecionam a saída de sucesso e falha. Se houve exposição anterior de chaves reais, é necessário rotacioná-las. |
| ARC-004 | `src/services/password.js:1–10` usa scrypt assíncrono com salt aleatório individual. Sem senha, grava NULL. Testes confirmam hashes distintos para a mesma senha. O banco inicial também não contém senha padrão. |
| ARC-005 | `src/models/enrollments.js:5–15` grava matrícula, pagamento e auditoria na transação de `src/database.js:46–70`. Três testes induzem falhas separadamente e comprovam rollback e recuperação. Duas compras simultâneas mantiveram seus IDs e valores. |
| ARC-006 | `src/models/financialReport.js:1–28` faz uma consulta. Para várias tentativas seleciona o menor ID, em linha com a amostra anterior, que não garantia ordem. Apenas PAID entra na receita. Cursos e matrículas são ordenados por ID. |
| ARC-007 | `src/middlewares/errors.js:1–20` centraliza respostas e `src/routes/index.js:3–4` encaminha rejeições. Testes induzem falhas SQL nas três rotas, verificam 500 sem detalhe interno e confirmam recuperação. |
| ARC-008 | `src/controllers/lms.js:6–20` valida texto, e-mail, ID positivo, cartão simulado e senha opcional. Casos inválidos e JSON malformado falham antes da gravação. |
| ARC-009 | `src/database.js:3–20` habilita chaves estrangeiras e ON DELETE SET NULL. O teste confirma retenção, rejeição de referência inválida e PRAGMA foreign_key_check vazio. |
| ARC-010 | Removidos utils.js, contador e cache sem leitor identificado. `src/services/checkout.js:1–17` recebe o banco da aplicação. Os testes verificam os efeitos reais no SQLite. |

## Evidências de execução

Ambiente local com Node.js 22.23.5, Express 4.22.1 e sqlite3 5.1.7. Nenhuma dependência adicionada. Execute `npm test` conforme o [guia local](../../README.md). Os comandos de sintaxe com `node --check` passaram nas 13 fontes e nos 4 arquivos de teste. O projeto não define build ou lint.

Saída resumida dos testes e da verificação HTTP com banco descartável, sem credenciais

```text
# tests 13
# pass 13
# fail 0
POST checkout 200
DELETE users/2 200
GET admin/financial-report 200
```

Os [contratos HTTP](../../test/contracts.test.js) confirmaram matrículas 2 e 3, receitas iniciais de 997 e 0 e finais de 1994 e 497, inclusive depois da exclusão. O retorno de exclusão para ID ausente continua 200. Os demais testes cobrem [persistência](../../test/checkout.test.js), [erros e acesso](../../test/http.test.js) e [agregação](../../test/report.test.js).

## Limites e decisões

O cadastro de aluno continua fora da transação financeira para preservar a recusa e a reutilização por e-mail. Uma falha posterior também pode deixar esse cadastro. A mensagem legada de exclusão continua mencionando dados sujos apesar da correção de integridade. O token compartilhado não distingue administradores e o checkout não verifica a titularidade do e-mail. O simulador não processa cartões reais.

As operações são serializadas na conexão em memória, incluindo a derivação de senha de novos cadastros. Não foram avaliados carga sustentada, instalação limpa, serviços externos, revogação de segredos históricos ou implantação em produção. Não houve regressão observada fora das mudanças de contrato descritas nos cenários executados.
