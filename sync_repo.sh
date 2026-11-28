#!/usr/bin/env bash
# Atualiza o repositório local a partir do GitHub (origin), com segurança.
#
# Uso:
#   ./sync_repo.sh            # backup + atualização do branch atual
#
# Comportamento:
#   1. Gera um backup completo (backup_repo.sh) antes de qualquer mudança.
#   2. Busca todos os branches do origin (git fetch --all --prune).
#   3. Se houver alterações locais não commitadas, NÃO atualiza (para não perder trabalho).
#   4. Atualiza o branch atual só com fast-forward (git pull --ff-only). Nunca faz merge ou reset.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LOG_DIR="$HOME/.local/state/vscode-sync"
mkdir -p "$LOG_DIR"
LOG="$LOG_DIR/sync_$(date +%Y%m%d_%H%M%S).log"

log() { echo "[$(date +%H:%M:%S)] $*" | tee -a "$LOG"; }

cd "$REPO" || { log "ERRO: não achei o repositório em $REPO"; exit 1; }

BRANCH="$(git branch --show-current)"
log "Repositório: $REPO | branch: ${BRANCH:-<nenhum>}"

# 1) Backup antes de tudo (falha aqui não impede a checagem, mas é avisada)
if [ -x ./backup_repo.sh ]; then
  if ./backup_repo.sh >>"$LOG" 2>&1; then
    log "Backup criado antes da sincronização."
  else
    log "AVISO: backup falhou (veja $LOG). Sincronização continua."
  fi
else
  log "AVISO: backup_repo.sh não encontrado; pulando backup."
fi

# 2) Busca o estado do GitHub
if ! git fetch --all --prune >>"$LOG" 2>&1; then
  log "ERRO: não consegui buscar do GitHub (sem rede, sem acesso ou credencial). Nada foi alterado."
  exit 2
fi
log "Fetch concluído."

# 3) Não atualiza se houver trabalho local não commitado
if [ -n "$(git status --porcelain)" ]; then
  log "ATENÇÃO: há alterações locais não commitadas. Atualização CANCELADA para não perder trabalho."
  git status --short | tee -a "$LOG"
  exit 3
fi

# 4) Atualização só com fast-forward
if [ -z "$BRANCH" ]; then
  log "Sem branch atual (HEAD solto). Nada atualizado."
  exit 0
fi
if ! git rev-parse --verify --quiet "origin/$BRANCH" >/dev/null; then
  log "O branch '$BRANCH' não existe no origin. Nada atualizado."
  exit 0
fi

ANTES="$(git rev-parse --short HEAD)"
if git merge --ff-only "origin/$BRANCH" >>"$LOG" 2>&1; then
  DEPOIS="$(git rev-parse --short HEAD)"
  if [ "$ANTES" = "$DEPOIS" ]; then
    log "Já está atualizado ($DEPOIS)."
  else
    log "Atualizado: $ANTES -> $DEPOIS"
  fi
  exit 0
else
  log "ERRO: não é possível atualizar só com fast-forward (histórico divergiu). Nada foi alterado. Veja $LOG."
  exit 4
fi
