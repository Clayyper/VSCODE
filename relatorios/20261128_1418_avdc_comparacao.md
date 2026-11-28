# Comparação das cópias do AVDC — porta e banco
**Data/hora:** 2026-11-28 14:18  
**Tarefa:** Localizar as duas cópias do AVDC, comparar, levantar porta e banco (somente leitura)

---

## Passo 1 — Localizar as duas cópias

**Busca executada:**
```
find /mnt/DADOS/cerebroia -maxdepth 3 -type d -iname "*avdc*"
find /mnt/DADOS -maxdepth 4 -type d -iname "*avdc*"
find ~ -maxdepth 2 -type d -iname "*avdc*"
ls ~/AVDC
```

**Resultado:**

> **Não existe pasta AVDC dentro de `/mnt/DADOS/cerebroia`.**

O arquivo `/mnt/DADOS/cerebroia/docs/AVDC.md` criado na Tarefa 5 é apenas um apontamento de texto, não uma cópia do código. A busca recursiva em toda a árvore de `/mnt/DADOS/cerebroia` não retornou nenhum diretório com nome AVDC.

**Cópias encontradas fora do CEREBROIA:**

| Caminho | Tipo |
|---|---|
| `/home/clayyper/AVDC` | Repositório git principal (serviço ativo) |
| `/home/clayyper/avdc7/avdc-7-claude` | Pasta sem git (versão 7, separada) |
| `/home/clayyper/avdc7-backup/avdc7-antes-restore-20261124-2312` | Backup local |
| `/home/clayyper/Downloads/avdc-7-claude` | Download/cópia |
| `/home/clayyper/Downloads/avdc-7-claude-nova` | Download/cópia |
| `/home/clayyper/avdc-mapeador` | Ferramenta de mapeamento (não é o AVDC servidor) |

**Conclusão:** a premissa da tarefa (duas cópias, uma dentro do CEREBROIA) não se confirma. Existe **uma única cópia canônica** do AVDC em `~/AVDC`. As demais pastas são o `avdc7` (projeto diferente), backups e downloads.

---

## Passo 2 — Git da cópia ~/AVDC

```
git -C ~/AVDC rev-parse --show-toplevel
git -C ~/AVDC branch --show-current
git -C ~/AVDC log --oneline -5 --format="%h %ad %s" --date=short
git -C ~/AVDC remote -v
git -C ~/AVDC status --short
```

**Saída:**
```
/home/clayyper/AVDC

main

87b2f09 2026-06-28 619 up
f0b6073 2026-06-28 619 up
7ff84bf 2026-06-28 619
744509c 2026-06-28 617 up
b0e5b60 2026-06-28 614 up

origin  https://github.com/Clayyper/AVDC.git (fetch)
origin  https://github.com/Clayyper/AVDC.git (push)

 M public/app.js
 M public/index.html
 M public/style.css
 M server.js
 M src/routes/ai.js
?? package-lock.json
?? src/routes/cortex.js
```

5 arquivos modificados (não commitados); 2 não rastreados (`package-lock.json` e `src/routes/cortex.js`).

---

## Passo 3 — Comparação entre cópias

Não aplicável: **só existe uma cópia com código** (`~/AVDC`). Nenhum `diff` a executar.

---

## Passo 4 — Datas de modificação dos arquivos alterados

```
stat -c '%y %n' ~/AVDC/public/app.js ~/AVDC/public/index.html ~/AVDC/public/style.css ~/AVDC/server.js ~/AVDC/src/routes/ai.js ~/AVDC/src/routes/cortex.js
```

| Arquivo | Última modificação |
|---|---|
| `public/app.js` | 2026-11-24 21:19 |
| `public/index.html` | 2026-11-24 21:19 |
| `public/style.css` | 2026-11-24 21:19 |
| `server.js` | 2026-11-24 21:19 |
| `src/routes/ai.js` | 2026-11-24 21:19 |
| `src/routes/cortex.js` | 2026-11-24 21:19 (não rastreado) |

Todos modificados na mesma sessão em 2026-11-24 21:19.

---

## Passo 5 — Porta e banco

### Fonte: `.env` (nomes das variáveis apenas)
```
PORT=<oculto>
SESSION_SECRET=<oculto>
DATABASE_URL=<oculto>
```
3 variáveis; valor de PORT lido separadamente (não é credencial):

```
grep "^PORT=" ~/AVDC/.env
→ PORT=3002
```

### Fonte: `server.js` (linhas relevantes)
```javascript
const PORT = process.env.PORT || 3000;   // linha 32 — porta com fallback 3000
app.listen(PORT, ...)                     // linha 73
// log: "AVDC V6.0.18 rodando na porta 3002"  (PORT=3002 do .env)
```

### Fonte: `src/db.js` (linhas relevantes)
```javascript
// Usa DATABASE_URL do Render.
// Se DATABASE_URL não configurada → aviso de console
const pool = new Pool({
  connectionString: process.env.DATABASE_URL,
  ssl: process.env.DATABASE_URL && process.env.DATABASE_URL.includes("render.com")
  // SSL ativo quando URL contém "render.com"
})
```

**Resumo porta e banco:**

| Item | Valor |
|---|---|
| Porta | `3002` (via `PORT` no .env) |
| Fallback de porta | `3000` (hardcoded em server.js) |
| Banco | PostgreSQL remoto via `DATABASE_URL` (`<oculto>`) |
| Provedor banco | Render.com (inferido da lógica SSL no db.js) |
| Banco local/SQLite | Não identificado |

---

## Passo 6 — Status do serviço avdc.service

```
systemctl --user status avdc.service --no-pager | head -15
```

```
● avdc.service - AVDC v6 - IA busca semântica
     Loaded: loaded (/home/clayyper/.config/systemd/user/avdc.service; enabled; preset: enabled)
     Active: active (running) since Sat 2026-11-28 13:59:15 -03; 20min ago
   Main PID: 1884 (node)
      Tasks: 11 (limit: 3566)
     Memory: 19M (peak: 26.6M)
        CPU: 923ms
             └─1884 /usr/bin/node server.js

nov 28 13:59:15 HDDEV5 systemd[1014]: Started avdc.service - AVDC v6 - IA busca semântica.
nov 28 13:59:16 HDDEV5 node[1884]: AVDC V6.0.18 rodando na porta 3002
```

```
ss -ltnp | grep node
```

```
LISTEN  0  511  0.0.0.0:3000  0.0.0.0:*  users:(("node",pid=1376,fd=21))   ← cerebroia
LISTEN  0  511        *:3002        *:*  users:(("node",pid=1884,fd=22))   ← avdc  (este)
LISTEN  0  511        *:3001        *:*  users:(("node",pid=1365,fd=22))   ← advc
```

AVDC confirmado em `:3002`, PID 1884, rodando há ~20 min sem reinicializações.

---

## Resumo (3 linhas)

Não existe cópia do AVDC dentro de `/mnt/DADOS/cerebroia` — a premissa da tarefa não se confirma; o `docs/AVDC.md` é apenas um apontamento de texto criado na Tarefa 5. A única cópia com código é `~/AVDC` (branch `main`, remote `github.com/Clayyper/AVDC.git`), com 5 arquivos modificados desde 2026-11-24 ainda não commitados. O servidor roda na porta `3002` (variável `PORT` no `.env`), usa PostgreSQL remoto via `DATABASE_URL` em Render.com, e está ativo (PID 1884, 19 MB RAM, uptime desde 13:59 de hoje).
