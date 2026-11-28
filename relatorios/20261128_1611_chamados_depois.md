# Chamados depois da criação — conferência
**Data/hora:** 2026-11-28 16:11  
**Tarefa:** Conferir estado da tabela `chamados` após criação esperada (somente leitura)  
**Linha de base:** `20261128_1603_chamados_antes.md`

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

## Comparação com a linha de base

| Banco | Esperado | Encontrado | OK? |
|---|---|---|---|
| LOCAL | total=48, ultimo_id=50 | total=48, ultimo_id=50 | ✓ (sem chamado novo — esperado) |
| ROTEADOR | total=49, ultimo_id=51 | total=48, ultimo_id=50 | ✗ **diverge do esperado** |

---

## Conclusão

O ROTEADOR está **idêntico à linha de base** — não contém o chamado id=51. Resultado diverge do esperado pela tarefa (49 chamados, ultimo_id=51 no ROTEADOR).

**Possíveis causas:**
- O chamado id=51 ainda não foi criado no ROTEADOR (banco ativo = LOCAL; a criação foi feita no LOCAL e ainda não foi sincronizada para o ROTEADOR).
- O chamado foi criado no LOCAL mas o CEREBROIA ainda não executou a sincronização LOCAL → ROTEADOR desde a criação.
- O chamado não foi criado em nenhum dos dois bancos.

O LOCAL também não mostra o id=51, o que sugere que a criação ainda não ocorreu em nenhum banco, ou ocorreu num contexto diferente.
