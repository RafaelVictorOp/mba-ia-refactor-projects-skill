# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python app.py
```

A aplicação sobe em `http://localhost:5000`. O comando `python app.py` prepara as tabelas em `loja.db` e um banco novo começa vazio. Para executar via Flask CLI ou WSGI, rode `flask --app app init-db` no diretório de execução antes de iniciar o servidor.

Para carregar os produtos de demonstração, execute `python -m seed` no mesmo diretório. Para incluir contas de demonstração, forneça senhas novas por meio de `DEMO_ADMIN_PASSWORD`, `DEMO_JOAO_PASSWORD` e `DEMO_MARIA_PASSWORD`, conforme as contas desejadas. Os e-mails são `admin@loja.com`, `joao@email.com` e `maria@email.com`, respectivamente. Repetir a carga preserva as senhas já configuradas.

`SECRET_KEY` é obrigatória. Use uma chave privada e estável por ambiente. O comando acima gera uma chave para desenvolvimento local. Para ativar o debug local, defina `FLASK_DEBUG=1` antes de executar `python app.py`.

## Login e permissões

`POST /login` recebe `email` e `senha`, retorna os dados públicos do usuário e emite um cookie de sessão. O cliente HTTP deve conservar esse cookie nas chamadas seguintes. No navegador, envie as operações autenticadas que escrevem dados a partir da mesma origem. Em HTTPS, defina `SESSION_COOKIE_SECURE=1`.

| Acesso | Operações |
| --- | --- |
| Público | Índice, health, consulta de produtos, cadastro e login |
| Cliente | Consulta do próprio usuário e dos próprios pedidos, criação de pedidos para o próprio ID |
| Admin | Operações de cliente para qualquer ID, alterações de produtos e do status de pedidos, listagens gerais de usuários e pedidos, relatório de vendas e reset |

As rotas protegidas retornam `401` sem uma sessão válida e `403` quando o papel ou o titular não permite a operação.

Em bancos existentes, `flask --app app init-db` prepara a migração. A senha legada de uma conta comum vira hash no primeiro login válido. As três identidades do seed antigo perdem suas senhas anteriores e podem ser reativadas com novas senhas via `python -m seed`, preservando seus IDs.

## Compatibilidade e validação

O [Blueprint da API](routes/__init__.py) registra os 19 pares de método e caminho do legado. O [mapa MVC](docs/arquitetura-atual.md) descreve onde ficam os dados, as regras e os controllers. As variáveis opcionais `DATABASE`, `HOST` e `PORT` configuram o arquivo SQLite, o endereço e a porta. O seed usa o mesmo `DATABASE`. Em debug o servidor escuta apenas em loopback.

A rota administrativa `POST /admin/query` aceita apenas `{"sql":"SELECT COUNT(*) FROM produtos"}` com sessão de administrador. A resposta mantém o formato `{"dados":[{"COUNT(*)":10}],"sucesso":true}` para um catálogo de dez produtos. O texto recebido seleciona uma operação fixa. Outros comandos recebem 400. Sem sessão a resposta é 401 e para clientes é 403.

Execute `python -m unittest discover` para rodar a suíte ou `python -m unittest tests.test_http` para validar as 19 operações por HTTP. O teste usa um banco temporário próprio, inclusive para o reset. Consulte o [relatório de auditoria](../reports/audit-project-1.md) e o [log da validação](docs/refactoring/validation-report.md#validação-dos-19-endpoints).
