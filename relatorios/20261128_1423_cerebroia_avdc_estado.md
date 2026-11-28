# Estado do CEREBROIA e do AVDC
**Data/hora:** 2026-11-28 14:23  
**Tarefa:** Levantar banco, porta, logs de erro e resposta HTTP do CEREBROIA e estado do AVDC (somente leitura)

---

## Passo 1 — Qual banco o CEREBROIA usa?

### cerebroia.service (unit file relevante)
```
WorkingDirectory=/mnt/DADOS/cerebroia
ExecStart=/usr/bin/node /mnt/DADOS/cerebroia/servidor/servidor.js
After=network-online.target cortex-db.service
Wants=cortex-db.service
```
O serviço depende de `cortex-db.service` e não define variáveis de banco diretamente na unit.

### servidor/.env — nomes de variáveis (valores ocultados)
```
BANCO_LOCAL=<oculto>
DATABASE_URL=<oculto>
PORTA=3000
HOST=0.0.0.0
VERCEL_ENV=production
BANCO_LOCAL_URL=<oculto>
BANCO_NEON_URL=<oculto>
BANCO_NEON_PAUSADO=1
BANCO_ROTEADOR_URL=<oculto>
```

### servidor/.banco-ativo
```
LOCAL
```

### banco-local.js (linhas relevantes, sem credenciais)
```javascript
// Perfil ativo lido de servidor/.banco-ativo
// Variáveis procuradas: BANCO_<NOME>_URL, DATABASE_URL (vira perfil LOCAL)
// BANCO_NEON_PAUSADO=1 → perfil Neon desativado
// pg18 binário: process.env.PG18 || ~/.local/bin/pg18
// Backups: process.env.BANCO_BACKUPS || "/mnt/DADOS/bancodados/cortex/backups"
const pool = new Pool({ connectionString: PERFIS[nome].url, max: 5, connectionTimeoutMillis: 8000 })
```

**Conclusão passo 1:** O CEREBROIA usa o perfil `LOCAL` (definido em `servidor/.banco-ativo`). `BANCO_NEON_PAUSADO=1` desativa o Neon. O banco local é PostgreSQL acessado via `BANCO_LOCAL_URL` (valor oculto), que aponta para o PostgreSQL 18 local na porta `5433`.

---

## Passo 2 — Banco do CEREBROIA está rodando?

### ss -ltnp | grep -E "5432|5433|5434"
```
LISTEN  0  200  0.0.0.0:5433  0.0.0.0:*  users:(("postgres",pid=1337,fd=7))
LISTEN  0  200     [::]:5433     [::]:*  users:(("postgres",pid=1337,fd=8))
```
PostgreSQL escutando em `:5433` (IPv4 e IPv6), PID 1337.

### systemctl --user status cortex-db.service (primeiras 8 linhas)
```
● cortex-db.service - CORTEX - PostgreSQL 18 local (sem Docker)
     Loaded: loaded (/home/clayyper/.config/systemd/user/cortex-db.service; enabled; preset: enabled)
     Active: active (running) since Sat 2026-11-28 13:59:07 -03; 25min ago
   Main PID: 1337 (postgres)
      Tasks: 10 (limit: 3566)
     Memory: 40.6M (peak: 49.7M)
```

### cortex-db.service ExecStart
```
/mnt/DADOS/bancodados/postgresql18/usr/lib/postgresql/18/bin/postgres -D /mnt/DADOS/bancodados/cortex/dados
```
Diretório de dados: `/mnt/DADOS/bancodados/cortex/dados`

### ls /mnt/DADOS/bancodados/cerebroia-banco-hd (primeiros itens)
```
PG_VERSION  base  current_logfiles  global  pg_commit_ts  pg_dynshmem
pg_hba.conf  pg_ident.conf  pg_logical  pg_multixact  ...
PG_VERSION = 18
```

### ls /mnt/DADOS/bancodados/cortex/dados (primeiros itens)
```
PG_VERSION  base  current_logfiles  global  pg_commit_ts  pg_dynshmem
pg_hba.conf  pg_ident.conf  pg_logical  pg_multixact  ...
PG_VERSION = 18
```

### postgresql.conf — porta
```
port = 5433    (em /mnt/DADOS/bancodados/cortex/dados/postgresql.conf)
```

**Conclusão passo 2:**
- O processo ativo (`cortex-db.service`, PID 1337) usa **`/mnt/DADOS/bancodados/cortex/dados`** como data dir.
- O diretório `cerebroia-banco-hd` existe (também PG 18) mas **não está sendo usado** pelo processo ativo — nenhum processo o serve.
- O CEREBROIA aponta para o banco em `cortex/dados`, porta `5433`. Processo ativo e respondendo.

---

## Passo 3 — Erros recentes do CEREBROIA

```
journalctl --user -u cerebroia.service -n 40 --no-pager
```

**Nenhum erro encontrado.** Os 40 últimos eventos mostram apenas:
- 3 ciclos de boot (13:17, 13:41, 13:59) — reinicializações normais da máquina
- Em cada boot: `BANCO ativo: LOCAL | perfis: LOCAL, ROTEADOR` → `CEREBROIA no ar: http://localhost:3000 (banco LOCAL configurado)`
- Tráfego `/api/mcp` (POST 200, GET 405) — comportamento esperado (GET não permitido no endpoint MCP)
- `AGENTES carregados de .../agentes.json: Sofi, Íris`

```
set 16 11:55:54  CEREBROIA no ar: http://localhost:3000  (banco LOCAL configurado)
nov 28 13:41:09  BANCO ativo: LOCAL | perfis: LOCAL, ROTEADOR
nov 28 13:41:09  CEREBROIA no ar: http://localhost:3000  (banco LOCAL configurado)
nov 28 13:59:09  BANCO ativo: LOCAL | perfis: LOCAL, ROTEADOR
nov 28 13:59:09  CEREBROIA no ar: http://localhost:3000  (banco LOCAL configurado)
nov 28 14:07:33  POST /api/mcp 200 6ms   ← última entrada registrada
```

---

## Passo 4 — Teste de resposta HTTP

```
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:3000/
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:3002/
```

| Endpoint | HTTP status |
|---|---|
| `http://localhost:3000/` (CEREBROIA) | **200** |
| `http://localhost:3002/` (AVDC) | **200** |

Ambos respondem normalmente.

---

## Passo 5 — AVDC: alterações não commitadas

```
git -C ~/AVDC status --short
```

```
 M public/app.js
 M public/index.html
 M public/style.css
 M server.js
 M src/routes/ai.js
?? package-lock.json
?? src/routes/cortex.js
```

**5 arquivos modificados** (`M`) + 2 não rastreados (`??`). Idêntico ao levantado na Tarefa 6. Nenhuma alteração desde então.

---

## Resumo (3 linhas)

O CEREBROIA usa o perfil de banco `LOCAL` (PostgreSQL 18 em `/mnt/DADOS/bancodados/cortex/dados`, porta `5433`), servido por `cortex-db.service` (PID 1337, ativo há ~25 min); o diretório `cerebroia-banco-hd` existe mas não está sendo usado pelo processo ativo. Os logs do `cerebroia.service` não mostram erros — apenas 3 reinicializações normais de máquina e tráfego `/api/mcp` esperado. Ambos os servidores (CEREBROIA `:3000` e AVDC `:3002`) respondem HTTP 200; o AVDC mantém as mesmas 5 modificações não commitadas desde 2026-11-24.
