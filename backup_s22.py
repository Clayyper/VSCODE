#!/usr/bin/env python3
"""
Backup incremental do Samsung Galaxy S22 (Android) para HD externo, via ADB.

Uso:
    python3 backup_s22.py                      # abre a janela com o botão
    python3 backup_s22.py --cli                # roda direto no terminal (destino auto-detectado)
    python3 backup_s22.py --cli --destino /media/USUARIO/MEU_HD

Copia apenas arquivos novos ou alterados (compara tamanho e data de modificação),
então a partir da segunda execução o backup é rápido.
Arquivos apagados no celular NÃO são apagados do HD.
"""
from __future__ import annotations

import argparse
import datetime as dt
import getpass
import os
import re
import shlex
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable, Optional

# ---------------------------------------------------------------------------
# Configuração
# ---------------------------------------------------------------------------
# Raiz real do armazenamento interno no Android 11+ (/sdcard é só um link para ela).
PHONE_REAL_ROOT = "/storage/emulated/0"

# Pastas copiadas, relativas à raiz acima. Ajuste conforme sua necessidade.
BACKUP_DIRS = [
    "DCIM",              # fotos e vídeos da câmera
    "Pictures",
    "Movies",
    "Music",
    "Download",
    "Documents",
    "Recordings",        # gravador de voz (Samsung)
    "WhatsApp",          # WhatsApp em versões antigas do Android
    "Android/media",     # mídia do WhatsApp e de outros apps (Android 11+)
]

# Pasta criada dentro do HD externo.
DEST_FOLDER_NAME = "Backup_Galaxy_S22"

ADB = "adb"


class BackupError(Exception):
    """Erro esperado (sem celular, sem HD, sem espaço etc.). Mensagem vai para o usuário."""


@dataclass(frozen=True)
class RemoteFile:
    path: str   # caminho absoluto no Android
    size: int   # bytes
    mtime: int  # segundos desde a época (Unix)


@dataclass
class Result:
    destino: Path
    arquivos_no_celular: int
    ja_atualizados: int
    copiados: int
    erros: int
    bytes_copiados: int
    log_file: Path


# ---------------------------------------------------------------------------
# Funções puras (testáveis sem celular)
# ---------------------------------------------------------------------------
STAT_LINE = re.compile(r"^(\d+) (\d+) (/.+)$")  # "<tamanho> <mtime> <caminho>"


def parse_devices(text: str) -> list[tuple[str, str]]:
    """Converte a saída de `adb devices` em [(serial, estado), ...]."""
    result = []
    for line in text.splitlines():
        # ignora "* daemon ...", "List of devices attached" e linhas vazias
        if not line.strip() or line.startswith("*") or line.startswith("List of devices"):
            continue
        parts = line.split()
        if len(parts) >= 2:
            result.append((parts[0], parts[1]))
    return result


def parse_stat_output(text: str) -> list[RemoteFile]:
    """Converte a saída de `find ... -exec stat -c '%s %Y %n' {} +`."""
    files = []
    for line in text.splitlines():
        m = STAT_LINE.match(line.rstrip("\r"))
        if m:
            files.append(RemoteFile(m.group(3), int(m.group(1)), int(m.group(2))))
    return files


def local_path_for(dest_root: Path, remote_path: str) -> Path:
    """Espelha a estrutura do celular dentro da pasta de backup."""
    rel = PurePosixPath(remote_path).relative_to(PHONE_REAL_ROOT)
    return dest_root.joinpath(*rel.parts)


def needs_copy(remote: RemoteFile, local: Path) -> bool:
    """True se o arquivo não existe localmente ou mudou (tamanho ou data)."""
    try:
        st = local.stat()
    except FileNotFoundError:
        return True
    return st.st_size != remote.size or int(st.st_mtime) != remote.mtime


def human(n: float) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if n < 1024:
            return f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} TB"


def candidate_mounts() -> list[Path]:
    """Pastas onde o Ubuntu monta pendrives/HDs do usuário."""
    user = getpass.getuser()
    found: list[Path] = []
    for base in (Path("/media") / user, Path("/run/media") / user):
        if base.is_dir():
            found.extend(sorted(p for p in base.iterdir() if p.is_dir()))
    return found


