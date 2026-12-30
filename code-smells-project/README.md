# API de e-commerce em Flask

Projeto 1 do [desafio de refatoração arquitetural](../README.md#projeto-1--api-de-e-commerce-em-flask). A API gerencia produtos, usuários, pedidos e relatórios de vendas. Usa Python, Flask 3.1.1, Flask-Cors 5.0.1 e SQLite.

[Executar localmente](#executar-localmente) · [Testar a API](#testar-a-api) · [Consultar rotas](#rotas-e-permissões) · [Ver a auditoria](../reports/audit-project-1.md)

## Executar localmente

Use Python 3.11 com `venv` e `pip`. Os exemplos usam Bash e partem do diretório `code-smells-project/`. O Codex só é necessário para executar a skill.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
export HOST=127.0.0.1
export DATABASE="$PWD/.venv/demo.db"
python -m seed
python app.py
```

Abra [http://127.0.0.1:5000/health](http://127.0.0.1:5000/health). Com o banco disponível, a API responde com HTTP 200 e os seguintes campos.

```json
{"status":"ok","database":"connected","versao":"1.0.0"}
```

O exemplo cria um **banco de demonstração descartável** em `.venv/demo.db`, separado de `loja.db`. A carga adiciona dez produtos em um banco novo. Para começar com o catálogo vazio, omita `python -m seed` na primeira execução. O comando `python app.py` cria as tabelas automaticamente. Se usar Flask CLI ou WSGI, execute `flask --app app init-db` antes de iniciar o servidor.

## Testar a API

Em outro terminal, execute o exemplo com `curl` e Python 3. Ele busca um produto, cadastra um cliente com credenciais aleatórias, faz login e cria um pedido. Use o banco de demonstração com estoque disponível. **Cada execução cria uma conta e consome uma unidade do produto.**

```bash
base=http://127.0.0.1:5000
cookie=$(mktemp)
produto=$(curl -fsS "$base/produtos/busca?q=Mouse" |
  python3 -c 'import json,sys; print(json.load(sys.stdin)["dados"][0]["id"])')

conta=$(python3 -c 'import json,secrets; print(json.dumps({
    "nome": "Ana", "email": secrets.token_hex(8) + "@example.org",
    "senha": secrets.token_urlsafe(24)
}))')
usuario=$(curl -fsS -H 'Content-Type: application/json' -d "$conta" "$base/usuarios" |
  python3 -c 'import json,sys; print(json.load(sys.stdin)["dados"]["id"])')

curl -fsS -c "$cookie" -H 'Content-Type: application/json' -d "$conta" "$base/login"
curl -fsS -b "$cookie" -H 'Content-Type: application/json' \
  -d "{\"usuario_id\":$usuario,\"itens\":[{\"produto_id\":$produto,\"quantidade\":1}]}" \
  "$base/pedidos"
