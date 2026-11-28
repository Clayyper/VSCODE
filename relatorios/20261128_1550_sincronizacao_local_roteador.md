# Sincronização LOCAL → ROTEADOR (etapa 2 de 2)
**Data/hora:** 2026-11-28 15:50  
**Tarefa:** Sincronizar banco LOCAL (5433) para ROTEADOR (dados-cortex, 5434) — mesmos flags do banco-local.js

---

## Flags usados (banco-local.js, linha 80)

```
pg_dump -d $LOCAL_URL --clean --if-exists --no-owner --no-privileges -N neon_auth
  | psql -d $ROTEADOR_URL -q -X -v ON_ERROR_STOP=1 --single-transaction
```

Backup do destino antes da operação:
```
pg_dump -d $ROTEADOR_URL -Fc --no-owner --no-privileges -f $BACKUP
```

---

## Passo 1 — Backup do destino (antes_sincronizar_ROTEADOR_*.dump)

```
pg_dump -d $ROTEADOR_URL -Fc --no-owner --no-privileges \
  -f /mnt/DADOS/bancodados/cortex/backups/antes_sincronizar_ROTEADOR_20261128T184749.dump
→ EXIT:0
-rw------- clayyper  888 bytes  antes_sincronizar_ROTEADOR_20261128T184749.dump
```

888 bytes = banco `cortex` vazio (recém-criado na Tarefa 23). Backup válido, permissão 600.

---

## Passo 2 — Sincronização pg_dump LOCAL | psql ROTEADOR

```
EXIT:0
```

Saída: 28 `setval` executados (sequências) + `set_config` — transação completa sem erros. Nenhum WARNING de truncate.

---

## Passo 3 — Verificação de contagens (LOCAL vs ROTEADOR)

| Tabela | LOCAL | ROTEADOR | Igual? |
|---|---|---|---|
| `ia.agentes` | 7 | 7 | ✓ |
| `ia.leituras` | 0 | 0 | ✓ |
| `ia.mensagens` | 0 | 0 | ✓ |
| `ia.tarefas` | 0 | 0 | ✓ |
| `ia.tarefas_historico` | 0 | 0 | ✓ |
| `public.acervo` | 1947 | 1947 | ✓ |
| `public.acervo_arquivos` | 4399 | 4399 | ✓ |
| `public.acervo_historico` | 1947 | 1947 | ✓ |
| `public.acervo_publicacoes` | 0 | 0 | ✓ |
| `public.admin_config` | 1 | 1 | ✓ |
| `public.chamados` | 48 | 48 | ✓ |
| `public.chamados_anexos` | 4 | 4 | ✓ |
| `public.chamados_eventos` | 125 | 125 | ✓ |
| `public.eventos` | 309 | 309 | ✓ |
| `public.fontes` | 2 | 2 | ✓ |
| `public.inovacoes` | 10 | 10 | ✓ |
| `public.investigacoes_sofi` | 0 | 0 | ✓ |
| `public.memoria` | 78 | 78 | ✓ |
| `public.memoria_acessos` | 141 | 141 | ✓ |
| `public.musica_versoes` | 3989 | 3989 | ✓ |
| `public.musicas` | 1947 | 1947 | ✓ |
| `public.operacoes` | 61 | 61 | ✓ |
| `public.pendencias` | 7 | 7 | ✓ |
| `public.planejamento` | 62 | 62 | ✓ |
| `public.seguranca_chamados` | 1 | 1 | ✓ |
| `public.seguranca_eventos` | 1 | 1 | ✓ |
| `public.seguranca_registros` | 0 | 0 | ✓ |
| `public.seguranca_registros_versoes` | 0 | 0 | ✓ |
| `public.sincronizacoes` | 51 | 51 | ✓ |
| `public.user_future_config` | 2 | 2 | ✓ |
| `public.users` | 2 | 2 | ✓ |
| `public.videos_prontos` | 5 | 5 | ✓ |
| `public.videos_publicados` | 24 | 24 | ✓ |

**33 tabelas — todas idênticas. 0 diferenças.**

---

## Estado final

| Item | Estado |
|---|---|
| Sync LOCAL → ROTEADOR | **OK** — EXIT:0, 0 erros |
| Tabelas comparadas | **33 de 33 idênticas** |
| Backup do destino | `antes_sincronizar_ROTEADOR_20261128T184749.dump` (888 bytes, 600) |
| Banco LOCAL (5433) | **não alterado** |
| Arquivos .service | **não alterados** |
| `dados` (banco antigo FTP) | **não alterado** |
| `dados-cortex-corrompido-*` | preservado |

---

## Resumo (3 linhas)

A sincronização LOCAL → ROTEADOR executou com `pg_dump --clean --if-exists --no-owner --no-privileges -N neon_auth | psql --single-transaction -v ON_ERROR_STOP=1` (mesmos flags do `banco-local.js`) e retornou EXIT:0 sem erros nem WARNINGs de truncate. O backup do destino (banco `cortex` vazio, 888 bytes) foi criado antes da operação e ficou com permissão 600. As 33 tabelas de ambos os lados foram contadas e estão **idênticas** — o banco `dados-cortex` está sincronizado com o LOCAL e pronto para uso.
