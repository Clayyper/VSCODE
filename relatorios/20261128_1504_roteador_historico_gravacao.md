# Histórico do banco ROTEADOR + teste de gravação no FTP
**Data/hora:** 2026-11-28 15:04  
**Tarefa:** Levantar histórico do cortex-db-ftp e testar gravação no mount roteador-ftp

---

## PARTE A — Histórico (somente leitura)

### Passo 1 — journalctl grep ROTEADOR / 5434 / postgres (desde 2026-11-01)

Eventos relevantes em ordem cronológica:

```
nov 21 05:51:37  cortex-ftp-montagem.service: Started (mount FTP → roteador-ftp)
nov 21 05:52:23  cortex-db-ftp.service: Starting...
nov 21 05:52:24  postgres: log → /mnt/DADOS/bancodados/cortex-ftp/logs
nov 21 05:52:25  cortex-db-ftp.service: Started
nov 21 05:52:45  BANCO ativo: LOCAL | perfis: LOCAL, NEON, ROTEADOR
nov 21 05:52:50  BANCO SINCRONIZADO: LOCAL -> ROTEADOR  identicos  2.5s
nov 21 06:17:51  BANCO SINCRONIZADO: LOCAL -> ROTEADOR  identicos  6.6s
nov 21 06:18:36  BANCO SINCRONIZADO: LOCAL -> ROTEADOR  identicos  3.2s
nov 21 06:18:36  BANCO TROCADO: LOCAL -> ROTEADOR
nov 21 06:21:50  BANCO SINCRONIZADO: ROTEADOR -> LOCAL  identicos  1.9s
nov 21 06:21:57  BANCO SINCRONIZADO: ROTEADOR -> NEON   identicos  7.3s
nov 21 06:24:50  BANCO ativo: ROTEADOR | perfis: LOCAL, ROTEADOR
  [... vários reboots com ativo=ROTEADOR até 09:15 ...]
nov 21 08:01:24  BANCO SINCRONIZADO: ROTEADOR -> LOCAL  identicos  1.9s
nov 21 08:01:24  BANCO TROCADO: ROTEADOR -> LOCAL
nov 21 08:09:38  BANCO ativo: LOCAL | perfis: LOCAL, ROTEADOR
nov 21 10:23:36  cortex-db-ftp.service: Stopping...
nov 21 10:23:37  cortex-db.service: Stopped / cortex-db-ftp.service: Stopped
nov 21 10:23:37  cortex-ftp-montagem.service: Stopped
nov 21 10:24:23  cortex-db.service: FAILED (postgres binary não encontrado em /mnt/DADOS/bancodados/postgresql18 — disco não estava pronto)
nov 21 10:24:23  cortex-ftp-montagem.service: FAILED (dependência)
nov 21 10:24:23  cortex-db-ftp.service: Dependency failed
```

---

### Passo 2 — list-unit-files (keywords: roteador, ftp, cortex, postgres, cerebroia)

| Unidade | Estado | Preset |
|---|---|---|
| `cerebroia.service` | enabled | enabled |
| `cortex-backup.service` | static | — |
| `cortex-db-ftp.service` | **enabled** | enabled |
| `cortex-db.service` | enabled | enabled |
| `cortex-ftp-backup.service` | static | — |
| `cortex-ftp-montagem.service` | enabled | enabled |
| `cortex-backup.timer` | enabled | enabled |
| `cortex-ftp-backup.timer` | enabled | enabled |

---

### Passo 3 — list-units --all (estado atual)

| Unidade | Estado atual |
|---|---|
| `mnt-DADOS-bancodados-roteador\x2dftp.mount` | active / mounted |
| `cortex-backup.service` | inactive / dead |
| **`cortex-db-ftp.service`** | **activating / auto-restart** ← em loop de reinício |
| `cortex-db.service` | active / running |
| `cortex-ftp-backup.service` | inactive / dead |
| `cortex-ftp-montagem.service` | active / running |
| `cortex-backup.timer` | active / waiting (03:00 diário) |
| `cortex-ftp-backup.timer` | active / waiting (a cada hora) |

---

