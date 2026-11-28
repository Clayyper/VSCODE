# Variável que controla a "Senha local" do CEREBROIA
**Data/hora:** 2026-11-28 14:38  
**Tarefa:** Identificar qual variável do .env valida o login "Senha local" (somente leitura, sem mostrar valores)

---

## Passo 1 — grep no código do servidor

```
grep -rn -i "senha local|senha_local|modo casa|SEGURANCA_SENHA|MEMORIA_LOG_SENHA|login" \
  /mnt/DADOS/cerebroia/servidor --include="*.js" | head -40
```

**Saída (nomes de variável/função apenas, sem valores):**

```
github-local.js:7    // Login: mesma SENHA LOCAL do visualizador (Authorization: Bearer), conferida pelo SHA-256 do .env.
github-local.js:22   process.env.SENHA_LOCAL_SHA256
github-local.js:23   crypto.createHash("sha256").update(m[1]).digest()
github-local.js:40   if (!autorizado(req)) → 401 "Senha local incorreta (modo casa)."
banco-local.js:6     // POST /casa/banco com senha local (Authorization: Bearer). GET /casa/banco.
banco-local.js:37    process.env.SENHA_LOCAL_SHA256
banco-local.js:109   if (!autorizado(req)) → 401 "Senha local incorreta."
servidor.js:97       // Modo casa: tela 🔐 Agentes (senha da área de segurança)
agentes-admin.js:2   // Acesso: cabeçalho X-Seguranca-Token = SEGURANCA_SENHA
agentes-admin.js:18  process.env.SEGURANCA_SENHA_SHA256   ← só o resumo
agentes-admin.js:20  process.env.SEGURANCA_SENHA           ← comparação direta
agentes-admin.js:59  if (!SEGURANCA_SENHA && !SEGURANCA_SENHA_SHA256) → 503
```

---

## Passo 2 — Arquivo, linha e nome da variável

| Arquivo | Linha | Variável / função |
|---|---|---|
| `github-local.js` | 7 | comentário: "SENHA LOCAL … SHA-256 do .env" |
| `github-local.js` | 22 | `process.env.SENHA_LOCAL_SHA256` |
| `github-local.js` | 23 | `crypto.createHash("sha256")` — compara hash da senha recebida |
| `github-local.js` | 40 | função `autorizado(req)` — retorna 401 se falhar |
| `banco-local.js` | 37 | `process.env.SENHA_LOCAL_SHA256` |
| `banco-local.js` | 109 | função `autorizado(req)` — retorna 401 se falhar |
| `agentes-admin.js` | 2 | comentário: "X-Seguranca-Token = SEGURANCA_SENHA" |
| `agentes-admin.js` | 18 | `process.env.SEGURANCA_SENHA_SHA256` |
| `agentes-admin.js` | 20 | `process.env.SEGURANCA_SENHA` |
| `agentes-admin.js` | 59 | guarda: se nenhuma das duas estiver configurada → 503 |

---

## Passo 3 — Variável comparada na validação de login

Existem **dois contextos de autenticação distintos**:

| Contexto | Variável no .env | Mecanismo |
|---|---|---|
| **Senha local do visualizador** (tela de login geral, rotas `/casa/github` e `/casa/banco`) | `SENHA_LOCAL_SHA256` | Cabeçalho `Authorization: Bearer <senha>`; o servidor calcula `sha256(senha_recebida)` e compara com o hash hexadecimal armazenado na variável |
| **Área de segurança** (tela 🔐 Agentes, gerencia `agentes.json`) | `SEGURANCA_SENHA` e/ou `SEGURANCA_SENHA_SHA256` | Cabeçalho `X-Seguranca-Token`; compara diretamente com `SEGURANCA_SENHA` ou com o resumo SHA-256 em `SEGURANCA_SENHA_SHA256` |

**Resposta direta:** a "Senha local" da tela de login é controlada pela variável **`SENHA_LOCAL_SHA256`** — o .env armazena o SHA-256 da senha (não a senha em texto); o servidor recomputa o hash do que o usuário digita e compara os buffers.

---

## Passo 4 — Nomes das variáveis com SENHA em servidor/.env

```
grep -o "^[A-Z_]*SENHA[A-Z_0-9]*" /mnt/DADOS/cerebroia/servidor/.env
```

**Resultado:**
```
SENHA_LOCAL_SHA256
SEGURANCA_SENHA_SHA256
```

Duas variáveis; ambas guardam hashes SHA-256 (nunca a senha em texto). Nenhum valor exibido.

---

## Resumo (3 linhas)

A "Senha local" do visualizador CEREBROIA é controlada pela variável **`SENHA_LOCAL_SHA256`**: o .env armazena o hash SHA-256 da senha e o servidor (`github-local.js` linha 22, `banco-local.js` linha 37) recomputa `sha256(senha_digitada)` via `crypto.createHash` e compara os buffers. A tela 🔐 Agentes usa variável separada (`SEGURANCA_SENHA` / `SEGURANCA_SENHA_SHA256`), autenticada pelo cabeçalho `X-Seguranca-Token`. Nenhum valor de senha ou hash foi exibido.
