# Conferência da sincronização ROTEADOR → LOCAL
**Data/hora:** 2026-11-28 16:24  
**Tarefa:** Verificar estado dos bancos após a sincronização inversa (somente leitura)  
**Referência:** `20261128_1603_chamados_antes.md` (linha de base)

---

## Passo 1 — Backups recentes (antes_sincronizar)

```
ls -lt /mnt/DADOS/bancodados/cortex/backups/ | grep antes_sincronizar | head -5
```
```
-rw------- clayyper  909066  Nov 28 16:00  antes_sincronizar_ROTEADOR_20261128T190005.dump
-rw------- clayyper  909053  Nov 28 15:59  antes_sincronizar_ROTEADOR_20261128T185948.dump
-rw------- clayyper      888  Nov 28 15:47  antes_sincronizar_ROTEADOR_20261128T184749.dump  ← Tarefa 24
-rw------- clayyper      888  Nov 28 15:19  antes_sincronizar_ROTEADOR_20261128T181902.dump
-rw-rw-r-- clayyper        0  Nov 28 15:15  antes_sincronizar_ROTEADOR_20261128T181531.dump
```

**Observação:** os dois arquivos mais recentes (15:59 e 16:00) são backups do ROTEADOR antes de syncs TO ROTEADOR (~909 KB cada — banco já populado). Nenhum `antes_sincronizar_LOCAL_*.dump` de hoje foi encontrado, o que significa que a sincronização ROTEADOR → LOCAL **ainda não ocorreu** (banco-local.js cria o backup do destino antes de qualquer sync).

---

## Passo 2 — Banco ativo

```
cat /mnt/DADOS/cerebroia/servidor/.banco-ativo
→ ROTEADOR
```

Banco ativo mudou de **LOCAL** (linha de base) para **ROTEADOR** desde a Tarefa 24.

---

## Passo 3 — LOCAL (porta 5433, cortex_admin)

```sql
SELECT count(*) AS total, max(id) AS ultimo_id FROM chamados;
```
```
 total | ultimo_id
-------+-----------
    48 |        50
```

```sql
SELECT id, titulo FROM chamados ORDER BY id DESC LIMIT 3;
```
```
 id |                         titulo
----+---------------------------------------------------------
 50 | Banco FTP
 47 | Tranferir banco de dados
 46 | Atualizar protocolo do HTML móvel e gravação no Dropbox
```

**Igual à linha de base** — sem chamado id=51.

---

## Passo 4 — ROTEADOR (porta 5434, claude)

```sql
SELECT count(*) AS total, max(id) AS ultimo_id FROM chamados;
```
```
 total | ultimo_id
-------+-----------
    49 |        51
```

```sql
SELECT id, titulo FROM chamados ORDER BY id DESC LIMIT 3;
```
```
 id |          titulo
----+--------------------------
 51 | Restaura base
 50 | Banco FTP
 47 | Tranferir banco de dados
```

**Chamado id=51 "Restaura base" presente no ROTEADOR** (banco ativo). Criado enquanto o ROTEADOR era o banco ativo.

---

## Passo 5 — Comparação de contagens (todas as tabelas)

**Tabelas com diferença (2 de 33):**

| Tabela | LOCAL | ROTEADOR | Δ |
|---|---|---|---|
| `public.chamados` | 48 | **49** | +1 |
| `public.chamados_eventos` | 125 | **126** | +1 |

**31 tabelas restantes: idênticas.**

---

## Conclusão

| Verificação | Resultado |
|---|---|
| Banco ativo | **ROTEADOR** (mudou após Tarefa 24) |
| Chamado id=51 no ROTEADOR | **SIM** — "Restaura base" |
| Chamado id=51 no LOCAL | **NÃO** — LOCAL está na linha de base (48 chamados) |
| Backup `antes_sincronizar_LOCAL_*` de hoje | **Não existe** — sync ROTEADOR → LOCAL ainda não rodou |
| Tabelas divergentes | **2**: `chamados` (+1) e `chamados_eventos` (+1) |

A sincronização ROTEADOR → LOCAL **ainda não ocorreu**. O chamado id=51 "Restaura base" está presente apenas no ROTEADOR (banco ativo) e precisa ser propagado para o LOCAL via sync.

---

## Resumo (3 linhas)

O banco ativo é ROTEADOR desde a troca que ocorreu após a Tarefa 24; o chamado id=51 "Restaura base" foi criado no ROTEADOR e está presente lá (49 chamados, ultimo_id=51). O LOCAL ainda está na linha de base (48 chamados, ultimo_id=50) porque a sincronização ROTEADOR → LOCAL não ocorreu: nenhum `antes_sincronizar_LOCAL_*.dump` de hoje existe no diretório de backups. Duas tabelas divergem (chamados: 48 vs 49; chamados_eventos: 125 vs 126); as outras 31 estão idênticas.