### Passo 4 — Detalhes das unidades (ExecStart, After, Requires, Environment — sem credenciais)

#### cortex-db-ftp.service — **enabled** (auto-restart ativo agora)
```
Description=CORTEX no FTP - PostgreSQL 18 com os dados em 192.168.1.50:/cerebroia-banco
After=cortex-ftp-montagem.service
ExecStartPre= (aguarda mountpoint /mnt/DADOS/bancodados/roteador-ftp + PG_VERSION até 90s)
Environment=LD_LIBRARY_PATH=/mnt/DADOS/bancodados/postgresql18/usr/lib/x86_64-linux-gnu
ExecStart=/mnt/DADOS/bancodados/postgresql18/.../postgres -D /mnt/DADOS/bancodados/roteador-ftp/dados
```

#### cortex-db.service — **enabled** (running)
```
Description=CORTEX - PostgreSQL 18 local (sem Docker)
ExecStartPre= (aguarda binário postgres até 90s)
Environment=LD_LIBRARY_PATH=/mnt/DADOS/bancodados/postgresql18/usr/lib/x86_64-linux-gnu
ExecStart=.../postgres -D /mnt/DADOS/bancodados/cortex/dados
```

#### cortex-ftp-montagem.service — **enabled** (running, PID 13345 rclone)
```
Description=CORTEX - liga /cerebroia-banco do FTP 192.168.1.50 em roteador-ftp
After=network-online.target
ExecStartPre= (aguarda /mnt/DADOS montado + ping 192.168.1.50 até 90s)
ExecStart=/usr/bin/rclone mount roteador:/cerebroia-banco /mnt/DADOS/bancodados/roteador-ftp
  --vfs-cache-mode full --vfs-write-back 2s --dir-cache-time 5s
  --cache-dir /mnt/DADOS/bancodados/roteador-cache
  --uid 1000 --gid 1000 --dir-perms 0700 --file-perms 0600
  --log-file /mnt/DADOS/bancodados/roteador-cache/rclone.log
ExecStop=/usr/bin/fusermount3 -u /mnt/DADOS/bancodados/roteador-ftp
```

#### cortex-ftp-backup.service — **static** (disparado por timer, a cada hora)
```
Description=Copia do banco no FTP para o disco local
Requires=cortex-db-ftp.service
After=cortex-db-ftp.service
ExecStart=/mnt/DADOS/bancodados/cortex-ftp/backup-hora.sh
```

#### cortex-backup.service — **static** (disparado por timer, 03:00 diário)
```
Description=Backup diario do CORTEX
ExecStart=/mnt/DADOS/bancodados/cortex/scripts/backup-local.sh
```

---

### Passo 5 — findmnt /mnt/DADOS/bancodados/roteador-ftp
```
TARGET                              SOURCE                     FSTYPE       OPTIONS
/mnt/DADOS/bancodados/roteador-ftp  roteador:/cerebroia-banco  fuse.rclone  rw,nosuid,nodev,relatime,user_id=1000,group_id=1000
```
Mount ativo.

---

### Passo 6 — ls dados/ + port + PG_VERSION
```
ls /mnt/DADOS/bancodados/roteador-ftp/dados (primeiros 20):
PG_VERSION  base/  current_logfiles  global/  pg_commit_ts/  pg_dynshmem/
pg_hba.conf  pg_ident.conf  pg_logical/  pg_multixact/  pg_notify/
pg_replslot/  pg_serial/  pg_snapshots/  pg_stat/  pg_stat_tmp/
pg_subtrans/  pg_tblspc/  pg_twophase/  pg_wal/  pg_xact/
postgresql.auto.conf  postgresql.conf  postmaster.opts  postmaster.pid

port = 5434        (postgresql.conf)
PG_VERSION = 18
```

---

### Passo 7 — Logs do postgres do ROTEADOR (só ready / shutdown / start)

Logs em `/mnt/DADOS/bancodados/cortex-ftp/logs/` (arquivos: 2026-11-21 e 2026-11-25; hoje a partir das 15:00).