curl -fsS -b "$cookie" "$base/pedidos/usuario/$usuario"
rm -f "$cookie"
unset conta
```

O login grava o cookie de sessão com `-c`. As chamadas seguintes enviam esse cookie com `-b`. A criação do pedido retorna HTTP 201 com `dados.pedido_id` e `dados.total`. A listagem deve mostrar o pedido com status `pendente`.

## Rotas e permissões

O [Blueprint](routes/__init__.py) registra 19 combinações de método e caminho. Nas rotas do titular, o cliente só pode acessar seus próprios dados. O administrador pode operar em nome de qualquer usuário.

| Método | Caminho | Acesso | Operação |
|---|---|---|---|
| GET | `/` | Público | Consultar versão e recursos |
| GET | `/health` | Público | Verificar API e banco |
| GET | `/produtos` | Público | Listar produtos |
| GET | `/produtos/busca` | Público | Filtrar por `q`, `categoria`, `preco_min` e `preco_max` |
| GET | `/produtos/<id>` | Público | Consultar produto |
| POST | `/produtos` | Admin | Criar produto |
| PUT | `/produtos/<id>` | Admin | Atualizar produto |
| DELETE | `/produtos/<id>` | Admin | Excluir produto |
| POST | `/usuarios` | Público | Cadastrar cliente com `nome`, `email` e `senha` |
| POST | `/login` | Público | Iniciar sessão com `email` e `senha` |
| GET | `/usuarios` | Admin | Listar usuários |
| GET | `/usuarios/<id>` | Titular ou admin | Consultar usuário |
| POST | `/pedidos` | Titular ou admin | Criar pedido para o `usuario_id` informado |
| GET | `/pedidos` | Admin | Listar todos os pedidos |
| GET | `/pedidos/usuario/<usuario_id>` | Titular ou admin | Consultar pedidos de um usuário |
| PUT | `/pedidos/<pedido_id>/status` | Admin | Alterar o status |
| GET | `/relatorios/vendas` | Admin | Consultar indicadores de vendas |
| POST | `/admin/query` | Admin | Contar produtos |
| POST | `/admin/reset-db` | Admin | **Apagar usuários, produtos, pedidos e itens** |

A API retorna `401` quando falta uma sessão válida e `403` quando o perfil ou a titularidade impede a operação. No navegador, faça login e envie alterações autenticadas a partir da mesma origem da API.

- **Produtos** exigem `nome`, `preco` e `estoque` tanto na criação quanto na atualização. Os campos `descricao` e `categoria` são opcionais.
- **Pedidos** aceitam os estados `pendente`, `aprovado`, `enviado`, `entregue` e `cancelado`.
- **Consulta administrativa** aceita apenas a operação `{"sql":"SELECT COUNT(*) FROM produtos"}`. O servidor executa uma consulta fixa e rejeita outros comandos com `400`. SQL livre foi desativado na refatoração.

## Configuração e dados de demonstração

| Variável | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | Obrigatória | Assina a sessão. Use uma chave privada e estável por ambiente. Gerar outra invalida as sessões anteriores. |
| `DATABASE` | `loja.db` | Caminho do SQLite usado pela API, pela CLI e pelo seed |
| `HOST` | `0.0.0.0` | Endereço do servidor iniciado por `python app.py` |
| `PORT` | `5000` | Porta do servidor |
| `FLASK_DEBUG` | Desativado | Com `1`, habilita debug local e força `127.0.0.1` |
| `SESSION_COOKIE_SECURE` | Desativado | Use `1` em HTTPS para restringir o envio do cookie |

Para criar contas de demonstração, defina as variáveis desejadas antes de executar `python -m seed` no mesmo terminal em que configurou `DATABASE`. Por exemplo, para criar o administrador sem registrar a senha no histórico do Bash, interrompa o servidor com Ctrl+C e execute o bloco abaixo.

```bash
read -rsp 'Senha do administrador de demonstração: ' senha_admin
echo
DEMO_ADMIN_PASSWORD="$senha_admin" python -m seed
unset senha_admin
python app.py
```

| Variável | Conta | Perfil |
|---|---|---|
| `DEMO_ADMIN_PASSWORD` | `admin@loja.com` | Admin |
| `DEMO_JOAO_PASSWORD` | `joao@email.com` | Cliente |
| `DEMO_MARIA_PASSWORD` | `maria@email.com` | Cliente |

Repetir a carga preserva senhas já configuradas. Em bancos legados, a inicialização prepara a migração. A senha de uma conta comum é convertida em hash no primeiro login válido. As três contas de demonstração antigas perdem as senhas publicadas no legado e podem ser reativadas pelo seed sem alterar seus IDs.

## Testes automatizados

Com o ambiente virtual ativo, execute um dos comandos abaixo. Os testes usam bancos temporários próprios e iniciam o servidor HTTP quando necessário. O teste de reset atua apenas no banco descartável.

```bash
python -m unittest discover        # Suíte completa
python -m unittest tests.test_http # Fluxo HTTP pelas 19 rotas
```

Na [validação registrada](docs/refactoring/validation-report.md#validação-dos-19-endpoints), os 39 testes passaram. A suíte cobre também autorização, validação, rollback de pedidos e concorrência pela última unidade do estoque.

## Arquitetura e auditoria

O legado concentrava a API em quatro arquivos Python. Hoje, [app.py](app.py) configura o Flask e registra as [rotas](routes/__init__.py). Os [controllers](controllers/) recebem os dados HTTP e montam as respostas JSON. Na camada Model, os [serviços](services/) aplicam as regras de negócio e os [repositórios](repositories/) acessam o SQLite. [auth.py](auth.py) controla o acesso e [errors.py](errors.py) centraliza os erros.

A [auditoria original](../reports/audit-project-1.md) registrou 12 achados, sendo 5 críticos, 4 altos, 2 médios e 1 baixo. Consulte a [arquitetura atual](docs/arquitetura-atual.md) e o [histórico da refatoração](docs/refactoring/fase-3-refatoracao.md) para acompanhar as correções.

Para auditar a versão atual, abra o Codex instalado e autenticado neste diretório. Use um identificador novo para preservar o relatório original.

```bash
codex 'Use $refactor-arch neste diretório com o identificador project-1-revisao. Apresente a auditoria e o plano na conversa. Aguarde minha confirmação antes de gravar qualquer arquivo.'
```

A [skill](.agents/skills/refactor-arch/SKILL.md) identifica a aplicação, apresenta o relatório e solicita aprovação. Após a confirmação, executa o plano e valida a aplicação.