# ---------------------------------------------------------------------------
# Acesso ao celular via ADB
# ---------------------------------------------------------------------------
def run_adb(args: list[str], serial: Optional[str] = None, timeout: Optional[int] = None):
    cmd = [ADB]
    if serial:
        cmd += ["-s", serial]
    cmd += args
    return subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout)


def find_phone() -> str:
    """Retorna o serial do celular pronto. Lança BackupError com instrução se não estiver."""
    try:
        out = run_adb(["devices"], timeout=30).stdout
    except FileNotFoundError:
        raise BackupError("'adb' não encontrado. Instale com: sudo apt install adb")
    devices = parse_devices(out)
    if not devices:
        raise BackupError("Nenhum celular detectado. Conecte o USB e confira se a depuração USB está ativa.")
    ready = [s for s, st in devices if st == "device"]
    if not ready:
        if any(st == "unauthorized" for _, st in devices):
            raise BackupError("Celular não autorizado. Desbloqueie o S22 e aceite 'Permitir depuração USB'.")
        estados = ", ".join(st for _, st in devices)
        raise BackupError(f"Celular não está pronto (estado: {estados}).")
    if len(ready) > 1:
        raise BackupError("Mais de um celular conectado. Deixe apenas o S22 conectado.")
    return ready[0]


def list_remote_files(serial: str, log: Callable[[str], None]) -> list[RemoteFile]:
    files: list[RemoteFile] = []
    for d in BACKUP_DIRS:
        path = f"{PHONE_REAL_ROOT}/{d}"
        cmd = f"find {shlex.quote(path)} -type f -exec stat -c '%s %Y %n' {{}} + 2>/dev/null"
        res = run_adb(["shell", cmd], serial=serial, timeout=900)
        found = parse_stat_output(res.stdout)
        log(f"  {d}: {len(found)} arquivo(s)")
        files.extend(found)
    return files


def adb_pull(serial: str, remote: str, local: Path) -> bool:
    local.parent.mkdir(parents=True, exist_ok=True)
    res = run_adb(["pull", remote, str(local)], serial=serial, timeout=3600)
    return res.returncode == 0 and local.exists()


# ---------------------------------------------------------------------------
# Orquestração
# ---------------------------------------------------------------------------
def list_ready_devices() -> list[tuple[str, str]]:
    """Todos os dispositivos ADB visíveis como (serial, estado), sem lançar erro."""
    try:
        return parse_devices(run_adb(["devices"], timeout=30).stdout)
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return []


def run_backup(destino: Path, log: Callable[[str], None], serial: Optional[str] = None) -> Result:
    destino = Path(destino)
    if not destino.is_dir():
        raise BackupError(f"Destino não existe: {destino}. O HD externo está conectado e montado?")
    if not os.access(destino, os.W_OK):
        raise BackupError(f"Sem permissão de escrita em {destino}.")

    dest_root = destino / DEST_FOLDER_NAME
    logs_dir = dest_root / "_logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / f"backup_{dt.datetime.now():%Y%m%d_%H%M%S}.log"

    def logger(msg: str) -> None:
        line = f"[{dt.datetime.now():%H:%M:%S}] {msg}"
        log(line)
        with log_file.open("a", encoding="utf-8") as fh:
            fh.write(line + "\n")

    serial = serial or find_phone()
    logger(f"Celular: {serial}")
    logger("Listando arquivos no celular...")
    remote = list_remote_files(serial, logger)

    to_copy = [f for f in remote if needs_copy(f, local_path_for(dest_root, f.path))]
    total_bytes = sum(f.size for f in to_copy)
    logger(f"{len(remote)} arquivo(s) no celular; {len(to_copy)} novo(s)/alterado(s) ({human(total_bytes)}).")

    free = shutil.disk_usage(dest_root).free
    if total_bytes > free:
        raise BackupError(
            f"Espaço insuficiente no HD: precisa de {human(total_bytes)}, livre {human(free)}."
        )

    copiados = erros = bytes_ok = 0
    total = len(to_copy)
    for i, f in enumerate(to_copy, 1):
        local = local_path_for(dest_root, f.path)
        if adb_pull(serial, f.path, local):
            try:
                os.utime(local, (f.mtime, f.mtime))
            except OSError:
                pass  # não é crítico; só fará o arquivo ser recopiado na próxima vez
            copiados += 1
            bytes_ok += f.size
        else:
            erros += 1
            logger(f"ERRO ao copiar: {f.path}")
        if i % 50 == 0 or i == total:
            logger(f"Progresso: {i}/{total} ({human(bytes_ok)})")

    result = Result(
        destino=dest_root,
        arquivos_no_celular=len(remote),
        ja_atualizados=len(remote) - total,
        copiados=copiados,
        erros=erros,
        bytes_copiados=bytes_ok,
        log_file=log_file,
    )
    logger(
        f"CONCLUÍDO. Copiados: {copiados} | já atualizados: {result.ja_atualizados} | "
        f"erros: {erros} | total copiado: {human(bytes_ok)}"
    )
    return result


