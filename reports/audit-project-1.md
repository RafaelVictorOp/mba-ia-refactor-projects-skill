# Architecture Audit Report — code-smells-project

| Campo | Valor |
| --- | --- |
| Revisão | `feature/criacao-do-template-da-skill@4e47a2a`; dirty state preexistente fora das fontes da aplicação |
| Stack | Python 3.11.15; Flask 3.1.1; Flask-Cors 5.0.1; SQLite |
| Escopo | `app.py`, `controllers.py`, `database.py`, `models.py`, `README.md`, `requirements.txt` |
| Cobertura | 4 de 4 fontes elegíveis analisadas em L3/L4; manifesto e documentação analisados; infraestrutura da skill, gerados e projetos irmãos excluídos |
| Baseline | PASS — instalação exata, `py_compile`, boot e 13 smoke tests em cópia temporária; não existe suíte automatizada no projeto |

## Summary

CRITICAL: 5 | HIGH: 4 | MEDIUM: 2 | LOW: 1 | Total: 12

## Findings

### [CRITICAL] ARC-001 — Endpoint HTTP executa SQL arbitrário

- **Categoria:** AP-01 — Injeção de comando/SQL
- **Local:** `app.py:59-78`
- **Evidência:** o campo `sql` do JSON recebido é entregue diretamente a `cursor.execute`; consultas de leitura devolvem linhas e demais comandos fazem `commit`.
- **Impacto:** qualquer cliente alcançável pode ler, modificar ou apagar toda a base SQLite e obter erros internos.
- **Recomendação:** remover o endpoint do runtime normal; se uma capacidade administrativa for realmente necessária, substituí-la por operações fechadas, autenticadas e autorizadas.
- **Validação sugerida:** provar que SQL livre não é mais aceito e que as operações administrativas autorizadas preservam seus contratos explícitos.
- **Confiança:** Confirmado

### [CRITICAL] ARC-002 — Operações privilegiadas não têm autenticação nem autorização

- **Categoria:** AP-03 — Endpoint privilegiado sem controle
- **Local:** `app.py:11-30,47-78`
- **Evidência:** criação/alteração/exclusão de produtos, listagem de usuários e pedidos, atualização de status, relatório, reset e query são registrados sem guard; a baseline alcançou os endpoints administrativos sem credencial.
- **Impacto:** clientes anônimos podem alterar catálogo e pedidos, consultar dados e destruir a base.
- **Recomendação:** introduzir autenticação e autorização por papel na fronteira HTTP, com menor privilégio e negação por padrão.
- **Validação sugerida:** testes de matriz anônimo/cliente/admin para cada rota, verificando `401`/`403` e sucesso autorizado.
- **Confiança:** Confirmado

### [CRITICAL] ARC-003 — Entradas HTTP são interpoladas em SQL

- **Categoria:** AP-01 — Injeção de SQL
- **Local:** `models.py:43-61,105-130,285-300`
- **Evidência:** campos de produto e usuário, credenciais de login e filtros de busca compõem strings SQL executadas pelo SQLite; login e busca recebem diretamente valores externos.
- **Impacto:** permite contornar autenticação, extrair dados e alterar comandos; a causa também afeta operações de criação e atualização.
- **Recomendação:** parametrizar todos os valores SQL e manter composição dinâmica somente para fragmentos estruturais controlados.
- **Validação sugerida:** testes com aspas e payloads de injeção em login, busca, criação e atualização, além de regressão dos payloads válidos.
- **Confiança:** Confirmado

### [CRITICAL] ARC-004 — Senhas são persistidas em texto claro e devolvidas pela API