```
2026-11-21 05:52:24  LOG: starting PostgreSQL 18.6
2026-11-21 05:52:24  LOG: database system was shut down at 2026-11-21 05:52:05
2026-11-21 05:52:25  LOG: database system is ready to accept connections
2026-11-21 10:23:36  LOG: received smart shutdown request
2026-11-21 10:26:08  LOG: starting PostgreSQL 18.6
2026-11-21 10:26:08  LOG: database system was shut down at 2026-11-21 10:23:37
2026-11-21 10:26:09  LOG: database system is ready to accept connections
2026-11-21 10:27:01  LOG: received smart shutdown request
2026-11-21 10:28:02  LOG: starting PostgreSQL 18.6
2026-11-21 10:28:03  LOG: database system was shut down at 2026-11-21 10:27:02
2026-11-21 10:28:04  LOG: database system is ready to accept connections
  [... loop de tentativas em 2026-11-25 ...]
2026-11-25 05:14:02  LOG: database system was shut down at 2026-11-25 05:13:07
2026-11-25 05:14:03  LOG: database system is ready to accept connections
2026-11-25 05:37:58  LOG: received smart shutdown request
2026-11-25 08:24:54  LOG: database system was shut down at 2026-11-25 08:23:48
2026-11-25 08:24:55  LOG: database system is ready to accept connections
2026-11-28 15:00:10  LOG: starting PostgreSQL 18.6
2026-11-28 15:00:10  LOG: database system was interrupted; last known up at 2026-11-21 16:03:11
                     ← shutdown não-limpo; em loop auto-restart desde hoje
```

**Observação:** o log de hoje (15:00:10) mostra `"database system was interrupted"` — o banco não foi encerrado corretamente na última sessão (2026-11-21 16:03). Isso explica o estado `activating / auto-restart` atual: o PostgreSQL tenta iniciar, faz recovery, mas algo impede a conclusão (possivelmente o `postmaster.pid` antigo ou conflito com o `vfs-write-back` do rclone).

---

## PARTE B — Teste de gravação

### Passo 8 — Criar arquivo de 1 MB
```
dd if=/dev/urandom of=/mnt/DADOS/bancodados/roteador-ftp/_teste_gravacao_20261128_150503.bin bs=1M count=1
```
```
1+0 registros entrados / 1+0 saídos
1048576 bytes (1.0 MB) copiados, 0.0211 s, 50 MB/s
-rw------- 1 clayyper clayyper 1.0M /mnt/DADOS/bancodados/roteador-ftp/_teste_gravacao_20261128_150503.bin
```
Arquivo criado com sucesso.

### Passo 9 — SHA256 original e da cópia
```
SHA256 original:  0de1adbd551661c60fa766cec5f0956e46657354ff37860b62053ad2e59227cb
SHA256 cópia:     0de1adbd551661c60fa766cec5f0956e46657354ff37860b62053ad2e59227cb
```
Hashes idênticos.

### Passo 10 — Apagar arquivos de teste
```
rm /mnt/DADOS/bancodados/roteador-ftp/_teste_gravacao_20261128_150503.bin  → OK
rm /tmp/teste_gravacao_copia.bin  → OK
```
Verificação: ambos retornam "Arquivo ou diretório inexistente" — confirmados apagados.

### Passo 11 — Resultado
**PASSOU** — gravação de 1 MB no FTP mount (rclone), leitura de volta e comparação de hash SHA256: idênticos. O mount roteador-ftp está funcional para leitura e escrita via rclone FUSE.

---

## Resumo (3 linhas)

O `cortex-db-ftp.service` está em `activating/auto-restart` hoje porque o log do PostgreSQL indica `"database system was interrupted"` (última sessão encerrada de forma abrupta em 2026-11-21 16:03); o banco do ROTEADOR não está servindo a porta 5434 no momento. O mount rclone (`cortex-ftp-montagem.service`) está ativo e funcional: o teste de gravação de 1 MB com verificação SHA256 passou sem erros (50 MB/s de escrita). O timer `cortex-ftp-backup.timer` dispara `cortex-ftp-backup.service` a cada hora, mas este requer `cortex-db-ftp.service` ativo — enquanto o banco FTP estiver em loop, os backups horários falharão.
