# Estado do AVDC após cópia para dentro do CEREBROIA
**Data/hora:** 2026-11-28 14:46  
**Tarefa:** Verificar localização, estado git, serviço e alterações não commitadas do AVDC (somente leitura)

---

## Passo 1 — Onde estão as cópias do AVDC

### ls -la ~/AVDC (primeiras 5 linhas)
```
total 100
drwxrwxr-x 10 clayyper clayyper  4096 Nov 24 21:19 .
drwxr-x--- 41 clayyper clayyper  4096 Nov 28 14:35 ..
-rw-rw-r--  1 clayyper clayyper   123 Nov 24 21:19 .env
drwxrwxr-x  7 clayyper clayyper  4096 Nov 28 14:24 .git
```

### find /mnt/DADOS/cerebroia -maxdepth 3 -type d -iname "*avdc*"
```
(sem resultado)
```
**Nenhuma pasta AVDC dentro do CEREBROIA.** A tarefa menciona "após a cópia para dentro do CEREBROIA", mas essa cópia não existe — apenas o apontamento `docs/AVDC.md` criado na Tarefa 5.

### find server.js em caminhos *AVDC* (excluindo node_modules)
```
/home/clayyper/avdc7/avdc-7-claude/server.js    ← projeto avdc7 (separado)
/home/clayyper/Downloads/avdc-7-claude/server.js ← cópia de download
/home/clayyper/AVDC/server.js                   ← cópia canônica (serviço ativo)
```

Outras referências encontradas em `/mnt/DADOS/BACKUP_UBUNTU/` (versões históricas: v2.7, v3.0, v4.x, v5.0, v6.0.x) — backups somente, sem git ativo.

---

## Passo 2 — Git da única cópia com repositório: ~/AVDC

```
git -C ~/AVDC rev-parse --show-toplevel  →  /home/clayyper/AVDC
git -C ~/AVDC branch --show-current      →  main
git -C ~/AVDC status --short:
 M public/app.js
 M public/index.html
 M public/style.css
 M server.js
 M src/routes/ai.js
?? package-lock.json
?? src/routes/cortex.js

git -C ~/AVDC log --oneline -3:
87b2f09 619 up
f0b6073 619 up
7ff84bf 619
```

5 arquivos modificados (`M`) e 2 não rastreados (`??`), idêntico ao estado das tarefas 6 e 8.

---

## Passo 3 — Qual pasta o serviço usa

```
systemctl --user show avdc.service -p WorkingDirectory -p ExecStart -p MainPID
```
```
MainPID=1884
ExecStart=/usr/bin/node server.js
WorkingDirectory=/home/clayyper/AVDC
```
```
systemctl --user is-active avdc.service  →  active
```

Serviço ativo, PID 1884, diretório `/home/clayyper/AVDC`. Sem alteração desde o boot das 13:59.

---

## Passo 4 — Porta em uso

```
ss -ltnp | grep -E ":3002"
```
```
LISTEN  0  511  *:3002  *:*  users:(("node",pid=1884,fd=22))
```

Confirmado na porta `3002`, mesmo PID do serviço.

---

## Passo 5 — Datas de modificação dos 5 arquivos alterados

```
stat -c '%y %n' ~/AVDC/server.js ~/AVDC/public/app.js ~/AVDC/public/index.html
                ~/AVDC/public/style.css ~/AVDC/src/routes/ai.js
```

| Arquivo | Última modificação |
|---|---|
| `server.js` | 2026-11-23 22:35 |
| `public/app.js` | 2026-11-23 23:15 |
| `public/index.html` | 2026-11-25 02:23 |
| `public/style.css` | 2026-11-25 02:23 |
| `src/routes/ai.js` | 2026-11-23 20:07 |

Todos os 5 arquivos estão presentes e modificados (entre 2026-11-23 e 2026-11-25). **Nenhuma cópia dentro do CEREBROIA** para comparar — só existe a cópia canônica em `~/AVDC`.

---

## Resumo (3 linhas)

Não foi encontrada nenhuma cópia do AVDC dentro de `/mnt/DADOS/cerebroia` — a premissa da tarefa ("após a cópia") não se confirma; só existe o apontamento `docs/AVDC.md`. A única cópia com repositório git ativo é `~/AVDC` (branch `main`, PID 1884, porta `3002`), com as mesmas 5 modificações não commitadas desde 2026-11-23/25. O estado do AVDC é idêntico ao reportado nas Tarefas 6 e 8.
