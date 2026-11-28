# Instalador e configuração inicial do CEREBROIA
**Data/hora:** 2026-11-28 14:32  
**Tarefa:** Localizar instalador/configuração inicial do CEREBROIA em ~/Downloads e /mnt/DADOS (somente leitura)

---

## Passo 1 — ls -la ~/Downloads | head -50

```
total 1218608
drwxr-xr-x  9 clayyper clayyper     12288 Nov 28 13:43 .
drwxr-x--- 41 clayyper clayyper      4096 Nov 28 14:31 ..
-rw-rw-r--  1 clayyper clayyper      6073 Nov 24 06:17 CONTEXTO.md
-rw-rw-r--  1 clayyper clayyper   3694425 Nov  5 05:59 Do_castelo_a_Caverna_(Remix) (1).m4a
  [... arquivos de áudio .m4a e .txt de Nov 5 ...]
-rw-rw-r--  1 clayyper clayyper      1536 Nov 19 03:54 INSTALACAO_VAN_CLAUDE_v1_20261119.md
-rw-rw-r--  1 clayyper clayyper      1361 Nov 24 19:38 INSTRUCAO-PARA-O-AGENTE.md
-rw-rw-r--  1 clayyper clayyper      3098 Nov 19 03:54 MESA_CENTRAL_v1_20261119.md
  [... mais .m4a de Nov 5 ...]
-rw-rw-r--  1 clayyper clayyper     15784 Nov 28 13:33 VSCODE_20261128_163259_f2c4006 (1).bundle
-rw-rw-r--  1 clayyper clayyper     15784 Nov 28 13:33 VSCODE_20261128_163259_f2c4006.bundle
-rw-rw-r--  1 clayyper clayyper     17666 Nov 28 13:42 VSCODE_20261128_164226_bdb03e2.bundle
drwxr-xr-x  3 clayyper clayyper      4096 Nov 24 05:39 avdc-7-claude/
-rw-rw-r--  1 clayyper clayyper     12571 Nov 24 06:06 avdc-7-claude-codigo.zip
drwxrwxr-x  2 clayyper clayyper      4096 Nov 24 06:13 avdc-7-claude-nova/
-rw-r--r--  1 clayyper clayyper 534451850 Nov 20 20:28 chatgpt_26.1117.41037_amd64.deb
-rw-rw-r--  1 clayyper clayyper     82650 Nov 16 15:48 dropbox_2026.09.28_amd64.deb
drwxrwxr-x  3 clayyper clayyper      4096 Nov 22 07:05 engrenagem-1.9.2/
drwx------  33 clayyper clayyper      4096 Nov 22 07:52 engrenagem-1.9.2-perfil-teste/
drwx------  33 clayyper clayyper      4096 Nov 22 07:52 engrenagem-1.9.2-teste-chrome/
-rw-rw-r--  1 clayyper clayyper   6925628 Nov 22 06:55 engrenagem-1.9.2.zip
  [... .deb do Chrome x3 de Nov 5 ...]
-rw-rw-r--  1 clayyper clayyper   1167649 Nov 24 19:37 instalar-avdc-mapeador.sh
-rw-rw-r--  1 clayyper clayyper      3502 Nov 25 10:47 instrucoes_servidor (1).md
-rw-rw-r--  1 clayyper clayyper      3502 Nov 25 10:45 instrucoes_servidor.md
  [... perfis Firefox Nov 22 ...]
```

**Nenhum arquivo com "cerebroia" no nome encontrado em ~/Downloads.**

---

## Passo 2 — find cerebroia -newer /mnt/DADOS/cerebroia/.git

```
find ~/Downloads /mnt/DADOS -maxdepth 4 -iname "*cerebroia*" -newer /mnt/DADOS/cerebroia/.git
```

**Resultado: nenhum arquivo retornado.** Todos os arquivos com "cerebroia" no nome têm data igual ou anterior ao `.git` do repositório.

Busca sem filtro de data (`-newer` removido):

