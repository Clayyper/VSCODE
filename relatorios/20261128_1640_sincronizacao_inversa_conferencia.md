# Conferência da sincronização ROTEADOR → LOCAL
**Data/hora:** 2026-11-28 16:40  
**Tarefa:** Verificar estado dos bancos após a sincronização ROTEADOR → LOCAL (somente leitura)  
**Referências:** `20261128_1603_chamados_antes.md` (linha de base) · `20261128_1624_sincronizacao_inversa_conferencia.md` (conferência anterior)

---

## Passo 1 — Backups recentes (antes_sincronizar)

```
ls -lt /mnt/DADOS/bancodados/cortex/backups/ | grep antes_sincronizar | head -5
```
```
-rw------- clayyper  926905  Nov 28 16:27  antes_sincronizar_LOCAL_20261128T192729.dump   ← NOVO
-rw------- clayyper  909066  Nov 28 16:00  antes_sincronizar_ROTEADOR_20261128T190005.dump
-rw------- clayyper  909053  Nov 28 15:59  antes_sincronizar_ROTEADOR_20261128T185948.dump
-rw------- clayyper     888  Nov 28 15:47  antes_sincronizar_ROTEADOR_20261128T184749.dump
-rw------- clayyper     888  Nov 28 15:19  antes_sincronizar_ROTEADOR_20261128T181902.dump
```

**Arquivo mais recente:** `antes_sincronizar_LOCAL_20261128T192729.dump` — **926.905 bytes** (válido, não-zero).  
Criado às **16:27**, confirma que a sincronização ROTEADOR → LOCAL ocorreu: o banco-local.js faz backup do destino (LOCAL) antes de gravar.

---

## Passo 2 — Banco ativo

```
cat /mnt/DADOS/cerebroia/servidor/.banco-ativo
→ LOCAL
```

Banco ativo voltou para **LOCAL** (era ROTEADOR na conferência anterior).

---

## Passo 3 — LOCAL (porta 5433, cortex_admin)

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

Chamado id=51 "Restaura base" **presente no LOCAL** — sincronização recebida com sucesso.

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

---

## Passo 5 — Comparação de contagens (todas as tabelas)

```
diff LOCAL ROTEADOR
→ (nenhuma diferença)
```

**33 tabelas — todas idênticas entre LOCAL e ROTEADOR.**

---

## Comparação com linha de base (20261128_1603)

| Tabela | Antes | Agora (ambos) | Δ |
|---|---|---|---|
| `public.chamados` | 48 | 49 | +1 |
| `public.chamados_eventos` | 125 | 126 | +1 |
| demais 31 tabelas | — | — | 0 |

---

## Conclusão

| Verificação | Resultado |
|---|---|
| Backup LOCAL antes da sync | **926.905 bytes** — `antes_sincronizar_LOCAL_20261128T192729.dump` ✓ |
| Banco ativo | **LOCAL** ✓ |
| Chamado id=51 no LOCAL | **SIM** — "Restaura base" ✓ |
| Chamado id=51 no ROTEADOR | **SIM** — "Restaura base" ✓ |
| Tabelas divergentes | **0** — bancos idênticos ✓ |

A sincronização ROTEADOR → LOCAL foi concluída com sucesso. O chamado id=51 "Restaura base", criado no ROTEADOR enquanto ele era o banco ativo, propagou-se para o LOCAL. Os dois bancos estão idênticos em todas as 33 tabelas.

---

## Resumo (2 linhas)

A sincronização ROTEADOR → LOCAL ocorreu às 16:27 (confirmada pelo backup `antes_sincronizar_LOCAL_20261128T192729.dump` de 927 KB) e o banco ativo voltou para LOCAL. O chamado id=51 "Restaura base" está agora em ambos os lados e todas as 33 tabelas estão idênticas — ciclo de criação no ROTEADOR e propagação para LOCAL concluído com sucesso.
