# HLD — As-Is | code-smells-project

| Campo | Valor |
| --- | --- |
| Projeto | code-smells-project |
| Data da análise | 2026-12-12 |
| Revisão analisada | `feature/criacao-do-template-da-skill@4e47a2a`; repositório pai com alterações locais preexistentes |
| Status | Parcial — estrutura validada estaticamente; runtime ainda não verificado |
| Escopo | `app.py`, `controllers.py`, `database.py`, `models.py`, `README.md`, `requirements.txt` |
| Discovery | [project-discovery.json](./project-discovery.json) |

## 1. Visão geral do sistema

- **Propósito:** API HTTP de e-commerce para catálogo, usuários, pedidos e relatório de vendas (`README.md:3`, `app.py:11-30`).
- **Funcionalidades principais:** CRUD e busca de produtos, criação e consulta de usuários, login, criação e acompanhamento de pedidos, relatório e health check.
- **Atores e consumidores:** clientes HTTP não identificados; usuários de tipo cliente e admin existem no schema (`database.py:27-33`).
- **Limites:** processo Flask único e banco SQLite local. Não há integração externa real confirmada; notificações são impressas em stdout (`controllers.py:208-210,247-250`).

## 2. Stack tecnológica

| Categoria | Tecnologia e versão | Evidência |
| --- | --- | --- |
| Linguagem | Python 3.11.15 observado no ambiente | `python --version` |
| Framework | Flask 3.1.1 e Flask-Cors 5.0.1 declarados | `requirements.txt:1-2` |
| Persistência | SQLite pela biblioteca padrão `sqlite3` | `database.py:1-11` |
| Runtime e build | Execução direta com Python; sem etapa de build identificada | `README.md:5-12` |
| Testes | Nenhum framework ou suíte localizado | busca por convenções de testes no escopo |

O ambiente global observado contém Flask 3.0.0 e Flask-Cors 4.0.0; o comportamento com as versões declaradas permanece não verificado.

## 3. Arquitetura atual

- **Estilo:** monolito Flask com camadas informais.
- **Confiança:** confirmado por imports e chamadas diretas.
- **Justificativa:** `app.py` registra handlers de `controllers.py`; controllers chamam `models.py`; models e alguns handlers acessam `database.py`; `database.py` mantém uma conexão SQLite global.
- **Ponto de entrada:** `app.py:80-88`; rotas em `app.py:11-30,32-60`.

```mermaid
flowchart LR
    HTTP[Cliente HTTP] --> APP[app.py]
    APP --> CTRL[controllers.py]
    APP --> DB[database.py]
    CTRL --> MODEL[models.py]
    CTRL --> DB
    MODEL --> DB
    DB --> SQLITE[(loja.db)]
    CTRL --> STDOUT[stdout: notificações simuladas]
```

## 4. Estrutura do projeto

| Módulo | Responsabilidade atual | Arquivo |
| --- | --- | --- |
| Aplicação/roteamento | Configuração Flask, rotas, handlers administrativos e boot | `app.py` |
| Entrada e coordenação | Request/response, validações, chamadas de modelo e logs/notificações | `controllers.py` |
| Dados e regras | SQL, mapeamento de registros, pedido e relatório | `models.py` |
| Infraestrutura local | Conexão, schema e seed SQLite | `database.py` |

## 5. Componentes principais

| ID | Componente | Responsabilidade atual | Localização | Dependências diretas |
| --- | --- | --- | --- | --- |
| CMP-01 | Aplicação Flask | Configuração, roteamento, admin e boot | `app.py:1-88` | Flask, CMP-02, CMP-04 |
| CMP-02 | Controllers | Entrada HTTP, validação, coordenação e JSON | `controllers.py:1-292` | Flask, CMP-03, CMP-04 |
| CMP-03 | Models | Persistência e parte das regras de negócio | `models.py:1-314` | CMP-04 |
| CMP-04 | Database | Conexão global, schema e seed | `database.py:1-86` | sqlite3, `loja.db` |

### 5.1. Mapeamento das responsabilidades MVC

| Responsabilidade | Implementação existente | Evidência | Situação |
| --- | --- | --- | --- |
| Model — dados e regras | `models.py` e parte de `database.py` | `models.py:4-314`, `database.py:7-86` | Misturada entre SQL, mapeamento e regras |
| View — representação HTTP | `jsonify` nos handlers | `controllers.py:5-292`, `app.py:32-78` | Misturada aos controllers/handlers |
| Controller — entrada e coordenação | `controllers.py` e handlers administrativos em `app.py` | `controllers.py:5-292`, `app.py:47-78` | Misturada com validação, apresentação e acesso direto ao banco |

## 6. Fluxos de execução

### 6.1. Criação de pedido

- **Gatilho:** `POST /pedidos` (`app.py:23`).
- **Resultado:** valida request, calcula total, cria pedido e itens, reduz estoque, faz commit e imprime notificações; responde `201` ou erro (`controllers.py:188-220`, `models.py:133-169`).
- **Efeito persistente:** escrita coordenada em `pedidos`, `itens_pedido` e `produtos`.

