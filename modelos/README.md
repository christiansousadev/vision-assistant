# Optional devices and models

[![Ler em português (PT-BR)](../docs/readme-pt-br.svg)](README.pt-BR.md)

[Back to VisionAssistant](../README.md)

![Order review page used to check the optional OCR result](../docs/tela.png)

The base demo uses the examples in the repository. To enable local components, open PowerShell at the project root. Install these packages in the environment used by the server.

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dispositivos.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
.\.venv\Scripts\python.exe -m vision_assistant diagnostico
~~~

## Read a document

Choose one OCR setup.

- **Embedded Tesseract.** For PyMuPDF, download the [Portuguese language file](https://github.com/tesseract-ocr/tessdata_fast/raw/main/por.traineddata) and save `por.traineddata` in the project root. Set `TESSDATA_LOCAL` to use another directory. Use a relative path on Windows if the folder name contains accented characters.
- **Standalone executable.** Install [Tesseract](https://tesseract-ocr.github.io/tessdoc/Installation.html) with Portuguese language support. Add its folder to PATH or set `TESSERACT` in `.env`. Confirm that `tesseract --list-langs` includes `por`. An available standalone executable takes precedence.

Use **Abrir imagem** to select `dados/exemplo/pedido-350.png`, then **Ler pedido**. The app corrects perspective when it finds a rectangular page outline. In local mode **Capturar quadro** opens the device configured in `CAMERA`, keeps a single frame for review and releases the camera. If the image is blurry, capture it again before sending the question. Paste corrected text and recalculate as needed.

## Describe a scene

Install [Ollama](https://ollama.com/download) and choose a model that accepts images. The example uses [Gemma 3](https://ollama.com/library/gemma3).

~~~powershell
ollama pull gemma3:4b
ollama list
~~~

The service should respond at `http://127.0.0.1:11434`. Match `OLLAMA_MODELO` to a name in the list. Select **Abrir imagem** then **Descrever**. The app sends the image to the configured loopback address. A model description has no permission to create tasks.

## Ask by voice

Install [FFmpeg](https://ffmpeg.org/download.html) and add the folder containing `ffmpeg.exe` to PATH. Select a Portuguese voice in the operating system for offline synthesis. Prepare Whisper weights before going offline.

~~~powershell
ffmpeg -version
.\.venv\Scripts\python.exe -c "import whisper; whisper.load_model('base')"
~~~

Use the same name in this command if you change `WHISPER_MODELO`. In local mode, **Gravar pergunta** records up to ten seconds. Select **Parar gravação** to transcribe earlier. Review the text and click **Enviar**. Choose **Ouvir resposta** to hear the latest reply. Typed input remains available when a component is missing.

Keep personal files, recordings, databases, credentials and weights out of Git. The sample script and orders are fictional.

---

[**Developer Christian Sousa**](https://christiansousa.dev)
