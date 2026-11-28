# dados-cortex recriado do zero — Etapa 1 de 2 (sem sincronizar)
**Data/hora:** 2026-11-28 15:42  
**Tarefa:** Recriar dados-cortex no FTP com roles ia_agente e claude; banco cortex pronto para receber sync

---

## Variáveis usadas

```
BIN=/mnt/DADOS/bancodados/postgresql18/usr/lib/postgresql/18/bin
LIB=/mnt/DADOS/bancodados/postgresql18/usr/lib/x86_64-linux-gnu
R=/mnt/DADOS/bancodados/roteador-ftp
TS=20261128_153111
```

---

## Passo 1 — Parar o PostgreSQL do dados-cortex (porta 5434)

```
pg_ctl -D $R/dados-cortex stop -m fast -w -t 60
→ pg_ctl: invalid data in PID file (artefato de cache FUSE — arquivo não existia via cat)

pg_isready -h localhost -p 5434
→ localhost:5434 - no response
EXIT:2
```

**Observação:** `pg_ctl` reportou "invalid data in PID file" via FUSE (o arquivo já não existia — confirmado por `cat`), mas o processo não estava rodando: porta 5434 sem resposta. Estado correto para prosseguir.

---

## Passo 2 — Renomear diretório atual (preservar como registro)

```
mv $R/dados-cortex $R/dados-cortex-corrompido-20261128_153111
→ mv EXIT:0

ls $R/
→ dados
→ dados-cortex-corrompido-20261128_153111
```

Diretório antigo preservado como `dados-cortex-corrompido-20261128_153111`. Nenhuma exclusão realizada.

---

## Passo 3 — Criar banco novo do zero

```
mkdir $R/dados-cortex
→ mkdir EXIT:0

initdb -D $R/dados-cortex -E UTF8 --locale=C.UTF-8 -U postgres --auth=trust
→ The database cluster will be initialized with locale "C.UTF-8".
→ The default text search configuration will be set to "english".
→ Data page checksums are enabled.
→ fixing permissions on existing directory ... ok
→ creating subdirectories ... ok
→ selecting dynamic shared memory implementation ... posix
→ selecting default "max_connections" ... 100
→ selecting default "shared_buffers" ... 128MB
→ selecting default time zone ... America/Sao_Paulo
→ creating configuration files ... ok
→ running bootstrap script ... ok
→ performing post-bootstrap initialization ... ok
→ syncing data to disk ... ok
→ Success.
→ initdb EXIT:0
```

---

## Passo 4 — Copiar configuração do diretório antigo

```
cp $R/dados/postgresql.conf → $R/dados-cortex/postgresql.conf   OK
cp $R/dados/pg_hba.conf     → $R/dados-cortex/pg_hba.conf       OK

grep "^port" $R/dados-cortex/postgresql.conf
→ port = 5434   ✓
```

*(Linha `local all postgres trust` adicionada temporariamente ao pg_hba.conf para permitir criação dos roles via socket — removida no passo 9.)*

---

## Passo 5 — Subir o banco novo

```
pg_ctl -D $R/dados-cortex -l $R/dados-cortex/startup.log start -w -t 60
→ waiting for server to start..... done
→ server started
→ start EXIT:0

pg_isready -h localhost -p 5434
→ localhost:5434 - accepting connections
→ EXIT:0
```

---

## Passo 6 — Roles do LOCAL (5433) — somente nomes e atributos

Conexão via socket Unix `/mnt/DADOS/bancodados/cortex/run`, usuário `cortex_admin`:

| Role | LOGIN | SUPERUSER |
|---|---|---|
| `ag_chatgpt` | não | não |
| `ag_claude` | não | não |
| `avdc` | **sim** | não |
| `claude` | **sim** | não |
| `cortex_admin` | **sim** | **sim** |
| `ia_agente` | não | não |
| `sofi` | **sim** | não |

**Decisão por role:**
- `cortex_admin` → **pulado** (superuser)
- `claude` → tratado no passo 7 (LOGIN + senha do .env)
- `avdc`, `sofi` → criados com **NOLOGIN** (conforme instrução — são usados em policies/grants, não autenticam)
- demais → NOLOGIN