- **Categoria:** AP-06 — Senha/criptografia insegura
- **Local:** `database.py:27-33,75-83`; `models.py:72-120`
- **Evidência:** a coluna recebe senha sem hash, o seed contém credenciais literais, o login compara texto claro e os mapeamentos de listagem/detalhe incluem o campo de senha.
- **Impacto:** a rota pública de usuários expõe credenciais reutilizáveis; uma cópia do banco ou do repositório também revela senhas.
- **Recomendação:** usar hash de senha próprio para esse fim, nunca serializar o campo e substituir seeds por dados não sensíveis/configuração segura.
- **Validação sugerida:** confirmar hash no banco, autenticação válida/inválida e ausência de senha em todos os payloads.
- **Confiança:** Confirmado

### [CRITICAL] ARC-005 — Segredo de runtime está hardcoded e exposto no health check

- **Categoria:** AP-02 — Segredo ou credencial hardcoded
- **Local:** `app.py:6-9`; `controllers.py:264-290`
- **Evidência:** a aplicação configura uma chave literal e o health check devolve essa chave, além de sinalizar debug e detalhes internos.
- **Impacto:** consumidores obtêm material de assinatura/configuração e informações operacionais; a chave não pode ser rotacionada por ambiente com segurança.
- **Recomendação:** carregar segredo do ambiente com fail-fast, rotacionar o valor e reduzir o health check a sinais operacionais não sensíveis.
- **Validação sugerida:** verificar ausência do segredo no fonte e nas respostas, configuração externa obrigatória e contrato sanitizado de health.
- **Confiança:** Confirmado

### [HIGH] ARC-006 — Conexão SQLite global é compartilhada entre requisições

- **Categoria:** AP-08 — Estado global mutável/service locator
- **Local:** `database.py:4-11`
- **Evidência:** uma variável global guarda uma única conexão aberta com `check_same_thread=False`; controllers e models obtêm essa mesma instância.
- **Impacto:** transações e cursores de requisições diferentes podem interferir, os testes não isolam estado e o ciclo de vida da conexão não é controlado.
- **Recomendação:** usar conexão por contexto de aplicação/requisição e fechamento explícito, com dependência injetável nos repositórios.
- **Validação sugerida:** testes de isolamento entre requests, fechamento ao final e execução concorrente mínima.
- **Confiança:** Confirmado

### [HIGH] ARC-007 — Pedido multi-etapa não delimita rollback nem concorrência de estoque

- **Categoria:** AP-07 — Operação multi-etapa sem transação segura
- **Local:** `models.py:133-169`
- **Evidência:** o fluxo consulta estoque, insere pedido e itens e atualiza estoque antes de um `commit`, mas não abre uma unidade transacional explícita nem executa rollback em falha; a conexão é global.
- **Impacto:** uma exceção deixa a transação pendente na conexão compartilhada; duas requisições podem validar o mesmo estoque antes das atualizações.
- **Recomendação:** encapsular a operação em transação com rollback garantido e atualização condicional/controle de concorrência.
- **Validação sugerida:** falha injetada entre escritas deve deixar banco inalterado; pedidos concorrentes não podem produzir estoque negativo.
- **Confiança:** Confirmado

### [HIGH] ARC-008 — Módulo de dados concentra persistência, regras e apresentação de quatro domínios

- **Categoria:** AP-04/AP-13 — God Module e acoplamento concreto
- **Local:** `models.py:4-314`
- **Evidência:** o mesmo módulo executa SQL e mapeia respostas para produtos, usuários e pedidos, calcula relatório/desconto e implementa regras de estoque; todos dependem diretamente do `get_db` global.
- **Impacto:** mudanças de schema, regra ou payload se propagam pelo módulo e impedem testes unitários isolados.
- **Recomendação:** separar repositórios por agregado, casos de uso de pedido/relatório e mapeamento de representação, com composição explícita proporcional ao Flask.
- **Validação sugerida:** testes unitários dos casos de uso com doubles de repositório e testes de integração dos adapters SQLite.
- **Confiança:** Confirmado

### [HIGH] ARC-009 — Quantidades inválidas alteram total e estoque de forma incorreta

