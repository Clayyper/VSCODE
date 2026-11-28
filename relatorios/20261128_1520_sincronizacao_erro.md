# Erro exato da sincronização LOCAL → ROTEADOR
**Data/hora:** 2026-11-28 15:20  
**Tarefa:** Ver o erro exato da gravação na sincronização LOCAL → ROTEADOR (somente leitura)

---

## Fontes consultadas

| Fonte | Caminho |
|---|---|
| Journal (CEREBROIA) | `journalctl --user -u cerebroia.service` |
| Log PG (dados-cortex) | `/mnt/DADOS/bancodados/cortex-ftp/logs/postgresql-2026-11-28_151044.log` (235 linhas) |
| Backups gerados | `/mnt/DADOS/bancodados/cortex/backups/antes_sincronizar_ROTEADOR_*.dump` |

---

## Tentativa 1 — 15:15:31 (HTTP 500, 212 ms)

### Journal
```
nov 28 15:15:31  node[12249]: POST /casa/banco/sincronizar 500 212ms
```

### Log PG (dados-cortex)
```
2026-11-28 15:15:26 -03 [19216] LOG:   connection received: host=192.168.1.45 port=60438
2026-11-28 15:15:26 -03 [19216] FATAL: password authentication failed for user "claude"
2026-11-28 15:15:26 -03 [19216] DETAIL: Role "claude" does not exist.
    Connection matched pg_hba.conf line 3: "host cortex claude 192.168.1.45/32 scram-sha-256"

2026-11-28 15:15:31 -03 [19219] LOG:   connection received: host=192.168.1.45 port=52344
2026-11-28 15:15:31 -03 [19219] FATAL: password authentication failed for user "claude"
2026-11-28 15:15:31 -03 [19219] DETAIL: Role "claude" does not exist.
    Connection matched pg_hba.conf line 3: "host cortex claude 192.168.1.45/32 scram-sha-256"
```

### Backup gerado
```
-rw-rw-r-- clayyper  0 bytes  antes_sincronizar_ROTEADOR_20261128T181531.dump
```
**0 bytes** — `pg_dump` do destino falhou imediatamente; nenhuma transação foi iniciada.

### Causa
O role `claude` ainda não existia no `dados-cortex`. Ele foi criado na Tarefa 21, que ocorreu logo após (≈15:17).

---

## Tentativa 2 — 15:19:05 (HTTP 500, 2807 ms)

### Journal
```
nov 28 15:19:05  node[12249]: POST /casa/banco/sincronizar 500 2807ms
```

### Backup gerado
```
-rw------- clayyper  888 bytes  antes_sincronizar_ROTEADOR_20261128T181902.dump
```
**888 bytes** — `pg_dump` do destino (banco `cortex` vazio) concluiu com sucesso. O backup existe e é válido.

### Log PG — Erro 1: role inexistente
```
2026-11-28 15:19:05 -03 [20017] ERROR:   role "ia_agente" does not exist
2026-11-28 15:19:05 -03 [20017] STATEMENT: CREATE POLICY hist_gravar
    ON ia.tarefas_historico FOR INSERT TO ia_agente
    WITH CHECK ((por = ia.agente_atual()));
```
O dump da ORIGEM (LOCAL) contém `CREATE POLICY ... TO ia_agente`, mas o role `ia_agente` não existe no destino (`dados-cortex`). O `psql` está em `--single-transaction`, portanto o `ON_ERROR_STOP=1` dispara rollback imediato.

