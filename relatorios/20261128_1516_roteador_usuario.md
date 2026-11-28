# Usuário e banco do perfil ROTEADOR em dados-cortex (porta 5434)
**Data/hora:** 2026-11-28 15:16  
**Tarefa:** Criar role, banco e testar autenticação no dados-cortex via BANCO_ROTEADOR_URL (sem exibir senhas)

---

## Passo 1 — Extração das credenciais

```bash
URL=$(grep -E "^BANCO_ROTEADOR_URL=" servidor/.env | cut -d= -f2-)
ROT_USER=$(... sed ...)   # usuário da URL
ROT_PASS=$(... sed ...)   # senha — nunca impressa
ROT_DB=$(... sed ...)     # nome do banco
```

**Resultado:**
```
usuario=6 db=6 senha=24 chars
ROT_USER=claude
ROT_DB=cortex
```

---

## Ajuste necessário em pg_hba.conf de dados-cortex

A `pg_hba.conf` copiada do `dados` antigo não possuía entrada para o usuário `postgres` via socket local — o initdb havia gerado uma com `--auth=trust`, mas foi sobrescrita pela cópia. Para criar o role e o banco usando `postgres` (superuser), foi adicionada uma linha ao **novo** `dados-cortex/pg_hba.conf` (não ao `dados` antigo):

```
local   all   postgres   trust
```

Seguido de `pg_ctl reload` (sem reiniciar o processo):
```
server signaled
```

*(Essa linha pode ser removida após a configuração, se desejado.)*

---

## Passo 2 — Criação do role e do banco

### CREATE ROLE
```sql
CREATE ROLE "claude" LOGIN PASSWORD '<oculto>';
```
```
CREATE ROLE
```

### CREATE DATABASE
```sql
CREATE DATABASE "cortex" OWNER "claude";
```
```
CREATE DATABASE
```

---

## Passo 3 — Teste de autenticação

Conexão pela mesma rota que o CEREBROIA usará: `host 192.168.1.45:5434`, método `scram-sha-256` (conforme `pg_hba.conf`).

```
PGPASSWORD=<oculto> psql -h 192.168.1.45 -p 5434 -U claude -d cortex -c "select 1;"
```
```
 ?column? 
----------
        1
(1 row)
```
**Autenticação bem-sucedida.** `select 1` retornou `1` via scram-sha-256 do IP `192.168.1.45`.

---

## Passo 4 — Limpeza de variáveis

```bash
unset URL ROT_PASS
→ variáveis limpas
```

---

## Estado atual do banco dados-cortex

| Item | Estado |
|---|---|
| Processo PostgreSQL 18 | rodando manualmente, porta 5434 |
| Role `claude` | criado com LOGIN + senha (scram-sha-256) |
| Banco `cortex` | criado, owner `claude` |
| Autenticação `192.168.1.45:5434` | **OK** (`select 1` = 1) |
| Schema do CEREBROIA | ainda não existe (banco vazio) |
| `pg_hba.conf` dados antigo | **não alterado** |
| Banco LOCAL (5433) | **não alterado** |

---

## Resumo (3 linhas)

O role `claude` e o banco `cortex` foram criados com sucesso no `dados-cortex` (porta 5434) a partir das credenciais extraídas de `BANCO_ROTEADOR_URL` sem exibir a senha. A autenticação via `192.168.1.45:5434` com `scram-sha-256` foi testada e retornou `select 1 = 1`. O banco ainda está vazio (sem schema do CEREBROIA) — pronto para receber a sincronização `LOCAL → ROTEADOR`.
