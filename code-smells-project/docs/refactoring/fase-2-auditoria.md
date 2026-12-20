# Fase 2 — Auditoria

**Status:** concluída.

A auditoria verificou os riscos da arquitetura existente e organizou o trabalho em oito incrementos.

## Trabalho realizado

- A baseline registrada passou na instalação das dependências declaradas, na compilação, na inicialização e em 13 testes rápidos, executados em cópia temporária.
- Foram consolidados 12 achados, sendo 5 críticos, 4 altos, 2 médios e 1 baixo. Eles abrangem segurança, persistência, organização do código, desempenho e observabilidade.
- Para cada incremento, o plano descreve os arquivos previstos, os contratos a preservar, as mudanças intencionais, a validação e a forma de reversão.

## Evidências e saída

O [relatório de auditoria](../../reports/audit-code-smells-project.md) contém os achados e a sequência proposta. O [estado do workflow](workflow-state.md#decisões-e-autorizações) registra a transição para a execução. O histórico indica que o pedido para continuar foi interpretado como autorização para iniciar a terceira fase.

A execução e as verificações de cada incremento são acompanhadas no [registro da Fase 3](fase-3-refatoracao.md).

## Segunda verificação arquitetural após o Incremento 3

Revisão estática dos módulos da aplicação em 20/12/2026. Os três pontos levantados continuam presentes no código de trabalho. A contagem de 12 achados acima corresponde à auditoria inicial.

| Achado e evidência | Relação com a auditoria inicial | Critério proposto para a correção |
| --- | --- | --- |
| A camada HTTP usa SQLite diretamente. Em `controllers.py:266`, o health obtém uma conexão, executa SQL e trata erro do driver. Em `app.py:50`, o handler de reset decide a ordem de exclusão de quatro tabelas e faz commit. | O HLD mapeou essas dependências. O plano de correção do ARC-008 concentrou-se em `models.py`, deixando os dois handlers sem critério explícito de aceite. | O health delega a sondagem e preserva os contratos HTTP 200/500. O reset delega a operação inteira a uma única transação. Os handlers podem ser exercitados com substitutos dessas operações. |
| O módulo `models.py` concentra catálogo, usuários, pedidos e relatório. Em `criar_pedido` (linha 131), a validação de estoque, o cálculo do total e as escritas estão juntos. Em `relatorio_vendas` (linha 232), a política de desconto depende de uma função que também consulta SQLite. | Confirma o God Module já registrado como ARC-008. A concentração ocorre em funções de módulo. | Separar acesso a dados por domínio e isolar as regras de pedido e desconto, preservando a transação do pedido e os valores do relatório. |
| Obter a primeira conexão do processo também cria tabelas e pode inserir dados de demonstração. Em `database.py:56`, a contagem de produtos decide o seed tanto de produtos quanto de usuários. Se o catálogo estiver vazio e houver usuários, a reinicialização pode inserir usuários de exemplo novamente. | O HLD menciona o seed e o ARC-004 aponta credenciais literais. Faltava registrar o efeito colateral da conexão e a dependência entre as duas tabelas. | Separar conexão, inicialização de schema e carga de demonstração. Verificar em banco descartável que abrir a conexão preserva os dados e que repetir a carga explícita evita duplicatas. Documentar o novo procedimento para o primeiro boot. |

**Achado adicional.** A validação de produtos diverge entre criação e atualização. `controllers.py:26` restringe o tamanho do nome e as categorias aceitas. Em `controllers.py:66`, a atualização valida preço e estoque, mas deixa passar nomes e categorias que a criação rejeita. Antes de centralizar as regras, definir o contrato de atualização e cobrir o mesmo valor inválido em POST e PUT. Aplicar a regra mais restritiva ao PUT altera o comportamento observado.