### Log PG — Erro 2: I/O errors no rollback (truncate via FUSE)
```
2026-11-28 15:19:05 -03 [20017] WARNING: could not truncate file "base/16388/17022": Input/output error
2026-11-28 15:19:05 -03 [20017] WARNING: could not truncate file "base/16388/17021": Input/output error
2026-11-28 15:19:05 -03 [20017] WARNING: could not truncate file "base/16388/17020": Input/output error
  [... 130 WARNINGs no total, de base/16388/17022 até base/16388/16393 ...]
2026-11-28 15:19:05 -03 [20017] WARNING: could not truncate file "base/16388/16393": Input/output error
```
Durante o rollback, o PostgreSQL tentou truncar os arquivos de relação criados parcialmente pela transação. O rclone FUSE (`--vfs-cache-mode full`) não suporta `ftruncate()` nesses arquivos, retornando `Input/output error` em cada tentativa. São **130 WARNINGs** (arquivos `16393` a `17022` em `base/16388/`).

> **Observação:** esses WARNINGs são não-fatais do ponto de vista do PostgreSQL — o banco continuou rodando. No entanto, os arquivos parcialmente criados permanecem no data dir via FUSE.

### Verificação de contagem pós-erro
Imediatamente após o rollback, o CEREBROIA tentou a contagem de verificação:
```
2026-11-28 15:19:32 -03 [20031] LOG:   connection authorized: user=claude database=cortex
2026-11-28 15:19:32 -03 [20031] ERROR:  relation "chamados" does not exist
2026-11-28 15:19:32 -03 [20031] STATEMENT:
    select (select count(*) from chamados) chamados,
           (select count(*) from planejamento) tarefas,
           (select max(atualizado_em) from chamados) ultima
```
Esperado: o banco voltou ao estado vazio (rollback funcionou logicamente), então as tabelas não existem.

---

## Resumo dos erros

| # | Hora | Duração | Erro primário | Causa raiz |
|---|---|---|---|---|
| 1 | 15:15:31 | 212 ms | `FATAL: Role "claude" does not exist` | Role criado DEPOIS desta tentativa (Tarefa 21) |
| 2 | 15:19:05 | 2807 ms | `ERROR: role "ia_agente" does not exist` | Role `ia_agente` (usado em RLS policy do schema `ia`) não existe em `dados-cortex` |
| 2 (paralelo) | 15:19:05 | — | 130× `WARNING: could not truncate file: Input/output error` | FUSE (rclone) não suporta `ftruncate()` durante rollback |

---

## Estado do banco após as tentativas

| Item | Estado |
|---|---|
| Banco `dados-cortex` | **rodando**, banco `cortex` lógico vazio (rollback funcionou) |
| Backup tentativa 1 | 0 bytes (inválido — pg_dump falhou antes de começar) |
| Backup tentativa 2 | **888 bytes** (válido — backup do destino vazio concluído) |
| Arquivos órfãos no data dir | Possíveis arquivos em `base/16388/` não truncados (via FUSE) |
| Schema LOCAL | **não alterado** |

---

## Dois bloqueadores para a próxima tentativa

1. **Role `ia_agente` ausente** — precisa ser criado em `dados-cortex` antes de sincronizar, ou o dump deve excluir as policies que referenciam esse role.
2. **FUSE não suporta `ftruncate`** — o rollback gera 130+ WARNINGs e pode deixar arquivos parciais. Isso não impede a próxima tentativa, mas o data dir pode conter relicts que precisam de atenção.

---

## Resumo (3 linhas)

A tentativa 1 (15:15, 212 ms) falhou porque o role `claude` ainda não existia no `dados-cortex` — backup 0 bytes, nenhuma transação iniciada. A tentativa 2 (15:19, 2807 ms) falhou por dois motivos independentes: o dump da ORIGEM contém `CREATE POLICY ... TO ia_agente` mas esse role não existe no destino, e durante o rollback o PostgreSQL gerou 130 WARNINGs `could not truncate file: Input/output error` porque o rclone FUSE não suporta `ftruncate()`. O banco `dados-cortex` continuou rodando após ambas as falhas e o banco `cortex` voltou ao estado vazio (rollback logicamente correto); os dois bloqueadores para a próxima tentativa são: criar o role `ia_agente` e decidir o que fazer com os arquivos parciais no data dir FUSE.