```
/mnt/DADOS/cerebroia                                          ← o próprio repo
/mnt/DADOS/cerebroia/01-GESTAO/MAPA_CEREBROIA.md
/mnt/DADOS/cerebroia/04-MEMORIA/MEMORIA_CEREBROIA_IMPORTACAO.xml
/mnt/DADOS/cerebroia/.git/worktrees/cerebroia-U-004
/mnt/DADOS/cerebroia/03-MENSAGENS/RELATORIOS_CLAUDE/ARQUITETURA_CEREBROIA_CORTEX.xml
/mnt/DADOS/BACKUP_VERCEL/20261121_0421/CEREBROIA-repositorio-completo.bundle
/mnt/DADOS/bancodados/cerebroia-banco-hd
```

---

## Passo 3 — Arquivos de texto com "cerebroia" no nome em ~/Downloads

**Nenhum encontrado.** `find ~/Downloads -maxdepth 2 -iname "*cerebroia*"` não retornou resultados.

---

## Instalador e configuração inicial encontrados no repositório

Embora Downloads não tenha arquivos do CEREBROIA, o próprio repositório contém o instalador:

### /mnt/DADOS/cerebroia/servidor/instalar.sh
- **Data:** 2026-11-21 04:19
- **Função:** Script bash completo de instalação local (systemd). Passos: (1) instala Node 22 se necessário; (2) `npm install`; (3) cria `servidor/.env` a partir de `.env.exemplo` e solicita preenchimento; (4) cria e habilita `cerebroia.service` via `systemctl --user`; verifica `/saude`.
- **Uso:** `bash servidor/instalar.sh` (dentro do repositório clonado)

### /mnt/DADOS/cerebroia/servidor/.env.exemplo
- **Data:** 2026-11-21 04:19
- **Função:** Template de variáveis de ambiente (valores todos vazios, sem credenciais)
- **Variáveis listadas:**
  ```
  DATABASE_URL=          GESTAO_CHAVE_CLAY=       GESTAO_CHAVE_AGENTES=
  CHAMADOS_CHAVE_LEITURA= CHAMADOS_CHAVE_CLAUDE=  MEMORIA_MAPA=
  MEMORIA_LETRA=         MEMORIA_LOG_SENHA=        SEGURANCA_SENHA=
  ALLOWED_GITHUB_LOGIN=  GITHUB_APP_CLIENT_ID=     GITHUB_APP_CLIENT_SECRET=
  OPENAI_API_KEY=        TRANSCRICAO_MODELO=        YOUTUBE_API_KEY=
  YOUTUBE_CANAL=
  PORTA=3000             HOST=127.0.0.1             VERCEL_ENV=production
  ```

### /mnt/DADOS/BACKUP_VERCEL/20261121_0421/ — backup do Vercel
- **Data:** 2026-11-21 04:22
- **Conteúdo** (segundo `LEIA-ME.txt`):
  - `env/` — variáveis (.env.production/preview/development), valores SENSITIVE marcados como `[SENSITIVE]`
  - `projeto/` — configurações do projeto, domínio `cerebroialabfam.vercel.app`, storage Neon "cerebroia"
  - `deployments/` — lista dos últimos 100 deploys + `codigo-producao-6d19a8a.tar.gz` (commit 6d19a8a, 15/11/2026)
  - `CEREBROIA-repositorio-completo.bundle` — repositório git completo (32 MB, todos os branches)
  - Restauração: `git clone CEREBROIA-repositorio-completo.bundle CEREBROIA`
  - **Não copiado:** banco Neon (precisa da connection string do console Neon)

---

## Resumo (3 linhas)

Nenhum arquivo com "cerebroia" no nome existe em `~/Downloads`, e nenhum arquivo cerebroia é mais novo que o próprio diretório `.git` do repositório. O instalador canônico está em `/mnt/DADOS/cerebroia/servidor/instalar.sh` (2026-11-21), com template em `.env.exemplo` contendo os nomes das 18 variáveis necessárias (valores vazios). Existe também um backup completo do projeto Vercel em `/mnt/DADOS/BACKUP_VERCEL/20261121_0421/`, incluindo o bundle git de 32 MB e o código exato que estava em produção no commit `6d19a8a` de 15/11/2026.
