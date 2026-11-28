"""Testes da lógica do backup, sem celular real (ADB é simulado)."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import backup_s22 as b


class ParseTests(unittest.TestCase):
    def test_parse_devices_ignora_cabecalho_e_daemon(self):
        texto = (
            "* daemon not running; starting now at tcp:5037\n"
            "* daemon started successfully\n"
            "List of devices attached\n"
            "R5CT123ABC\tdevice\n"
            "XYZ\tunauthorized\n"
        )
        self.assertEqual(
            b.parse_devices(texto),
            [("R5CT123ABC", "device"), ("XYZ", "unauthorized")],
        )

    def test_parse_devices_vazio(self):
        self.assertEqual(b.parse_devices("List of devices attached\n\n"), [])

    def test_parse_stat_com_espacos_e_crlf(self):
        texto = (
            "1234 1700000000 /storage/emulated/0/DCIM/Camera/IMG 001.jpg\r\n"
            "99 1700000100 /storage/emulated/0/Download/nota.pdf\r\n"
            "linha lixo\r\n"
        )
        arquivos = b.parse_stat_output(texto)
        self.assertEqual(len(arquivos), 2)
        self.assertEqual(arquivos[0].path, "/storage/emulated/0/DCIM/Camera/IMG 001.jpg")
        self.assertEqual(arquivos[0].size, 1234)
        self.assertEqual(arquivos[0].mtime, 1700000000)


class PathTests(unittest.TestCase):
    def test_local_path_espelha_estrutura(self):
        dest = Path("/hd/Backup_Galaxy_S22")
        local = b.local_path_for(dest, "/storage/emulated/0/DCIM/Camera/a.jpg")
        self.assertEqual(local, Path("/hd/Backup_Galaxy_S22/DCIM/Camera/a.jpg"))


class NeedsCopyTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.local = Path(self.tmp.name) / "f.jpg"
        self.local.write_bytes(b"abc")
        os.utime(self.local, (1700000000, 1700000000))

    def tearDown(self):
        self.tmp.cleanup()

    def test_inexistente_precisa_copiar(self):
        r = b.RemoteFile("/storage/emulated/0/x", 3, 1700000000)
        self.assertTrue(b.needs_copy(r, Path(self.tmp.name) / "nao_existe"))

    def test_igual_nao_copia(self):
        r = b.RemoteFile("/storage/emulated/0/x", 3, 1700000000)
        self.assertFalse(b.needs_copy(r, self.local))

    def test_tamanho_diferente_copia(self):
        r = b.RemoteFile("/storage/emulated/0/x", 4, 1700000000)
        self.assertTrue(b.needs_copy(r, self.local))

    def test_mtime_diferente_copia(self):
        r = b.RemoteFile("/storage/emulated/0/x", 3, 1700000500)
        self.assertTrue(b.needs_copy(r, self.local))


class RunBackupTests(unittest.TestCase):
    """Roda o fluxo completo com um celular falso."""

    def test_primeira_execucao_copia_e_segunda_nao_copia_nada(self):
        remotos = [
            b.RemoteFile("/storage/emulated/0/DCIM/a.jpg", 5, 1700000000),
            b.RemoteFile("/storage/emulated/0/Download/doc.txt", 2, 1700000001),
        ]

        def fake_pull(serial, remote, local):
            local.parent.mkdir(parents=True, exist_ok=True)
            tamanho = 5 if remote.endswith("a.jpg") else 2
            local.write_bytes(b"x" * tamanho)
            return True

        with tempfile.TemporaryDirectory() as hd, \
             mock.patch.object(b, "find_phone", return_value="SERIAL1"), \
             mock.patch.object(b, "list_remote_files", return_value=remotos), \
             mock.patch.object(b, "adb_pull", side_effect=fake_pull):
            r1 = b.run_backup(Path(hd), log=lambda _m: None)
            self.assertEqual(r1.copiados, 2)
            self.assertEqual(r1.erros, 0)
            self.assertTrue((Path(hd) / b.DEST_FOLDER_NAME / "DCIM" / "a.jpg").exists())
            self.assertTrue(r1.log_file.exists())

            r2 = b.run_backup(Path(hd), log=lambda _m: None)
            self.assertEqual(r2.copiados, 0)
            self.assertEqual(r2.ja_atualizados, 2)

    def test_falha_de_pull_conta_como_erro(self):
        remotos = [b.RemoteFile("/storage/emulated/0/DCIM/a.jpg", 5, 1700000000)]
        with tempfile.TemporaryDirectory() as hd, \
             mock.patch.object(b, "find_phone", return_value="S"), \
             mock.patch.object(b, "list_remote_files", return_value=remotos), \
             mock.patch.object(b, "adb_pull", return_value=False):
            r = b.run_backup(Path(hd), log=lambda _m: None)
            self.assertEqual(r.erros, 1)
            self.assertEqual(r.copiados, 0)

    def test_destino_inexistente_gera_erro_claro(self):
        with self.assertRaises(b.BackupError) as ctx:
            b.run_backup(Path("/caminho/que/nao/existe/xyz"), log=lambda _m: None)
        self.assertIn("HD externo", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