- **Categoria:** AP-10 — Validação ausente ou inconsistente
- **Local:** `controllers.py:188-203`; `models.py:137-166`
- **Evidência:** o pedido exige apenas lista não vazia; não valida estrutura, tipo nem quantidade positiva. Quantidade negativa reduz o total e a expressão de baixa aumenta o estoque.
- **Impacto:** entrada pública pode corromper totais e inventário mesmo sem explorar SQL.
- **Recomendação:** validar DTO do pedido na fronteira e reafirmar invariantes no caso de uso antes de qualquer escrita.
- **Validação sugerida:** rejeitar quantidade zero, negativa, não numérica, item incompleto e usuário/produto inexistente sem efeitos persistentes.
- **Confiança:** Confirmado

### [MEDIUM] ARC-010 — Montagem de pedidos faz N+1 e duplica a mesma regra

- **Categoria:** AP-09/AP-14 — N+1 e duplicação
- **Local:** `models.py:171-233`
- **Evidência:** cada pedido dispara consulta de itens e cada item dispara consulta de produto; o bloco completo aparece tanto na listagem por usuário quanto na listagem geral.
- **Impacto:** o número de queries cresce com pedidos e itens e qualquer mudança de payload precisa ser repetida em dois locais.
- **Recomendação:** buscar pedidos/itens/produtos em lote ou com joins e centralizar o mapeamento.
- **Validação sugerida:** comparar payloads e limitar a quantidade de queries para múltiplos pedidos/itens.
- **Confiança:** Confirmado

### [MEDIUM] ARC-011 — Tratamento disperso devolve detalhes internos como erro HTTP

- **Categoria:** AP-11 — Tratamento de erro disperso/genérico
- **Local:** `controllers.py:5-292`; `app.py:68-78`
- **Evidência:** handlers repetem `except Exception` e serializam `str(e)`; payload ausente ou tipo inválido pode virar `500` com mensagem interna.
- **Impacto:** contratos variam entre handlers, detalhes do SQLite/runtime vazam e erros de cliente são classificados como falha interna.
- **Recomendação:** definir erros de aplicação tipados e handlers Flask centrais, preservando os contratos observados onde não houver correção explicitamente aprovada.
- **Validação sugerida:** matriz de payloads inválidos e falhas de persistência, sem stack/detalhe interno nas respostas.
- **Confiança:** Confirmado

### [LOW] ARC-012 — Logs e notificações usam `print` sem estrutura ou correlação

- **Categoria:** AP-16 — Logging improvisado
- **Local:** `controllers.py:5-250`; `app.py:56,83-86`
- **Evidência:** operações, erros e notificações são escritos diretamente em stdout com concatenação e sem nível, contexto ou correlação.
- **Impacto:** diagnóstico e auditoria são frágeis; emails de usuário aparecem em logs de login e criação.
- **Recomendação:** usar o logger da aplicação com níveis, contexto mínimo e redaction; manter notificações atrás de uma porta explícita.
- **Validação sugerida:** captura de logs por nível, ausência de credenciais/dados desnecessários e correlação por request.
- **Confiança:** Confirmado

## Deprecated APIs

Nenhuma API ou dependência deprecated foi confirmada nas fontes e versões analisadas.

## Coverage and limitations

- **Analisados:** `app.py`, `controllers.py`, `models.py`, `database.py`, `README.md` e `requirements.txt`.
- **Parciais/pendentes:** nenhum componente elegível; consumidores externos não foram identificados.
- **Excluídos:** `.agents/`, `.github/`, `docs/refactoring/`, `reports/`, dependências, gerados, segredos e projetos irmãos.
- **Não verificado:** efeito real da conexão global sob carga concorrente; compatibilidade de clientes com autenticação futura; integrações externas reais não existem no escopo.
- **Descartados:** SQL injection no status do pedido não é alcançável pelo controller atual por causa da allowlist; criação de pedido possui `commit`, portanto o finding foi limitado à ausência de rollback/fronteira explícita.

## Proposed refactoring sequence

### Incremento 1 — Fixar contratos executáveis

