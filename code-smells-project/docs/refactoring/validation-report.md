# Validação final da refatoração

**Resultado:** PASS para os critérios verificados localmente em 20/12/2026. Referência inicial em `4e47a2a` e código revalidado no worktree sobre `4479fab`.

| Verificação | Baseline da auditoria | Resultado final |
| --- | --- | --- |
| Dependências e sintaxe | Flask 3.1.1 e Flask-Cors 5.0.1, compilação aprovada | Mesmas versões em ambiente virtual, `compileall` e `git diff --check` aprovados |
| Suíte | Sem suíte automatizada na revisão inicial | 35 testes aprovados, sem falhas nem falhas esperadas |
| Inicialização e HTTP | Boot e 13 verificações registradas no checkpoint da auditoria | Inicialização de schema, duas cargas de demonstração, boot isolado e 14 verificações HTTP aprovados |
| Persistência | Pedido grava itens e reduz estoque | Criação por HTTP confirmou total, itens e baixa. Testes isolados verificaram rollback e disputa pela última unidade |
| Consultas de pedidos | Leituras adicionais por pedido e por item | Uma consulta por listagem, com ordem e fallback de produto excluído verificados |
| Falhas internas e logs | Tratamento repetido com detalhes do erro na resposta | Resposta 500 genérica, log com operação e classe do erro, e notificações simuladas como eventos |

## Mudanças de contrato

- A consulta administrativa de SQL livre foi removida. O reset exige papel de admin.
- A aplicação exige `SECRET_KEY`, com debug desligado por padrão. O health continua acessível e retorna apenas informações públicas.
- Login estabelece sessão nas operações protegidas. Os testes verificam respostas 401/403, papel e titularidade. Senhas ficam fora das respostas e novas credenciais usam hash. Contas comuns legadas migram no primeiro login válido.
- A carga de demonstração é explícita e o primeiro boot prepara o schema. Pedidos inválidos e atualizações de catálogo que violem a validação compartilhada recebem 400. Falhas internas inesperadas retornam JSON genérico.

## Rastreabilidade e limites

Os achados ARC-001 a ARC-012 têm correções e evidências mapeadas no [registro da Fase 3](fase-3-refatoracao.md). A sequência HTTP final cobre os fluxos centrais comparáveis à baseline e os novos contratos de autorização. O registro inicial informa 13 casos, sem especificação completa para uma repetição caso a caso.

Os testes usaram bancos descartáveis. A compatibilidade de consumidores externos com os cookies, a migração de um banco de produção e o comportamento sob carga prolongada permanecem sem verificação. A migração sob demanda implica que contas antigas que ainda não fizeram login podem continuar na representação legada até a migração.

## Revalidação após segmentar controllers

Os 19 registros no mapa do Flask, incluindo a rota estática, conservaram caminho, endpoint e métodos. PASS em 35 testes, compilação, inicialização pela CLI e verificações HTTP de health e catálogo com banco novo. Consulte a [revisão posterior da Fase 3](fase-3-refatoracao.md#revisão-posterior--controllers-por-contexto).

## Revalidação após extrair regras para os serviços

PASS em 38 testes, compilação do código e `git diff --check`. A suíte verificou os contratos dos controllers e as regras sem requisição HTTP para credenciais malformadas e pedido para outro titular. Um teste de integração confirmou que status inválido preserva o pedido e que uma atualização válida dispara a notificação simulada. Consulte o [registro da Fase 3](fase-3-refatoracao.md#revisão-posterior--regras-nos-serviços).

## Validação dos 19 endpoints

Em 29/12/2026, `python -B -m unittest discover` passou com Flask 3.1.1 e Flask-Cors 5.0.1. O [teste HTTP](../../tests/test_http.py) inicia um servidor local em porta dinâmica com banco descartável. O fluxo faz login, altera o catálogo, cria e aprova um pedido e confirma que o reset esvaziou o banco de teste. Abaixo está a saída sem cores.

```text
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET / HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /health HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /produtos HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /produtos/busca?q=Mouse HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "POST /usuarios HTTP/1.1" 201 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "POST /login HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /usuarios HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /usuarios/2 HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "POST /produtos HTTP/1.1" 201 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "PUT /produtos/11 HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /produtos/11 HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "DELETE /produtos/11 HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "POST /pedidos HTTP/1.1" 201 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "PUT /pedidos/1/status HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /pedidos HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /pedidos/usuario/2 HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "GET /relatorios/vendas HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "POST /admin/query HTTP/1.1" 200 -
127.0.0.1 - - [29/Dec/2026 22:40:38] "POST /admin/reset-db HTTP/1.1" 200 -
.......................
----------------------------------------------------------------------
Ran 39 tests in 12.887s

OK
```

Todos os caminhos e métodos originais responderam. Os contratos de segurança mudaram. A rota administrativa removida na primeira refatoração voltou somente para uma contagem predefinida de produtos. O [teste de segurança](../../tests/test_security.py) verifica recusas para cliente, acesso anônimo e consultas fora da operação permitida. A autenticação usa cookies. Clientes antigos que omitem a sessão ou enviam SQL livre precisam ser adaptados.
