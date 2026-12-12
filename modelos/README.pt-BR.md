# Dispositivos e modelos opcionais

[![Read in English](../docs/readme-en.svg)](README.md)

[Voltar ao VisionAssistant](../README.pt-BR.md)

![Tela de revisão usada para conferir o resultado do OCR opcional](../docs/tela.png)

A demonstração básica usa somente os exemplos versionados. Para habilitar os componentes locais, abra o PowerShell na raiz do projeto. Instale os pacotes no mesmo ambiente do servidor.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dispositivos.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m vision_assistant diagnostico
~~~

## Ler imagens

**Uma das duas opções de OCR é suficiente.**

- Para o Tesseract embutido no PyMuPDF, baixe o [arquivo de idioma português](https://github.com/tesseract-ocr/tessdata_fast/raw/main/por.traineddata) e salve `por.traineddata` na raiz deste projeto. Outra pasta pode ser indicada em `TESSDATA_LOCAL`. Prefira um caminho relativo em ambientes Windows com acentos no nome da pasta.
- Para o executável independente, instale [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) com o idioma português, adicione a pasta do executável ao PATH ou defina `TESSERACT` no `.env`. Confira se `tesseract --list-langs` inclui `por`. Quando acessível, o executável tem prioridade.

Abra o arquivo `dados/exemplo/pedido-350.png` em **Abrir imagem** e clique em **Ler pedido**. A aplicação corrige a perspectiva de folhas com contorno retangular identificável. No modo local, **Capturar quadro** abre a câmera indicada em `CAMERA`, mantém um quadro para conferência e libera o dispositivo. Se a imagem estiver borrada, repita a captura antes de enviar a pergunta. Para corrigir o resultado, cole o texto e recalcule.

## Descrever uma cena

Instale o [Ollama](https://ollama.com/download) e prepare um modelo com suporte a imagens. O modelo de exemplo é [Gemma 3](https://ollama.com/library/gemma3).

~~~powershell
ollama pull gemma3:4b
ollama list
~~~

O servidor deve responder em `http://127.0.0.1:11434`. Alinhe `OLLAMA_MODELO` com o nome da lista. Use **Abrir imagem** e **Descrever**. O aplicativo envia a imagem apenas ao endereço local configurado. A resposta do modelo serve para descrição, sem autorização para executar tarefas.

## Voz

Instale [FFmpeg](https://ffmpeg.org/download.html) e inclua o diretório que contém `ffmpeg.exe` no PATH. Escolha uma voz em português no sistema para a síntese offline. Prepare os pesos do Whisper antes de trabalhar sem rede.

~~~powershell
ffmpeg -version
.\.venv\Scripts\python.exe -c "import whisper; whisper.load_model('base')"
~~~

Se alterar `WHISPER_MODELO`, use o mesmo nome no comando. No modo local, **Gravar pergunta** inicia o microfone por até dez segundos. **Parar gravação** antecipa a transcrição. Revise o texto e clique em **Enviar**. Use **Ouvir resposta** para sintetizar a última mensagem. A página permanece utilizável por texto se faltar algum componente.

Mantenha arquivos pessoais, gravações, bancos, credenciais e pesos fora do Git. O roteiro e os pedidos incluídos são fictícios.

---

[**Desenvolvedor Christian Sousa**](https://christiansousa.dev)
