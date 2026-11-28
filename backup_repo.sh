#!/usr/bin/env bash
# Backup completo do repositório, para poder voltar depois.
#
# Uso:
#   ./backup_repo.sh [PASTA_DESTINO]     (padrão: ~/backups/VSCODE)
#
# Gera, na pasta de destino, com a data no nome:
#   - VSCODE_<data>.bundle        : histórico completo do git (todos os branches e tags)
#   - VSCODE_<data>_arvore.tar.gz : arquivos do working tree (inclui não commitados, exceto ignorados)
#   - SHA256SUMS                  : checksums para conferir a integridade
#
# Para restaurar:
#   git clone VSCODE_<data>.bundle VSCODE_restaurado
#   tar -xzf VSCODE_<data>_arvore.tar.gz -C <pasta>   (só se precisar dos arquivos não commitados)
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${1:-$HOME/backups/VSCODE}"
STAMP="$(date +%Y%m%d_%H%M%S)"
SHA="$(git -C "$REPO" rev-parse --short HEAD)"
BASE="VSCODE_${STAMP}_${SHA}"

mkdir -p "$DEST"
cd "$REPO"

# 1) Histórico completo (todos os refs)
git bundle create "$DEST/$BASE.bundle" --all
git bundle verify "$DEST/$BASE.bundle" >/dev/null

# 2) Working tree: arquivos rastreados + não rastreados que não estão no .gitignore
git ls-files -z --cached --others --exclude-standard \
  | tar --null -czf "$DEST/${BASE}_arvore.tar.gz" -T -

# 3) Checksums (acrescenta; mantém backups anteriores na mesma pasta)
(cd "$DEST" && sha256sum "$BASE.bundle" "${BASE}_arvore.tar.gz" >> SHA256SUMS)

echo "Backup criado em: $DEST"
ls -lh "$DEST/$BASE.bundle" "$DEST/${BASE}_arvore.tar.gz"