---

## Passo 7 — Criação dos roles e banco no dados-cortex

### Roles NOLOGIN (5 roles, via socket local postgres)
```sql
CREATE ROLE "ag_chatgpt" NOLOGIN;  → CREATE ROLE
CREATE ROLE "ag_claude" NOLOGIN;   → CREATE ROLE
CREATE ROLE "avdc" NOLOGIN;        → CREATE ROLE
CREATE ROLE "ia_agente" NOLOGIN;   → CREATE ROLE
CREATE ROLE "sofi" NOLOGIN;        → CREATE ROLE
EXIT:0
```

### Role claude (LOGIN + senha do .env, oculta)
```
usuario=6 chars  db=6 chars  senha=24 chars

CREATE ROLE "claude" LOGIN PASSWORD '<oculto>';  → CREATE ROLE
CREATE DATABASE "cortex" OWNER "claude";         → CREATE DATABASE
EXIT:0
```

---

## Passo 8 — Teste de autenticação

```
PGPASSWORD=<oculto> psql -h 192.168.1.45 -p 5434 -U claude -d cortex -c "select 1;"
→  ?column?
→ ----------
→         1
→ (1 row)
EXIT:0
```

**Autenticação scram-sha-256 via 192.168.1.45:5434: OK.**

---

## Passo 9 — Remover brecha temporária (local all postgres trust)

```
Linha antes: "local   all   postgres   trust"

sed -i '/^local.*postgres.*trust/d' $R/dados-cortex/pg_hba.conf
→ AVISO: sed reportou "Erro de entrada/saída" via FUSE (comportamento normal de sed -i no FUSE)
→ sed EXIT:0

grep "postgres.*trust" pg_hba.conf
→ (vazio) — linha removida   ✓

pg_ctl -D $R/dados-cortex reload
→ server signaled
→ reload EXIT:0
```

**pg_hba.conf ativo após remoção (linhas não-comentário):**
```
local   all     cortex_admin                    peer map=adm
host    cortex  claude       192.168.1.45/32    scram-sha-256
host    cortex  claude       192.168.1.33/32    scram-sha-256
```

---

## Estado final — dados-cortex

| Item | Estado |
|---|---|
| Processo PostgreSQL 18 | rodando manualmente, porta 5434 |
| Diretório novo | `/mnt/DADOS/bancodados/roteador-ftp/dados-cortex` |
| Diretório anterior | preservado em `dados-cortex-corrompido-20261128_153111` |
| Banco `dados` antigo | **não alterado** |
| Banco LOCAL (5433) | **não alterado** |
| `pg_hba.conf` dados antigo | **não alterado** |
| Arquivos .service | **não alterados** |

**Roles no dados-cortex:**

| Role | LOGIN | SUPERUSER |
|---|---|---|
| `ag_chatgpt` | não | não |
| `ag_claude` | não | não |
| `avdc` | não | não |
| `claude` | **sim** | não |
| `ia_agente` | não | não |
| `postgres` | sim | **sim** (criado pelo initdb) |
| `sofi` | não | não |

| Banco | Owner |
|---|---|
| `cortex` | `claude` |

| Autenticação `192.168.1.45:5434` (claude) | **OK** — `select 1 = 1` |

---

## Resumo (3 linhas)

O `dados-cortex` corrompido foi renomeado para `dados-cortex-corrompido-20261128_153111` (preservado) e um novo foi criado com `initdb` (PG 18, UTF8, C.UTF-8, auth trust, superuser `postgres`). Os 5 roles NOLOGIN (`ag_chatgpt`, `ag_claude`, `avdc`, `ia_agente`, `sofi`) e o role `claude` (LOGIN, senha do `.env`) foram criados, junto com o banco `cortex` owned por `claude`; autenticação scram-sha-256 via `192.168.1.45:5434` testada e confirmada (`select 1 = 1`). A linha `local all postgres trust` foi removida do `pg_hba.conf` e o config foi recarregado — banco pronto para receber a sincronização LOCAL → ROTEADOR (Etapa 2).