# ---------------------------------------------------------------------------
# Interfaces
# ---------------------------------------------------------------------------
def run_cli(destino: Optional[Path], serial: Optional[str] = None) -> int:
    if destino is None:
        mounts = candidate_mounts()
        if len(mounts) != 1:
            opcoes = ", ".join(str(m) for m in mounts) or "nenhuma"
            print(f"Não foi possível escolher o destino automaticamente. Encontrados: {opcoes}.")
            print("Use --destino CAMINHO.")
            return 2
        destino = mounts[0]
    try:
        res = run_backup(destino, log=print, serial=serial)
    except BackupError as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 1
    print(f"Pasta: {res.destino}\nLog: {res.log_file}")
    return 0 if res.erros == 0 else 1


def run_gui(initial_dest: Optional[Path]) -> int:
    import queue
    import threading
    import tkinter as tk
    from tkinter import filedialog, messagebox, scrolledtext, ttk

    root = tk.Tk()
    root.title("Backup Galaxy S22")
    root.geometry("760x560")

    q: queue.Queue = queue.Queue()
    state = {"running": False}
    mounts = [str(m) for m in candidate_mounts()]
    default = str(initial_dest) if initial_dest else (mounts[0] if mounts else "")
    dest_var = tk.StringVar(value=default)

    top = ttk.Frame(root, padding=10)
    top.pack(fill="x")
    ttk.Label(top, text="Destino (HD externo):").grid(row=0, column=0, sticky="w")
    combo = ttk.Combobox(top, textvariable=dest_var, values=mounts, width=55)
    combo.grid(row=0, column=1, sticky="ew", padx=6)
    top.columnconfigure(1, weight=1)

    def choose() -> None:
        d = filedialog.askdirectory(title="Escolha a pasta do HD externo")
        if d:
            dest_var.set(d)

    ttk.Button(top, text="Procurar...", command=choose).grid(row=0, column=2)

    ttk.Label(top, text="Dispositivo:").grid(row=1, column=0, sticky="w", pady=(6, 0))
    device_var = tk.StringVar()
    device_combo = ttk.Combobox(top, textvariable=device_var, state="readonly", width=55)
    device_combo.grid(row=1, column=1, sticky="ew", padx=6, pady=(6, 0))
    device_map: dict[str, str] = {}  # texto exibido -> serial

    def refresh_devices() -> None:
        devices = list_ready_devices()
        device_map.clear()
        labels = []
        for serial, st in devices:
            label = f"{serial} ({st})"
            device_map[label] = serial
            labels.append(label)
        device_combo["values"] = labels
        ready = [l for l in labels if l.endswith("(device)")]
        device_var.set(ready[0] if ready else (labels[0] if labels else "Nenhum dispositivo encontrado"))

    ttk.Button(top, text="Atualizar", command=refresh_devices).grid(row=1, column=2, pady=(6, 0))

    check_btn = ttk.Button(root, text="Verificar celular", command=lambda: check_phone())
    check_btn.pack(pady=(4, 2))
    start_btn = tk.Button(
        root, text="FAZER BACKUP DO S22", font=("Sans", 16, "bold"), height=2,
        command=lambda: start(),
    )
    start_btn.pack(fill="x", padx=12, pady=8)

    log_box = scrolledtext.ScrolledText(root, height=20, state="disabled", font=("Monospace", 9))
    log_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))

    def append(text: str) -> None:
        log_box.configure(state="normal")
        log_box.insert("end", text + "\n")
        log_box.see("end")
        log_box.configure(state="disabled")

    def selected_serial() -> Optional[str]:
        return device_map.get(device_var.get())

    def check_phone() -> None:
        serial = selected_serial()
        if serial is None:
            messagebox.showerror("Celular", "Nenhum dispositivo selecionado. Clique em Atualizar.")
            return
        ready = [s for s, st in list_ready_devices() if st == "device"]
        if serial in ready:
            messagebox.showinfo("Celular", f"Celular pronto: {serial}")
        else:
            messagebox.showerror("Celular", f"{serial} não está pronto. Confira a autorização USB no celular.")

    def set_busy(busy: bool) -> None:
        state["running"] = busy
        st = "disabled" if busy else "normal"
        start_btn.config(state=st)
        check_btn.config(state=st)

    def start() -> None:
        dest = dest_var.get().strip()
        if not dest:
            messagebox.showwarning("Backup", "Escolha a pasta de destino no HD externo.")
            return
        serial = selected_serial()
        if serial is None:
            messagebox.showwarning("Backup", "Selecione o dispositivo. Clique em Atualizar se ele não aparecer.")
            return
        set_busy(True)
        append(f"=== Iniciando backup de {serial} para {dest} ===")
        threading.Thread(target=worker, args=(Path(dest), serial), daemon=True).start()

    def worker(dest: Path, serial: str) -> None:
        try:
            res = run_backup(dest, log=q.put, serial=serial)
            q.put(("done", res))
        except BackupError as e:
            q.put(("error", str(e)))
        except Exception as e:  # noqa: BLE001 - mostrar qualquer falha ao usuário
            q.put(("error", f"Erro inesperado: {e}"))

    def drain() -> None:
        while True:
            try:
                item = q.get_nowait()
            except queue.Empty:
                break
            if isinstance(item, str):
                append(item)
                continue
            kind, payload = item
            set_busy(False)
            if kind == "done":
                r: Result = payload
                msg = (f"Concluído. Copiados: {r.copiados}, erros: {r.erros}.\n"
                       f"Pasta: {r.destino}\nLog: {r.log_file}")
                append(msg)
                messagebox.showinfo("Backup concluído", msg)
            else:
                append(f"ERRO: {payload}")
                messagebox.showerror("Backup", payload)
        root.after(150, drain)

    def on_close() -> None:
        if state["running"] and not messagebox.askyesno(
            "Backup em andamento", "Fechar agora interrompe o backup. Deseja fechar mesmo assim?"
        ):
            return
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)
    refresh_devices()
    root.after(150, drain)
    root.mainloop()
    return 0


def gui_available() -> bool:
    try:
        import tkinter  # noqa: F401
        return True
    except ImportError:
        return False


def main(argv: Optional[Iterable[str]] = None) -> int:
    p = argparse.ArgumentParser(description="Backup do Galaxy S22 para HD externo.")
    p.add_argument("--cli", action="store_true", help="roda no terminal, sem janela")
    p.add_argument("--destino", type=Path, help="pasta do HD externo")
    p.add_argument("--serial", help="serial do celular (use 'adb devices' para ver)")
    args = p.parse_args(list(argv) if argv is not None else None)
    if args.cli or not gui_available():
        if not args.cli:
            print("Tkinter não instalado; rodando no terminal. (Para a janela: sudo apt install python3-tk)")
        return run_cli(args.destino, args.serial)
    return run_gui(args.destino)


if __name__ == "__main__":
    sys.exit(main())
