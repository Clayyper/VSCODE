# Perfil ROTEADOR e sincronização do CEREBROIA
**Data/hora:** 2026-11-28 14:58  
**Tarefa:** Verificar definição do perfil ROTEADOR e o que a sincronização faz (somente leitura)

---

## Passo 1 — grep ROTEADOR / sincroniz / pg_dump / rclone (arquivo banco-local.js)

Linhas relevantes encontradas (sem valores):

```
banco-local.js:4    // BANCO_<NOME>_PAUSADO=1 tira o perfil das sincronizações (sem apagar nada)
banco-local.js:13   ROTULOS = { LOCAL: "🏠 Local (HDDEV5)", ROTEADOR: "📡 Roteador (FTP)", NEON: "☁️ Neon (nuvem)" }
banco-local.js:50   // ---- Sincronizar: copia TODOS os dados de um perfil para outro ----
banco-local.js:51   // 1) backup do destino; 2) pg_dump origem | psql destino numa transação só
banco-local.js:70   async function sincronizar(de, para)
banco-local.js:71   if (copiando) throw Error("Já tem uma sincronização em andamento.")   ← mutex
banco-local.js:75   const backup = path.join(BACKUPS, `antes_sincronizar_${para}_${carimbo}.dump`)
banco-local.js:76   await rodar(["pg_dump", "-d", PERFIS[para].url, "-Fc", ..., "-f", backup])   ← backup do DESTINO
banco-local.js:80   spawn(PG, ["pg_dump", "-d", PERFIS[de].url, "--clean", "--if-exists", ...])  ← dump da ORIGEM
banco-local.js:80   spawn(PG, ["psql", "-d", PERFIS[para].url, "--single-transaction", ...])    ← grava no DESTINO
banco-local.js:93   console.log("BANCO SINCRONIZADO:", de, "->", para, ...)
banco-local.js:99   async function sincronizarTodos()   ← copia ativo → todos os outros
banco-local.js:102  feitos.push(await sincronizar(ativo, nome))
banco-local.js:110  POST /casa/banco/sincronizar   ← rota HTTP da sincronização direta
banco-local.js:114  de=ATIVO para=TODOS → sincronizarTodos()
banco-local.js:118  sincronizar(de, para)   ← par específico
banco-local.js:131  // Regra do Clay: ao trocar, PRIMEIRO sincroniza todos; se falhar, não troca
banco-local.js:133  sincronizarTodos()   ← chamado pelo POST /casa/banco (troca de banco ativo)
servidor.js:100     /casa/banco e /casa/banco/sincronizar → banco-local.tratar(req, res)
```

---

## Passo 2 — Perfis: variável, tipo e relação com roteador-ftp

| Perfil | Variável de URL | Tipo de conexão | Rótulo / observação |
|---|---|---|---|
| `LOCAL` | `BANCO_LOCAL_URL` (ou `DATABASE_URL`) | PostgreSQL — conexão TCP, porta `5433` | `🏠 Local (HDDEV5)` — processo ativo: `cortex-db.service`, data dir `/mnt/DADOS/bancodados/cortex/dados` |
| `ROTEADOR` | `BANCO_ROTEADOR_URL` | PostgreSQL — conexão TCP (valor oculto) | `📡 Roteador (FTP)` — relacionado ao banco montado via rclone; data dir visível em `/mnt/DADOS/bancodados/roteador-ftp/dados` com `port = 5434` em `postgresql.conf` |
| `NEON` | `BANCO_NEON_URL` | PostgreSQL — conexão remota (Neon cloud) | `BANCO_NEON_PAUSADO=1` → excluído de todas as sincronizações |

**Relação ROTEADOR ↔ roteador-ftp:** o data dir montado em `/mnt/DADOS/bancodados/roteador-ftp/dados` tem `PG_VERSION=18` e `port=5434`. Esse é o data dir do PostgreSQL que o perfil ROTEADOR conecta. A montagem rclone (FTP → FUSE) torna esse diretório acessível localmente como se fosse um disco; uma instância PostgreSQL 18 precisaria rodar apontando para esse data dir para servir a porta 5434. **Nota:** na Tarefa 8, `ss -ltnp` mostrou apenas porta 5433 ativa — a porta 5434 não estava escutando naquele momento, o que significa que o PostgreSQL do ROTEADOR pode não estar em execução agora.

