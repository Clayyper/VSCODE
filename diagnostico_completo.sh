#!/usr/bin/env bash
# Diagnóstico COMPLETO do Linux. SOMENTE LEITURA:
#  - não usa sudo, não instala, não altera configurações, não apaga nada;
#  - não envia nada pela rede (o ping para github.com só testa conectividade).
# Uso:  bash diagnostico_completo.sh
# Saída: mostra na tela e salva em ~/diagnostico_linux_<data>.txt para você enviar ao chat.
# Atenção: o arquivo contém nome da máquina, usuário e caminhos. Revise antes de enviar.
set -u

OUT="$HOME/diagnostico_linux_$(date +%Y%m%d_%H%M%S).txt"
LIMIT=60

sec() { echo; echo "=================== $* ==================="; }
run() { echo "\$ $1"; eval "$1" 2>&1 | head -n "$LIMIT"; echo; }

{
echo "Diagnóstico gerado em: $(date)"

sec "1. SISTEMA"
run 'grep -E "PRETTY_NAME|VERSION_ID" /etc/os-release'
run 'uname -a'
run 'uptime'
run 'hostnamectl 2>/dev/null | head -20'

sec "2. SESSÃO GRÁFICA"
run 'echo "XDG_CURRENT_DESKTOP=${XDG_CURRENT_DESKTOP:-}"; echo "XDG_SESSION_TYPE=${XDG_SESSION_TYPE:-}"; echo "DESKTOP_SESSION=${DESKTOP_SESSION:-}"; echo "DISPLAY=${DISPLAY:-}"; echo "WAYLAND_DISPLAY=${WAYLAND_DISPLAY:-}"'
run 'loginctl list-sessions --no-pager 2>/dev/null'
run 'ps -eo pid,etime,cmd | grep -E "lxqt|lxsession|xfce|gnome-shell|plasma|openbox|Xorg|Xwayland|sddm|lightdm" | grep -v grep'

sec "3. PAINEL E AUTOSTART (LXQt)"
run 'ls -la ~/.config/lxqt/ 2>&1'
run 'ls -la /etc/xdg/lxqt/ 2>&1'
run 'ls -la ~/.config/autostart/ 2>&1'
run 'ls /etc/xdg/autostart/ 2>&1'

sec "4. MONITORES"
run 'xrandr --query 2>&1 | grep -E " connected| disconnected|\*"'
run 'ls -la ~/.config/lxqt/lxqt-config-monitor.conf* 2>&1'

sec "5. LOG DO XORG (erros e avisos)"
run 'grep -E "\(EE\)|\(WW\)" ~/.local/share/xorg/Xorg.0.log /var/log/Xorg.0.log 2>/dev/null | tail -40'

sec "6. JOURNAL (erros desta boot)"
run 'journalctl -b -p err --no-pager 2>&1 | tail -60'
run 'journalctl --user -b -p warning --no-pager 2>&1 | tail -60'

sec "7. PACOTES DA INTERFACE"
run 'dpkg -l 2>/dev/null | grep -E "lxqt|lubuntu|xfce|gnome-shell|ubuntu-desktop|sddm|lightdm|xorg" | awk "{print \$1, \$2, \$3}"'
run 'apt list --upgradable 2>/dev/null | head -30'
run 'grep -iE "^E:|error" /var/log/apt/term.log 2>/dev/null | tail -20'

sec "8. SERVIÇOS COM FALHA"
run 'systemctl --failed --no-pager'
run 'systemctl --user --failed --no-pager'

sec "9. DISCO E MEMÓRIA"
run 'df -h / /home 2>/dev/null'
run 'free -h'
run 'lsblk -o NAME,SIZE,FSTYPE,MOUNTPOINT,LABEL 2>/dev/null'
run 'ls /media/"$USER" /run/media/"$USER" 2>&1'

sec "10. USB E ADB"
run 'lsusb 2>/dev/null'
run 'adb devices 2>&1'

sec "11. FERRAMENTAS DO PROJETO"
run 'python3 --version'
run 'python3 -c "import tkinter; print(\"tkinter OK\")" 2>&1'
run 'command -v adb'
run 'git -C ~/VSCODE status --short 2>&1; git -C ~/VSCODE log --oneline -3 2>&1'
run 'ls -la ~/.local/share/applications/backup_s22.desktop 2>&1'

sec "12. REDE"
run 'ip -brief addr 2>/dev/null'
run 'ping -c1 -W3 github.com 2>&1 | tail -2'

sec "13. PROCESSOS MAIS PESADOS"
run 'top -bn1 | head -20'
} | tee "$OUT"

echo
echo "Diagnóstico salvo em: $OUT"
echo "Envie esse arquivo (ou cole o conteúdo) no chat."
