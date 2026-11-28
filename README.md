# Story Splitter

Aplicação desktop **autônoma e local** (PyQt6 + FFmpeg) do tipo **arrastar e soltar** para dividir vídeos em partes de **1 minuto (60s)** prontas para postar em sequência nos **Stories do Instagram** — sem servidor web e sem upload.

## Recursos
- **Arrastar e soltar** direto da sua pasta de arquivos (`MP4`, `MOV`, `MKV`, `WEBM`, `AVI`, `M4V`)
- **Processamento 100% local** via `ffmpeg` e `ffprobe`, salvando direto no computador
- **Duração configurável** (padrão de **60 segundos**, ajustável entre 5s e 600s)
- **Dois modos de corte**:
  - **Preciso (H.264/AAC)**: força keyframes exatos e `+faststart` para máxima compatibilidade no Instagram
  - **Rápido (`-c copy`)**: corte instantâneo sem re-codificação
- **Barra de progresso em tempo real** e abertura rápida da pasta de saída

## Pré-requisitos
- Python 3.10+
- `ffmpeg` e `ffprobe` instalados no sistema
- `PyQt6` (incluindo `PyQt6-Qt6` / `QtSvg`)

### Instalação no Linux (Ubuntu/Debian)
```bash
sudo apt install ffmpeg python3-pyqt6 python3-pyqt6.qtsvg
```
Ou via `pip`:
```bash
pip install -r requirements.txt
```

## Como usar

### Executar diretamente
```bash
python3 app.py
```
Ou passando um vídeo pela linha de comando:
```bash
python3 app.py /caminho/do/video.mp4
```

### Instalar atalho no menu de aplicativos (Linux)
```bash
chmod +x install.sh
./install.sh
```
Depois basta procurar por **Story Splitter** no menu de aplicativos do sistema.

## Licença
Distribuído sob a licença MIT. Veja [LICENSE](LICENSE) para mais detalhes.
