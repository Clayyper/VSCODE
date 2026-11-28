# Backup do Galaxy S22 para HD externo (Ubuntu)

Script em Python que copia as pastas principais do celular (fotos, vídeos, downloads,
documentos, WhatsApp) para um HD externo, com um botão. Usa ADB.

Cópia **incremental**: na primeira vez copia tudo; depois copia só o que é novo ou foi alterado.
Arquivos apagados no celular **não** são apagados do HD.

## 1. Instalação (uma vez)

```bash
sudo apt update
sudo apt install adb python3-tk
```

## 2. Preparar o S22 (uma vez)

1. **Ajustes → Sobre o telefone → Informações do software** → toque 7 vezes em **Número da versão**.
2. **Ajustes → Opções do desenvolvedor** → ative **Depuração USB**.
3. Conecte o cabo USB ao Ubuntu. No celular, aceite **"Permitir depuração USB"** (marque "Sempre permitir").

Confira no terminal: `adb devices` deve mostrar o celular com a palavra `device`.

## 3. Usar

Conecte o S22 e o HD externo, depois:

```bash
python3 backup_s22.py
```

Na janela: confira o destino (o HD aparece em *Destino*; use **Procurar...** se preciso) e clique em
**FAZER BACKUP DO S22**. O botão **Verificar celular** testa a conexão antes.

Sem janela (terminal):

```bash
python3 backup_s22.py --cli --destino /media/SEU_USUARIO/NOME_DO_HD
```

Os arquivos ficam em `<HD>/Backup_Galaxy_S22/`, espelhando as pastas do celular.
Cada execução gera um log em `<HD>/Backup_Galaxy_S22/_logs/`.

### Atalho na tela (opcional)

Edite a linha `Exec=` do arquivo `backup_s22.desktop` com o caminho real do script e depois:

```bash
cp backup_s22.desktop ~/.local/share/applications/
```

O atalho "Backup Galaxy S22" aparece no menu de aplicativos.

## 4. O que é copiado e o que NÃO é

Pastas copiadas (edite `BACKUP_DIRS` em `backup_s22.py`):
`DCIM`, `Pictures`, `Movies`, `Music`, `Download`, `Documents`, `Recordings`, `WhatsApp`, `Android/media`.

**Não é copiado por este script** (o Android não deixa via USB sem root):
- Contatos, SMS e histórico de chamadas → use o **Samsung Smart Switch** ou a conta Google/Samsung Cloud.
- Dados internos dos apps (`Android/data`) e configurações de apps.

## 5. Limitações conhecidas (ainda não validadas no S22 real)

- O script foi testado com um ADB simulado, **não** com o S22 físico. Na primeira execução, confira o log:
  se alguma pasta aparecer com `0 arquivo(s)` e você sabe que tem arquivos nela, o comando de listagem
  do Android pode diferir; avise para ajustarmos.
- Se o backup for interrompido (queda do USB, fechar a janela no meio), basta rodar de novo:
  arquivos parciais têm tamanho diferente e são recopiados.
- Pastas com muitos arquivos pequenos demoram bastante na primeira vez.

## Testes

```bash
python3 -m unittest -v test_backup_s22
```

## Sincronização automática ao ligar/entrar na sessão

`sync_repo.sh` gera um backup, busca o GitHub e atualiza o branch atual **só com fast-forward**.
Não atualiza se houver alterações não commitadas (imprime o motivo e sai sem mexer em nada).
Logs em `~/.local/state/vscode-sync/`.

Para rodar ao entrar na sessão do Ubuntu:

```bash
# 1. Ajuste o caminho no arquivo vscode-sync.service (linha ExecStart)
mkdir -p ~/.config/systemd/user
cp vscode-sync.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable vscode-sync.service
```

Teste manual: `./sync_repo.sh`.
