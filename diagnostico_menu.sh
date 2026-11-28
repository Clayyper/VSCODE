#!/usr/bin/env bash
# Diagnóstico + reinstalação do atalho "Backup Galaxy S22" no menu do Ubuntu.
#
# Uso:  bash diagnostico_menu.sh
#
# - Não usa sudo e não envia nada pela rede.
# - Só mexe em ~/.local/share/applications/backup_s22.desktop (atalho do usuário).
# - No fim imprime um bloco "COLE NO CHAT" para você mandar de volta.
set -uo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APPS="$HOME/.local/share/applications"
TEMPLATE="$REPO/backup_s22.desktop"
TARGET="$APPS/backup_s22.desktop"
OUT="$(mktemp)"

{
  echo "=== SISTEMA ==="
  grep PRETTY_NAME /etc/os-release 2>/dev/null
  echo "Desktop: ${XDG_CURRENT_DESKTOP:-desconhecido} | Sessão: ${XDG_SESSION_TYPE:-desconhecida}"
  echo "Repo: $REPO"
  echo

  echo "=== FERRAMENTAS ==="
  echo "python3: $(python3 --version 2>&1)"
  if python3 -c "import tkinter" 2>/dev/null; then echo "tkinter: OK"; else echo "tkinter: FALTANDO (sudo apt install python3-tk)"; fi
  if command -v adb >/dev/null; then echo "adb: OK ($(command -v adb))"; else echo "adb: FALTANDO (sudo apt install adb)"; fi
  echo

  echo "=== ATALHO ==="
  if [ ! -f "$TEMPLATE" ]; then
    echo "ERRO: modelo $TEMPLATE não encontrado. Rode 'git -C $REPO status'."
  else
    mkdir -p "$APPS"
    sed "s|/CAMINHO/PARA/backup_s22.py|$REPO/backup_s22.py|" "$TEMPLATE" > "$TARGET"
    chmod +x "$TARGET"
    update-desktop-database "$APPS" 2>/dev/null
    echo "Atalho reinstalado em: $TARGET"
    grep '^Exec=' "$TARGET"
    if command -v desktop-file-validate >/dev/null; then
      desktop-file-validate "$TARGET" && echo "Validação do atalho: OK" || echo "Validação do atalho: ERRO (veja acima)"
    fi
    if [ -f "$REPO/backup_s22.py" ]; then echo "Script existe: sim"; else echo "Script existe: NÃO"; fi
  fi
  echo

  echo "=== TESTE DO APP (modo terminal, 5s) ==="
  if [ -f "$REPO/backup_s22.py" ]; then
    timeout 5 python3 "$REPO/backup_s22.py" --cli --destino /nao/existe > "$OUT.app" 2>&1
    codigo=$?
    tail -3 "$OUT.app"
    rm -f "$OUT.app"
    echo "(código $codigo; 'Destino não existe' = o app roda normalmente)"
  fi
} | tee "$OUT"

echo
echo "===================== COLE NO CHAT ====================="
cat "$OUT"
echo "========================================================"
rm -f "$OUT"
