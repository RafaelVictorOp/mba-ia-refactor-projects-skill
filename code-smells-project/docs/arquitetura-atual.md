# Arquitetura atual da API da loja

[app.py](../app.py) configura o Flask e registra o [Blueprint](../routes/__init__.py). No MVC desta API, o Blueprint representa a camada de rotas, os controllers produzem as respostas JSON e a camada Model reúne regras em `services/` e persistência em `repositories/`. Nas rotas protegidas, [auth.py](../auth.py) verifica a sessão, o papel e, quando aplicável, a titularidade antes de chamar o handler.

## Contextos HTTP e regras da aplicação

| Contexto | Controller | Onde ficam as regras |
| --- | --- | --- |
| Catálogo | [catalog.py](../controllers/catalog.py) | O [serviço de catálogo](../services/catalog.py) valida os dados e coordena criação, atualização e exclusão. O controller converte filtros da URL e delega leituras simples ao [repositório de produtos](../repositories/products.py). |
| Usuários | [users.py](../controllers/users.py) | O [serviço de usuários](../services/users.py) valida o cadastro. O [repositório de usuários](../repositories/users.py) persiste o usuário e seleciona os campos públicos para consulta. |
| Identidade | [identity.py](../controllers/identity.py) | O [serviço de usuários](../services/users.py) valida as credenciais e delega a autenticação ao repositório. O controller gerencia a sessão Flask e traduz o resultado em resposta HTTP. |
| Pedidos | [orders.py](../controllers/orders.py) | O [serviço de pedidos](../services/orders.py) valida titularidade, itens, estoque e status, coordena a gravação e dispara as notificações simuladas após persistir. O [repositório de pedidos](../repositories/orders.py) executa o SQL e monta as listagens. |
| Relatórios | [reports.py](../controllers/reports.py) | O [serviço de relatórios](../services/reports.py) calcula os descontos e os indicadores a partir do resumo do [repositório de relatórios](../repositories/reports.py). |
| Sistema | [system.py](../controllers/system.py) | A contagem administrativa usa uma consulta fixa no repositório de produtos. O health e o reset delegam a sondagem e a limpeza transacional a [database.py](../database.py). |

Os controllers leem dados da requisição, chamam o serviço ou a consulta e montam a resposta HTTP. Os serviços tratam regras e coordenam operações que podem envolver mais de um repositório. Transações, SQL e ciclo de vida da conexão ficam na camada de persistência. [errors.py](../errors.py) traduz erros de entrada e falhas internas em respostas HTTP.

## Exemplo: criar um pedido

1. `POST /pedidos` passa pela verificação de sessão. O controller lê o JSON e entrega os dados e o usuário autenticado ao serviço.
2. O serviço verifica o destinatário e a titularidade, valida os itens e confere o estoque disponível. Ao persistir, grava o pedido, os itens e a baixa de estoque na mesma transação.
3. Após a confirmação da transação, o serviço dispara uma notificação simulada. O controller devolve `201` com `pedido_id` e `total`. Uma recusa por titularidade retorna `403`; os erros de validação retornam `400`.

## Evidências

A suíte passou em 39 testes, incluindo a [validação HTTP](refactoring/validation-report.md#validação-dos-19-endpoints). A cobertura inclui titularidade antes de gravar pedidos, rejeição de credenciais malformadas e atualização de status com notificação. Consulte o [registro das regras nos serviços](refactoring/fase-3-refatoracao.md#revisão-posterior--regras-nos-serviços) e o [relatório de validação](refactoring/validation-report.md#revalidação-após-extrair-regras-para-os-serviços).
