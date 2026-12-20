# Fase 1 — Análise do projeto

**Status:** concluída. **Revisão analisada:** `4e47a2a`.

O objetivo foi entender a arquitetura existente e definir como verificar o comportamento da aplicação antes da refatoração.

## Trabalho realizado

- Delimitação do escopo da aplicação e revisão de `app.py`, `controllers.py`, `models.py`, `database.py`, do manifesto de dependências e do README.
- Identificação da stack Python, Flask e SQLite, do comando `python app.py` e dos fluxos de catálogo, usuários, pedidos e relatórios.
- Mapeamento do fluxo HTTP entre rotas, controllers, modelos e banco. As notificações identificadas eram simuladas na saída padrão.
- Definição de uma verificação inicial em ambiente isolado com SQLite descartável. Na revisão analisada, ainda não havia suíte automatizada localizada.

## Evidências e saída

O [HLD As-Is](hld-as-is.md) registra a arquitetura e os fluxos. O [inventário do projeto](project-discovery.json) registra stack, escopo e limitações da descoberta.

A análise estrutural forneceu o ponto de partida para a [Fase 2 — Auditoria](fase-2-auditoria.md), que executou a baseline e priorizou os achados.