```mermaid
sequenceDiagram
    participant H as Flask
    participant C as controllers.criar_pedido
    participant M as models.criar_pedido
    participant D as SQLite
    H->>C: POST /pedidos
    C->>C: valida payload
    C->>M: usuario_id, itens
    M->>D: consulta produtos/estoque
    M->>D: insere pedido e itens
    M->>D: reduz estoque e commit
    M-->>C: pedido_id e total
    C-->>H: JSON 201
```

### 6.2. Consulta de produtos

- **Gatilho:** `GET /produtos` (`app.py:11`).
- **Resultado:** controller solicita todos os produtos, model executa SQL e mapeia registros, controller serializa JSON `200` (`controllers.py:5-12`, `models.py:4-22`).

### 6.3. Login

- **Gatilho:** `POST /login` (`app.py:21`).
- **Resultado:** valida presença de email/senha, consulta usuário e retorna `200` ou `401` (`controllers.py:167-186`, `models.py:105-120`).

## 7. Dependências arquiteturais

| Origem | Destino | Tipo | Evidência | Confiança |
| --- | --- | --- | --- | --- |
| `app.py` | `controllers.py` | import e callbacks de rota | `app.py:3,11-30` | Confirmado |
| `app.py` | `database.py` | import e chamada direta | `app.py:4,49,66,82` | Confirmado |
| `controllers.py` | `models.py` | import e chamadas diretas | `controllers.py:2,7-259` | Confirmado |
| `controllers.py` | `database.py` | import e health check | `controllers.py:3,264-274` | Confirmado |
| `models.py` | `database.py` | import e chamadas diretas | `models.py:1,4-314` | Confirmado |

- **Composição/injeção:** módulos importados diretamente; não há injeção de dependências identificada.
- **Estado compartilhado:** `database.py:4-10` mantém conexão global reutilizada.
- **Ciclos:** não identificados na leitura estática dos quatro módulos.

## 8. Persistência e integrações externas

| Recurso | Finalidade | Responsável | Evidência |
| --- | --- | --- | --- |
| SQLite `loja.db` | Produtos, usuários, pedidos e itens | `database.py`, `models.py` | `database.py:5-53`, `models.py:4-314` |
| stdout | Simular email, SMS, push e notificações | `controllers.py` | `controllers.py:208-210,247-250` |

- **Configuração:** caminho relativo do banco e conexão são definidos em `database.py:4-10`; a aplicação inicializa o banco no boot (`app.py:80-82`).
- **Fronteira transacional observada:** a criação de pedido conclui todas as escritas com um único `commit` (`models.py:133-169`). As demais mutações fazem commit por operação.

## 9. Build, execução e testes

| Operação | Comando identificado | Evidência | Estado |
| --- | --- | --- | --- |
| Dependências | `pip install -r requirements.txt` | `README.md:5-10` | Não executado |
| Build/checagem | Nenhum comando documentado | escopo analisado | Não verificado |
| Execução | `python app.py` | `README.md:5-12`, `app.py:80-88` | Não executado |
| Testes | Nenhum comando/suíte localizado | busca no escopo | Não verificado |

- **Pré-requisitos:** Python e dependências do manifesto; porta 5000 disponível; escrita no diretório de execução para o SQLite.
- **Estratégia de baseline:** cópia temporária e ambiente virtual isolado com as versões declaradas, seguida de compilação, boot e smoke tests seguros.

## 10. Cobertura e pontos de investigação

| Módulo | Estado | Próxima investigação |
| --- | --- | --- |
| `app.py` | Analisado em L3 | Auditar configuração e handlers administrativos |
| `controllers.py` | Analisado em L3 | Auditar contratos HTTP, segurança e responsabilidades |
| `models.py` | Analisado em L3 | Auditar SQL, transações, regras e duplicação |
| `database.py` | Analisado em L3 | Auditar configuração, schema, dados iniciais e ciclo de vida |
| `README.md`, `requirements.txt` | Analisados | Comparar documentação com baseline executada |
| `.agents/`, `.github/`, projetos irmãos | Excluídos | Fora do escopo da aplicação |

| ID | Observação ou hipótese | Evidência inicial | O que verificar |
| --- | --- | --- | --- |
| INV-01 | Há construção dinâmica de SQL | `models.py:28,47-50,109-110,285-299` | Confirmar explorabilidade, alcance e severidade |
| INV-02 | Respostas podem expor campos sensíveis | `models.py:72-103`, `controllers.py:128-144` | Confirmar payloads na baseline |
| INV-03 | Há endpoints administrativos no mesmo processo | `app.py:47-78` | Confirmar exposição, autenticação e impacto |
| INV-04 | Camadas têm responsabilidades misturadas | `app.py:47-78`, `controllers.py:5-292`, `models.py:4-314` | Cruzar com catálogo de anti-patterns |

- **Exclusões:** infraestrutura da skill, projetos irmãos, dependências, artefatos gerados e segredos.
- **Lacunas:** boot, contratos reais dos endpoints e efeitos persistentes ainda não foram executados; ausência de clientes externos impede confirmar consumidores.
