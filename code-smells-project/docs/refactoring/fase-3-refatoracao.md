# Fase 3 — Refatoração e validação

**Status:** concluída após validação local. Após o Incremento 3, foram antecipadas as correções arquiteturais solicitadas na segunda verificação da Fase 2.

O [plano da auditoria](../../../reports/audit-project-1.md#proposed-refactoring-sequence) define a ordem das mudanças. Este registro acompanha a execução e a validação de cada incremento.

| Incremento | Status | Entrega ou verificação prevista |
| --- | --- | --- |
| 1. Caracterização | Concluído | Suíte automatizada com SQLite temporário por teste. |
| 2. Configuração e health | Concluído | Configuração externa, debug desativado por padrão e `/health` com campos públicos. |
| 3. Persistência SQL | Concluído | Rota de SQL livre removida e valores passados como parâmetros SQLite. |
| 4. Identidade e autorização | Concluído | Sessão, autorização por papel e titular, credenciais com hash e migração no login. |
| 5. Conexão e transações | Concluído | Validação de itens, rollback e disputa concorrente pelo estoque verificados. |
| 6. Repositórios e serviços | Concluído | Separação por domínio revalidada pela suíte de integração e pelo teste isolado da regra de desconto. |
| 7. Consultas de pedidos | Concluído | Uma consulta por listagem e montagem compartilhada. |
| 8. Erros e logging | Concluído | Falhas internas centralizadas, logs sanitizados e notificações simuladas por funções explícitas. |

## Incremento 1 — Evidências

Os [testes de caracterização](../../tests/test_contracts.py) registram os contratos observáveis da API para detectar regressões. Os [testes de pedidos](../../tests/test_orders.py) verificam respostas e efeitos persistentes em bancos descartáveis.

O checkpoint registra 15 testes executados com `python -m unittest discover -s tests -v`, com 11 aprovados e 4 falhas esperadas ligadas a correções de segurança pendentes. A compilação passou. Esses resultados são do Incremento 1.

## Incremento 2 — Configuração e health

- A configuração em [config.py](../../config.py) exige `SECRET_KEY` no ambiente. O comando `python app.py` habilita debug em localhost quando configurado. O [README](../../README.md) documenta a inicialização.
- O controller de health mantém `200` com `status`, `database` e `versao`. Se o SQLite falhar, retorna `500` com `{"status":"erro"}` e registra uma mensagem genérica.
- Validação em 2026-12-20. Passaram 13 testes selecionados. O boot em diretório temporário confirmou a resposta HTTP do health e o debug desligado por padrão. Sem chave, a inicialização falhou antes de criar o banco. A ativação da opção de debug também foi verificada.
- Achados tratados neste incremento. ARC-005 e a parte de boot de ARC-012.

## Incremento 3 — Persistência SQL

- A rota `POST /admin/query` foi removida de [app.py](../../app.py). Naquele incremento, as operações em `models.py` passaram a usar parâmetros SQLite. Na revisão seguinte foram movidas para os repositórios.
- Validação em 2026-12-20. Passaram 15 testes selecionados com Flask 3.1.1 e Flask-Cors 5.0.1, incluindo ausência da rota, catálogo, login, pedidos, relatório, health e busca com apóstrofo. A compilação e `git diff --check` passaram. A verificação da listagem de usuários fica para o Incremento 4.
- Achados tratados neste incremento. ARC-001 e ARC-003.

## Correções da segunda verificação arquitetural

- O health delega a verificação de disponibilidade e o reset delega a limpeza transacional. A conexão SQLite pertence ao contexto Flask e é fechada no teardown.
- Os [repositórios](../../repositories/) concentram SQL por domínio. Os [serviços](../../services/) cuidam da validação de produtos, da coordenação do pedido e do cálculo do relatório. A criação de pedido considera a soma das quantidades por produto antes da gravação.
- O boot inicializa o schema vazio. A carga de demonstração passou a ser explícita e idempotente. Consulte os comandos no [README](../../README.md).
- POST e PUT de produto agora aplicam as mesmas regras. Atualizações com nome curto, longo demais ou categoria inválida passam a retornar HTTP 400.
- Nessa rodada histórica, 20 dos 21 testes passaram. A falha esperada de exposição de senha foi corrigida e validada no Incremento 4. A inicialização por CLI e a execução do seed duas vezes também passaram.

## Incremento 4 — Identidade e autorização

- **ARC-002.** `POST /login` manteve o JSON de sucesso e passou a emitir uma sessão Flask. A política consulta o papel atual no banco e exige sessão válida nas rotas protegidas. Sessão ausente ou inválida recebe `401`. Papel insuficiente, acesso a outro titular pelo cliente ou origem diferente em escrita autenticada recebem `403`. O reset é exclusivo de admin. [Rotas](../../app.py) e [política de acesso](../../auth.py).
- **ARC-004.** A listagem e o detalhe de usuários selecionam apenas campos públicos. Cadastro e seed gravam hash do Werkzeug. Para contas comuns em bases antigas, o primeiro login válido grava o hash e limpa a coluna legada. A atualização é condicional para tolerar logins simultâneos. As senhas publicadas das três contas do seed anterior são invalidadas ao preparar o schema. O seed pode reativá-las com senhas novas fornecidas pelo operador, mantendo os IDs. [Repositório](../../repositories/users.py), [schema](../../schema.py) e [seed](../../seed.py).
- **PASS.** Os 27 testes passaram com Flask 3.1.1 e Flask-Cors 5.0.1. A suíte cobriu contas novas e legadas, a matriz anônimo/cliente/admin, a ausência de senhas nas respostas e os contratos de catálogo, pedidos e relatório. A compilação e a inspeção de whitespace também passaram. [Testes de segurança](../../tests/test_security.py).
- **PASS.** Em diretório descartável, passaram `flask --app app init-db`, duas execuções do seed e o boot por Flask CLI. O smoke HTTP confirmou health, catálogo, login com cookie, permissões, pedido com baixa de estoque, mudança de status, relatório e reset com invalidação da sessão.
- **NÃO VERIFICADO.** Compatibilidade de consumidores externos com a sessão. A migração de um banco de produção não foi executada. Contas comuns de bases antigas migram conforme fazem login. [Instruções](../../README.md#login-e-permissões).

## Incrementos 5 e 6 — Transações e separação por domínio

- Pedidos rejeitam estruturas e itens inválidos com HTTP 400. A transação SQLite reverte o pedido, os itens e a baixa de estoque se uma escrita falhar. Com duas conexões e uma unidade, apenas um pedido foi confirmado e o estoque final foi zero.
- A separação entregue na revisão arquitetural passou na suíte de integração de catálogo, pedidos e relatórios. As faixas de desconto são testadas sem conexão com o banco.
- PASS em 30 testes com as dependências declaradas. Evidências em [test_orders.py](../../tests/test_orders.py) e [test_architecture.py](../../tests/test_architecture.py).

## Incremento 7 — Listagem de pedidos

As duas listagens usam um único SELECT com LEFT JOIN em [repositories/orders.py](../../repositories/orders.py). A ordenação por ID de pedido e de item é explícita. O teste confirma uma consulta por listagem, igualdade do pedido retornado nos dois fluxos e o nome `Desconhecido` quando o produto foi removido. PASS em 8 testes de pedidos.

## Incremento 8 — Erros e logging

[errors.py](../../errors.py) centraliza erros de entrada e falhas internas. Respostas 500 inesperadas são genéricas. O log registra o endpoint e a classe do erro sem incluir a mensagem da exceção ou os dados enviados. Erros HTTP de roteamento preservam o status e os cabeçalhos. Filtros de preço inválidos passam a retornar 400. As [notificações simuladas](../../notifications.py) têm funções explícitas e usam eventos de log. Os testes cobrem resposta e log sanitizados, roteamento, validação e despacho de notificação após gravar o pedido.

## Validação final e encerramento

PASS em 35 testes e 14 verificações HTTP em uma instância Flask isolada. A comparação com a baseline, as mudanças intencionais e os limites constam no [relatório de validação](validation-report.md). O [estado do workflow](workflow-state.md) mantém os checkpoints históricos.

## Revisão posterior — Controllers por contexto

O módulo único `controllers.py` foi substituído pelo pacote [controllers](../../controllers/), com módulos de catálogo, usuários, identidade, pedidos, relatórios e sistema. Os handlers de health e reset estão no contexto de sistema. [app.py](../../app.py) ficou na raiz da aplicação, preservando o conteúdo do ponto de entrada encontrado em `tests/app.py` e compondo rotas, permissões e configuração.

PASS na comparação dos 19 registros do mapa Flask, contando a rota estática. Caminhos, nomes internos e métodos são idênticos aos anteriores à segmentação. Os 35 testes, a compilação, o boot pela CLI, o health e a leitura do catálogo em banco vazio também passaram.

## Revisão posterior — Regras nos serviços

- [Catálogo](../../services/catalog.py) passou a coordenar validação e persistência na criação e edição, além de tratar a existência do produto na atualização e exclusão.
- [Usuários e identidade](../../services/users.py) passaram a validar cadastro e credenciais no serviço. A política de titularidade é compartilhada com o guard HTTP. O controller de identidade continua responsável por abrir ou limpar a sessão.
- [Pedidos](../../services/orders.py) passou a validar o destinatário, a titularidade e os status aceitos, além de disparar as notificações simuladas após persistir. A verificação de estoque e a transação permanecem no serviço. O controller traduz a recusa em 403 e as validações em 400.
- Relatórios já delegavam as regras ao serviço. O contexto de sistema delega operações de infraestrutura. Conversão de filtros da URL e serialização das respostas permanecem na camada HTTP.
- PASS em 38 testes, incluindo bloqueio antes de persistir pedido para outro titular, rejeição de credenciais malformadas antes de consultar o repositório e atualização de status com notificação. Compilação e `git diff --check` aprovados.

## Revisão de entrega do projeto 1

O Blueprint em `routes/` passou a registrar as rotas. A operação removida no incremento 3 voltou em formato restrito a uma contagem predefinida para administradores. O repositório executa uma instrução constante e o texto da requisição nunca chega ao SQLite. A [validação HTTP](validation-report.md#validação-dos-19-endpoints) cobre os 19 pares de método e caminho. Os registros anteriores descrevem as etapas intermediárias.
