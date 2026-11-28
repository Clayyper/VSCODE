# Mapeamento do FTP 192.168.1.50
**Data/hora:** 2026-11-28 14:55  
**Tarefa:** Estado de conectividade, serviço de montagem, ponto de montagem e listagem do FTP (somente leitura)

---

## Passo 1 — Conectividade

### ping -c2 -W2 192.168.1.50
```
PING 192.168.1.50 (192.168.1.50) 56(84) bytes of data.
64 bytes from 192.168.1.50: icmp_seq=1 ttl=64 time=0.859 ms
64 bytes from 192.168.1.50: icmp_seq=2 ttl=64 time=0.538 ms
2 packets transmitted, 2 received, 0% packet loss
rtt min/avg/max = 0.538/0.698/0.859 ms
```
Host responde ao ping — na mesma sub-rede local (TTL=64, latência <1ms).

### nc -zv -w5 192.168.1.50 21
```
Connection to 192.168.1.50 21 port [tcp/ftp] succeeded!
```

### nc -zv -w5 192.168.1.50 22
```
Connection to 192.168.1.50 22 port [tcp/ssh] succeeded!
```

Portas 21 (FTP) e 22 (SSH) abertas e respondendo.

---

## Passo 2 — Estado do serviço de montagem

### systemctl --user status cortex-ftp-montagem.service (12 linhas)
```
● cortex-ftp-montagem.service - CORTEX - liga a pasta /cerebroia-banco do FTP 192.168.1.50 em /mnt/DADOS/bancodados/roteador-ftp
     Loaded: loaded (/home/clayyper/.config/systemd/user/cortex-ftp-montagem.service; enabled; preset: enabled)
     Active: active (running) since Sat 2026-11-28 14:52:53 -03; 2min 24s ago
   Main PID: 13345 (rclone)
     Status: "[14:54] vfs cache: objects 3 (was 3) in use 0, to upload 0, uploading 0, total size 328"
      Tasks: 9 (limit: 3566)
     Memory: 14.6M (peak: 15M)
        CPU: 371ms
```
Serviço ativo (rclone, PID 13345), montado há ~2 min.

### ExecStart (sem credenciais)
```
rclone mount roteador:/cerebroia-banco /mnt/DADOS/bancodados/roteador-ftp
  --vfs-cache-mode full --vfs-write-back 2s --dir-cache-time 5s
  --cache-dir /mnt/DADOS/bancodados/roteador-cache
  --uid 1000 --gid 1000 --dir-perms 0700 --file-perms 0600
  --log-file /mnt/DADOS/bancodados/roteador-cache/rclone.log
  --log-level NOTICE
```
Monta o remote `roteador:/cerebroia-banco` via rclone (FTP configurado no rclone com credenciais armazenadas, não exibidas).

---

## Passo 3 — Ponto de montagem

### findmnt /mnt/DADOS/bancodados/roteador-ftp
```
TARGET                              SOURCE                     FSTYPE       OPTIONS
/mnt/DADOS/bancodados/roteador-ftp  roteador:/cerebroia-banco  fuse.rclone  rw,nosuid,nodev,relatime,user_id=1000,group_id=1000
```

### ls -la /mnt/DADOS/bancodados/roteador-ftp
```
total 4
drwx------  1 clayyper clayyper    0 Nov 28 14:52 .
drwxrwxr-x 10 clayyper clayyper 4096 Nov 24 23:56 ..
drwx------  1 clayyper clayyper    0 Jan  1  2026 dados
```

Uma única pasta visível: `dados/` — data de criação 2026-01-01 (timestamp do FTP/FAT).

### ls /mnt/DADOS/bancodados/roteador-ftp/dados (conteúdo)
```
PG_VERSION          current_logfiles   pg_hba.conf    pg_ident.conf
postgresql.auto.conf postgresql.conf   postmaster.opts postmaster.pid
base/   global/   pg_commit_ts/   pg_dynshmem/   pg_logical/
pg_multixact/   pg_notify/   pg_replslot/   pg_serial/
pg_snapshots/   pg_stat/   pg_stat_tmp/   pg_subtrans/
pg_tblspc/   pg_twophase/   pg_wal/   pg_xact/
```
Estrutura de **data directory PostgreSQL 18** (PG_VERSION=18, porta configurada: `5434`).

---

## Passo 4 — Listagem do FTP via rclone (somente leitura)

`curl --list-only ftp://192.168.1.50/` retornou erro 530 (acesso anônimo negado). Listagem feita via rclone (credenciais já configuradas no sistema):

### Nível raiz do FTP (`roteador:/`)
```
dados/           (2026-01-03)   ← pasta montada pelo serviço
DBKK/            (2026-11-24)
Mesa/            (2026-11-24)   ← vazia
cerebroia-banco/ (2026-11-24)   ← pasta montada pelo serviço
lost+found/      (2026-11-24)
```

### DBKK/ (66 subpastas)
```
recup_dir.1 … recup_dir.66
```
Pastas de recuperação de disco — provável resultado de `photorec` ou `testdisk`. Não é backup do CEREBROIA.

### Mesa/ — vazia (sem conteúdo)

### cerebroia-banco/ (ponto de montagem do serviço)
```
dados/    ← data dir PostgreSQL 18 (mesma estrutura acima)
```

---

## Resumo (3 linhas)

O host `192.168.1.50` está acessível (ping <1ms, portas 21 e 22 abertas); o serviço `cortex-ftp-montagem.service` usa `rclone` para montar `roteador:/cerebroia-banco` em `/mnt/DADOS/bancodados/roteador-ftp` (ativo, PID 13345). O que está exposto é um **data directory PostgreSQL 18** na pasta `dados/` (porta `5434`), que é o banco remoto/roteador do CEREBROIA. No FTP existem também as pastas `DBKK/` (66 `recup_dir.*` — recuperação de disco), `Mesa/` (vazia) e `lost+found/`; nenhuma delas é backup identificado do CEREBROIA.
