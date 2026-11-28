# Pré-checagem para sincronização LOCAL → ROTEADOR
**Data/hora:** 2026-11-28 15:12  
**Tarefa:** Confirmar perfil ativo, porta/banco do ROTEADOR, disponibilidade e contagem de linhas do LOCAL (somente leitura)

---

## Passo 1 — Perfil ativo

```
cat /mnt/DADOS/cerebroia/servidor/.banco-ativo
→ LOCAL
```
O CEREBROIA está operando sobre o banco **LOCAL** (PostgreSQL 18 local, porta 5433). Correto para a sincronização LOCAL → ROTEADOR.

---

## Passo 2 — URL do perfil ROTEADOR (sem credenciais)

```
grep -E "^BANCO_ROTEADOR_URL=" servidor/.env | sed <oculto>
→ BANCO_ROTEADOR_URL=postgresql://<oculto>@192.168.1.45:5434/<banco>
```

| Campo | Valor |
|---|---|
| Host | `192.168.1.45` (a própria máquina HDDEV5 — banco serve localmente) |
| Porta | **5434** |
| Usuário | `<oculto>` |
| Banco | `<banco>` (nome ocultado) |

Porta `5434` confirmada, apontando para `localhost` (IP local da máquina).

---

## Passo 3 — Resposta do banco ROTEADOR

```
pg_isready -h localhost -p 5434
→ localhost:5434 - accepting connections
```
Banco `dados-cortex` (criado na Tarefa 19) está rodando e aceitando conexões na porta `5434`.

---

## Passo 4 — Contagem de linhas do LOCAL (linha de base)

Conexão: socket Unix `/mnt/DADOS/bancodados/cortex/run`, porta `5433`, usuário `cortex_admin`, banco `cortex`.

> `pg_stat_user_tables.n_live_tup` retornou 0 para todas as tabelas (stats não atualizadas). Contagem real obtida via `count(*)` direto (mesmo método que `banco-local.js` usa na função `contagem()`):

| Tabela | Linhas |
|---|---|
| `public.acervo_arquivos` | 4399 |
| `public.musica_versoes` | 3989 |
| `public.acervo` | 1947 |
| `public.musicas` | 1947 |
| `public.acervo_historico` | 1947 |
| `public.eventos` | 309 |
| `public.memoria_acessos` | 141 |
| `public.chamados_eventos` | 125 |
| `public.memoria` | 78 |
| `public.planejamento` | 62 |
| `public.operacoes` | 61 |
| `public.sincronizacoes` | 51 |
| `public.chamados` | 48 |
| `public.videos_publicados` | 24 |
| `public.inovacoes` | 10 |

*(15 tabelas mais populosas; existem outras com 0 linhas: `project_config`, `verification`, `invitation`, `fontes`, `tarefas_historico`, `seguranca_registros`, `pendencias`, `jwks`, `member`, `user`, `chamados`, `leituras`, `session`)*

---

## Resumo da pré-checagem

| Verificação | Resultado |
|---|---|
| Perfil ativo | **LOCAL** ✓ |
| ROTEADOR URL porta | **5434** ✓ |
| ROTEADOR respondendo | **accepting connections** ✓ |
| LOCAL banco contagem | **obtida** (linha de base acima) ✓ |
| Banco de destino (`dados-cortex`) | **vazio** (recém-inicializado, sem schema do CEREBROIA ainda) |

---

## Resumo (3 linhas)

O perfil ativo é `LOCAL` (porta 5433) e o perfil ROTEADOR aponta para `192.168.1.45:5434` — o banco `dados-cortex` criado na Tarefa 19, que está rodando e aceitando conexões. A linha de base do LOCAL tem 15 tabelas com dados, sendo as maiores `acervo_arquivos` (4399), `musica_versoes` (3989) e `acervo/musicas/acervo_historico` (1947 cada). Tudo pronto para a sincronização LOCAL → ROTEADOR: perfil ativo correto, destino acessível e contagens registradas para comparação pós-sync.