---

## Passo 3 — O que a sincronização faz (linguagem simples)

A sincronização **não copia arquivos brutos** de diretório de dados nem usa `rsync`. Ela opera em nível SQL, usando `pg_dump` e `psql`:

**Passos em ordem:**

1. **Backup do destino** (`banco-local.js:75-77`): antes de qualquer alteração, faz `pg_dump -Fc` do banco de *destino* e salva em `/mnt/DADOS/bancodados/cortex/backups/antes_sincronizar_<DESTINO>_<timestamp>.dump`. Se esse passo falhar, tudo para.

2. **Dump da origem → gravação no destino** (`banco-local.js:80-90`): abre dois processos em paralelo:
   - `pg_dump` lê da *origem* com `--clean --if-exists` (gera SQL que faz `DROP … IF EXISTS` de cada objeto antes de recriar) e exclui o schema `neon_auth` (interno do Neon)
   - `psql` recebe esse SQL e executa no *destino* com `--single-transaction` e `ON_ERROR_STOP=1`

3. **Verificação de contagem** (`banco-local.js:63-67`): após a gravação, conta linhas de todas as tabelas nas duas pontas e compara. Reporta se ficaram idênticos ou lista as diferenças.

**Sobrescreve o destino?** Sim — `--clean --if-exists` gera `DROP TABLE … CASCADE` para cada tabela antes de recriar e reinserir os dados. O destino é completamente substituído pelo conteúdo da origem.

**Apaga algo antes?** Não apaga o backup criado no passo 1. Os `DROP` são parte do SQL que `psql` executa dentro da transação — se a operação falhar no meio, a transação é revertida e o destino volta ao estado anterior (graças ao `--single-transaction`).

**Proteção contra falha parcial:** a flag `--single-transaction` garante que ou tudo é aplicado ou nada é — sem estado inconsistente no destino.

---

## Passo 4 — Funções que disparam a sincronização

| Função | Arquivo | Linha | Disparador | Confirmação prévia? |
|---|---|---|---|---|
| `sincronizar(de, para)` | `banco-local.js` | 70 | Chamada direta; `POST /casa/banco/sincronizar` com `{de, para}` explícitos | **Não** — executa imediatamente após autenticação com `SENHA_LOCAL_SHA256` |
| `sincronizarTodos()` | `banco-local.js` | 99 | `POST /casa/banco/sincronizar` com `{de:"ATIVO", para:"TODOS"}` | **Não** — executa imediatamente |
| `sincronizarTodos()` via troca | `banco-local.js` | 133 | `POST /casa/banco` (troca de banco ativo) — disparada automaticamente antes da troca | **Não** — é pré-condição automática da troca; se falhar, a troca é cancelada |

**Mutex:** a variável `copiando` (`banco-local.js:71`) impede duas sincronizações simultâneas (retorna HTTP 409 se já houver uma em andamento).

**Autenticação:** todas as rotas `/casa/banco` exigem `Authorization: Bearer <senha>` validado contra `SENHA_LOCAL_SHA256`. Sem autenticação correta → HTTP 401, nenhuma operação é executada.

**Não há confirmação de "tem certeza?"** no servidor. A proteção real é: (a) autenticação obrigatória, (b) backup automático do destino antes de qualquer alteração, (c) transação atômica.

---

## Resumo (3 linhas)

O perfil ROTEADOR (`BANCO_ROTEADOR_URL`, rótulo "📡 Roteador (FTP)") aponta para um PostgreSQL 18 cujo data dir está montado via rclone em `/mnt/DADOS/bancodados/roteador-ftp/dados` (porta 5434), mas essa instância não estava ativa na última verificação. A sincronização opera em nível SQL (`pg_dump --clean | psql --single-transaction`): primeiro faz backup do destino em `.dump`, depois substitui completamente o conteúdo do destino pela origem via DROPs + INSERTs atômicos — sem confirmação prévia, mas com rollback automático em caso de falha. A troca de banco ativo (`POST /casa/banco`) dispara `sincronizarTodos()` automaticamente como pré-condição, e só efetua a troca se todas as sincronizações forem bem-sucedidas.