- **Findings cobertos:** pré-requisito transversal para ARC-001 a ARC-012.
- **Arquivos previstos:** novos `tests/__init__.py`, `tests/support.py`, `tests/test_contracts.py`, `tests/test_security.py`, `tests/test_orders.py`.
- **Mudança:** transformar a baseline manual em testes de caracterização; casos inseguros entram como expectativas da correção, não como contratos a preservar.
- **Contrato preservado:** status e payloads atuais de root, produtos, login válido, pedidos, relatório e health não sensível.
- **Risco:** baixo; testes podem revelar dependência oculta de ordem/estado.
- **Validação:** `python -m unittest discover -s tests`; cada teste deve usar banco temporário isolado.
- **Rollback:** remover somente os arquivos de teste adicionados.

### Incremento 2 — Externalizar configuração e sanitizar health/debug

- **Findings cobertos:** ARC-005 e parte de ARC-012.
- **Arquivos previstos:** `app.py`, `controllers.py`, novo `config.py`, testes do incremento 1.
- **Mudança:** chave obrigatória por ambiente, debug configurável e health sem segredo, caminho, contagens ou flags internas; logger Flask substitui prints de boot.
- **Contrato preservado:** `GET /health` continua `200` com indicação de disponibilidade e versão; demais rotas permanecem iguais.
- **Mudança intencional:** campos sensíveis/internos deixam o payload de health.
- **Risco:** boot falhar onde a variável obrigatória não for configurada.
- **Validação:** teste de fail-fast, boot com configuração de teste e snapshot do health sanitizado.
- **Rollback:** reverter `config.py` e as alterações de configuração/health deste incremento.

### Incremento 3 — Remover SQL livre e parametrizar persistência

- **Findings cobertos:** ARC-001 e ARC-003.
- **Arquivos previstos:** `app.py`, `models.py`, testes de segurança e contratos.
- **Mudança:** retirar `/admin/query` do runtime e substituir concatenações de valores por parâmetros SQLite, inclusive filtros dinâmicos.
- **Contrato preservado:** operações válidas mantêm status, chaves e efeitos persistentes observados.
- **Mudança intencional:** `/admin/query` deixa de existir; aspas e payloads de injeção passam a ser dados/rejeitados sem executar SQL adicional.
- **Risco:** diferença de coerção para números e busca com caracteres `%`/`_`.
- **Validação:** regressão CRUD/login/busca e casos de injeção; comparação do banco antes/depois.
- **Rollback:** restaurar somente o roteamento e queries do incremento, mantendo os testes como detector de risco.

### Incremento 4 — Proteger identidade, credenciais e autorização

- **Findings cobertos:** ARC-002 e ARC-004.
- **Arquivos previstos:** `app.py`, `controllers.py`, `models.py`, `database.py`, novo `auth.py`, testes de segurança/contrato.
- **Mudança:** hash de senha com Werkzeug, serialização sem senha, login que também estabelece sessão, decorators de autenticação/papel e seed sem credenciais literais reutilizáveis. `/admin/reset-db` permanece apenas para admin.
- **Contrato preservado:** login válido mantém seu payload essencial; operações autorizadas preservam status/payload/efeitos.
- **Mudança intencional:** senha nunca é retornada; rotas protegidas respondem `401` para anônimo e `403` para papel insuficiente.
- **Risco:** clientes atuais não enviam sessão e dados legados podem conter senha em texto claro.
- **Validação:** matriz anônimo/cliente/admin e migração compatível de credencial legada no primeiro login, sem expor o valor.
- **Rollback:** remover guards/sessão e restaurar o serializer anterior apenas como unidade; não reverter hashes já persistidos sem backup isolado.

### Incremento 5 — Controlar conexão, transação e invariantes de pedido

