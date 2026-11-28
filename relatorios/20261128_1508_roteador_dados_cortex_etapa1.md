# Banco novo no FTP (dados-cortex) — Etapa 1 de 2
**Data/hora:** 2026-11-28 15:08  
**Tarefa:** Criar e inicializar dados-cortex no FTP, copiar conf do antigo, subir manualmente na porta 5434

---

## Passo 1 — Pré-checagens

### findmnt
```
TARGET                              SOURCE                     FSTYPE       OPTIONS
/mnt/DADOS/bancodados/roteador-ftp  roteador:/cerebroia-banco  fuse.rclone  rw,nosuid,nodev,...
```

### df -h
```
roteador:/cerebroia-banco  1,0P  0  1,0P  0%  /mnt/DADOS/bancodados/roteador-ftp
```
Espaço disponível: ~1 PB (relatado pelo FTP/rclone).

### ls /mnt/DADOS/bancodados/roteador-ftp/
```
dados
```
`dados-cortex` **não existia** antes desta tarefa. Confirmado.

### pg_controldata do diretório antigo
```
pg_control version number:  1800
Catalog version number:     202506291
Database cluster state:     in production
pg_control last modified:   sáb 21 nov 2026 16:03:11
```
*(PG 18 não inclui lc_collate/lc_ctype no pg_controldata.)*

### Locale determinado por referência cruzada
Ambos os bancos existentes (`cortex/dados` e `roteador-ftp/dados`) têm em `postgresql.conf`:
```
lc_messages = 'C.UTF-8'
lc_monetary = 'C.UTF-8'
lc_numeric  = 'C.UTF-8'
lc_time     = 'C.UTF-8'
```
**Locale adotado para initdb: `C.UTF-8`**

---

## Passo 2 — Parar cortex-db-ftp.service

```
systemctl --user stop cortex-db-ftp.service   → OK
systemctl --user is-active cortex-db-ftp.service → failed
```
Estado `failed` (não `active`) confirma que o loop foi interrompido. Nenhum outro serviço tocado.

---

## Passo 3 — Criar e inicializar dados-cortex

```
mkdir /mnt/DADOS/bancodados/roteador-ftp/dados-cortex  → OK
```

```
initdb -D /mnt/DADOS/bancodados/roteador-ftp/dados-cortex \
       -E UTF8 --locale=C.UTF-8 -U postgres --auth=trust
```

Saída completa:
```
The database cluster will be initialized with locale "C.UTF-8".
The default text search configuration will be set to "english".
Data page checksums are enabled.
fixing permissions on existing directory ... ok
creating subdirectories ... ok
selecting dynamic shared memory implementation ... posix
selecting default "max_connections" ... 100
selecting default "shared_buffers" ... 128MB
selecting default time zone ... America/Sao_Paulo
creating configuration files ... ok
running bootstrap script ... ok
performing post-bootstrap initialization ... ok
syncing data to disk ... ok
Success.
```
**initdb concluído sem erros.** Banco vazio, usuário superuser `postgres`, auth `trust`.

---

## Passo 4 — Copiar configuração do antigo

```
cp dados/postgresql.conf  → dados-cortex/postgresql.conf   OK
cp dados/pg_hba.conf      → dados-cortex/pg_hba.conf       OK
```

Verificação das linhas relevantes em `dados-cortex/postgresql.conf`:
```
port                  = 5434
listen_addresses      = '*'
unix_socket_directories = '/mnt/DADOS/bancodados/cortex-ftp/run'
```
Porta `5434` confirmada. `postmaster.pid` **não** foi copiado.

---

## Passo 5 — Subir banco novo manualmente (sem registrar serviço)

```
pg_ctl -D /mnt/DADOS/bancodados/roteador-ftp/dados-cortex \
       -l /mnt/DADOS/bancodados/roteador-ftp/dados-cortex/startup.log \
       start -w -t 60
```
```
waiting for server to start..... done
server started
```

```
pg_isready -h localhost -p 5434
→ localhost:5434 - accepting connections
```

**Banco novo rodando na porta 5434, diretório `dados-cortex`, sem alterar nenhum arquivo de serviço.**

---

## Estado atual

| Item | Estado |
|---|---|
| `cortex-db-ftp.service` | **failed** (parado manualmente, sem loop) |
| `cortex-db.service` | active / running (banco LOCAL, porta 5433 — não tocado) |
| `cortex-ftp-montagem.service` | active / running (mount FTP — não tocado) |
| Banco `dados-cortex` | **rodando manualmente**, porta `5434`, aceitando conexões |
| Banco `dados` (antigo) | intacto, não iniciado, não alterado |

---

## Resumo (3 linhas)

O diretório `dados-cortex` foi criado no FTP e inicializado com `initdb` (PG 18, UTF8, locale C.UTF-8, auth trust, superuser `postgres`) sem erros. Os arquivos `postgresql.conf` e `pg_hba.conf` do banco antigo foram copiados, mantendo `port = 5434`. O banco novo está rodando manualmente e respondendo em `localhost:5434`; nenhum arquivo de serviço foi alterado e o diretório `dados` antigo não foi tocado.
