---
name: refactor-arch
description: Analisa a arquitetura de projetos de software, identifica anti-patterns e code smells, gera relatórios de auditoria e realiza refatorações incrementais para o padrão MVC, preservando o comportamento existente e validando as alterações. Utilize esta skill quando for necessário auditar, reorganizar ou melhorar a arquitetura de uma codebase.
---
# Refatoração Arquitetural

### Regras obrigatórias

- Nunca carregue toda a codebase no contexto.
- Respeite as regras do Git Ignore.
- Exclua dependências e arquivos gerados automaticamente.
- Priorize consultas de símbolos em vez da leitura integral de arquivos.
- Priorize a leitura de intervalos específicos de linhas em vez de arquivos completos.
- Aumente a profundidade da investigação somente quando necessário.
- Nunca classifique uma heurística como um achado confirmado.
- Referencie os caminhos exatos dos arquivos e os respectivos números de linha.
- Mantenha o registro dos componentes analisados e pendentes.
- Invalide índices desatualizados após alterações no código-fonte.
- Estabeleça uma baseline de validação antes de iniciar a refatoração.
- Preserve o comportamento existente e as regras de negócio.
- Valide cada refatoração incremental.
- Não force a adoção do padrão MVC em componentes nos quais sua aplicação seja arquiteturalmente inadequada.

## Progressive Disclosure

Toda investigação da codebase deve seguir
obrigatoriamente o protocolo definido em
`references/progressive-disclosure.md`.

Antes de iniciar qualquer análise do projeto:

1. Carregue o protocolo de Progressive Disclosure.
2. Identifique a raiz do projeto e da skill.
3. Inicie a investigação pelo Nível 0.
4. Utilize os níveis subsequentes conforme a necessidade
   de investigação e os critérios definidos no protocolo.
5. Reutilize os artefatos e as evidências já coletadas.
6. Registre a cobertura da análise.

Não carregue toda a codebase simultaneamente.

Não avance a profundidade da investigação sem
justificativa.

Os níveis de Progressive Disclosure representam
profundidade de investigação e não fases obrigatoriamente
sequenciais do fluxo de trabalho.

## Fluxo de trabalho

### Fase 1 — Descoberta do projeto

- Leia `references/discovery.md`.
- Execute `scripts/codebase_disclosure.py discover`.
- Gere `docs/refactoring/project-discovery.json`.

### Fase 2 — Auditoria de código

- Leia `references/anti-patterns.md`.
- Leia `references/severity-classification.md`.
- Identifique e classifique os achados da auditoria.
- Gere o relatório de auditoria.

### Fase 3 — Refatoração

- Leia `references/mvc-pattern.md`.
- Leia `references/refactoring-strategy.md`.
- Elabore um plano de refatoração.
- Execute a refatoração de maneira incremental.

### Fase 4 — Validação

- Leia `references/validation.md`.
- Execute os processos de build e os testes.
- Gere o relatório de validação.
