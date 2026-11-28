# Chamados antes da criação — linha de base
**Data/hora:** 2026-11-28 16:03  
**Tarefa:** Conferir estado da tabela `chamados` em LOCAL e ROTEADOR antes de qualquer criação (somente leitura)

---

## LOCAL (porta 5433, cortex_admin, banco cortex)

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

---

## ROTEADOR (porta 5434, claude, banco cortex)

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

---

## Resumo

| Banco | total | ultimo_id | top-3 ids |
|---|---|---|---|
| LOCAL | 48 | 50 | 50, 47, 46 |
| ROTEADOR | 48 | 50 | 50, 47, 46 |

**Idênticos.** Próximo id esperado após criação: **51**.