- **Findings cobertos:** ARC-006, ARC-007 e ARC-009.
- **Arquivos previstos:** `database.py`, `models.py`, `app.py`, `controllers.py`, testes de pedidos.
- **Mudança:** conexão por contexto Flask com teardown; transação explícita com rollback; validação tipada de itens/quantidades e baixa condicional de estoque.
- **Contrato preservado:** pedido válido continua `201` com `pedido_id` e `total`, criando pedido/itens e reduzindo estoque uma vez.
- **Mudança intencional:** payload inválido passa a `400` sem efeito persistente; conflito de estoque concorrente recebe erro de domínio estável.
- **Risco:** diferenças de ciclo de vida em chamadas diretas fora do contexto Flask.
- **Validação:** falha injetada entre escritas, casos inválidos e teste concorrente mínimo sem estoque negativo.
- **Rollback:** restaurar adapter e fluxo anterior; usar somente bancos temporários nos testes para não exigir compensação de dados.

### Incremento 6 — Separar repositórios e casos de uso

- **Findings cobertos:** ARC-008.
- **Arquivos previstos:** `controllers.py`, `models.py`; novos `repositories/__init__.py`, `repositories/products.py`, `repositories/users.py`, `repositories/orders.py`, `services/__init__.py`, `services/orders.py`, `services/reports.py`.
- **Mudança:** mover SQL para repositórios por agregado e regras de pedido/relatório para services; controllers ficam responsáveis por HTTP e coordenação. `models.py` atua temporariamente como fachada e é removido ao final do incremento quando não houver imports.
- **Contrato preservado:** todas as rotas, status, payloads autorizados, regras de desconto e efeitos persistentes definidos nos incrementos anteriores.
- **Risco:** regressão de import/composição ou divergência no mapeamento de payload.
- **Validação:** testes unitários de services com doubles, integração dos repositórios SQLite e suíte completa.
- **Rollback:** restaurar a fachada `models.py` e imports dos controllers como uma única reversão.

### Incremento 7 — Eliminar N+1 e duplicação de pedidos

- **Findings cobertos:** ARC-010.
- **Arquivos previstos:** `repositories/orders.py`, testes de contratos/pedidos.
- **Mudança:** carregar pedidos, itens e nomes de produto em lote e centralizar o mapper usado nas duas listagens.
- **Contrato preservado:** ordem, campos e valores dos payloads de `GET /pedidos` e `GET /pedidos/usuario/<id>`.
- **Risco:** alteração involuntária de ordenação ou tratamento de produto ausente.
- **Validação:** igualdade de payload contra fixtures e contagem limitada de queries com múltiplos pedidos/itens.
- **Rollback:** restaurar apenas as consultas/mapeador anteriores no repositório de pedidos.

### Incremento 8 — Centralizar erros e logging

- **Findings cobertos:** ARC-011, ARC-012.
- **Arquivos previstos:** `app.py`, `controllers.py`, `auth.py`, `services/orders.py`, `services/reports.py`, novo `errors.py`, testes de contratos.
- **Mudança:** erros de aplicação tipados, handlers Flask centrais e logger estruturado com níveis/redaction; notificações simuladas ficam atrás de função explícita e testável.
- **Contrato preservado:** mensagens/status conhecidos para cenários já caracterizados, exceto remoção de detalhes internos em `500`.
- **Mudança intencional:** falhas internas retornam erro genérico estável e detalhes ficam somente no log sanitizado.
- **Risco:** alterar mensagens consumidas por clientes não identificados.
- **Validação:** matriz de erros, captura de logs e suíte completa sem dados sensíveis.
- **Rollback:** reverter handlers/logger e restaurar tratamento local deste incremento.

### Validação final e estratégia de rollback

- Executar instalação isolada, compilação, suíte completa, boot e os mesmos 13 smoke tests da baseline.
- Comparar rotas, status, payloads essenciais e efeitos no SQLite; registrar separadamente as mudanças intencionais de segurança acima.
- Cada incremento será inspecionado por diff e poderá ser revertido por patch próprio antes de avançar. Nenhum commit ou alteração fora desta lista está autorizado implicitamente.

## Phase gate

Nenhum arquivo-fonte foi modificado durante as Fases 1 e 2.
