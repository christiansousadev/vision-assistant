import base64
import os
import shutil
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from threading import Event, Lock

import httpx
from PIL import Image, ImageOps

audio_lock = Lock()
captura_lock = Lock()
parar = Event()


def validar_imagem(dados):
    if not dados:
        raise ValueError("Selecione uma imagem.")
    try:
        with Image.open(BytesIO(dados)) as img:
            if img.width * img.height > 16_000_000:
                raise ValueError("Máximo de 16 megapixels.")
            img = ImageOps.exif_transpose(img).convert("RGB")
            img.thumbnail((2000, 2000))
            buf = BytesIO()
            img.save(buf, "PNG")
            return buf.getvalue()
    except OSError as exc:
        raise ValueError("Formato de imagem ilegível.") from exc


def capturar():
    import cv2

    with captura_lock:
        video = cv2.VideoCapture(int(os.getenv("CAMERA", "0")))
        try:
            if not video.isOpened():
                raise ValueError("Câmera indisponível. Escolha uma imagem local.")
            for _ in range(4):
                ok, frame = video.read()
            if not ok:
                raise ValueError("Não foi possível obter o quadro.")
            return cv2.imencode(".png", frame)[1].tobytes()
        finally:
            video.release()


def descrever(imagem, pergunta):
    if not imagem:
        raise ValueError("Capture um quadro ou escolha uma imagem.")
    modelo = os.getenv("OLLAMA_MODELO", "gemma3:4b")
    base = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
    if httpx.URL(base).host not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("Use um endereço local para o Ollama.")
    msg = {
        "role": "user",
        "content": "Em português, responda brevemente. Indique incertezas. " + pergunta,
        "images": [base64.b64encode(imagem).decode()],
    }
    r = httpx.post(
        base + "/api/chat",
        json={"model": modelo, "stream": False, "messages": [msg]},
        timeout=90,
        trust_env=False,
    )
    r.raise_for_status()
    return r.json()["message"]["content"], modelo


def retificar(img):
    import cv2
    import numpy as np

    h, w = img.shape[:2]
    bordas = cv2.Canny(cv2.GaussianBlur(img, (5, 5), 0), 45, 150)
    contornos, _ = cv2.findContours(bordas, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    for c in sorted(contornos, key=cv2.contourArea, reverse=True)[:3]:
        p = cv2.approxPolyDP(c, 0.02 * cv2.arcLength(c, True), True)
        if (
            len(p) != 4
            or not cv2.isContourConvex(p)
            or cv2.contourArea(p) < 0.45 * w * h
        ):
            continue
        p = p.reshape(4, 2)
        soma = p.sum(axis=1)
        dif = p[:, 0] - p[:, 1]
        indices = [soma.argmin(), dif.argmax(), soma.argmax(), dif.argmin()]
        if len(set(indices)) < 4:
            continue
        destino = np.float32([[0, 0], [w - 1, 0], [w - 1, h - 1], [0, h - 1]])
        return cv2.warpPerspective(
            img, cv2.getPerspectiveTransform(np.float32(p[indices]), destino), (w, h)
        )
    return img


def ocr(imagem):
    import cv2
    import numpy as np
    import pytesseract

    executavel = os.getenv("TESSERACT", "tesseract")

    img = cv2.imdecode(np.frombuffer(imagem, np.uint8), cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError("O quadro está ilegível.")
    if shutil.which(executavel):
        pytesseract.pytesseract.tesseract_cmd = executavel
        return pytesseract.image_to_string(
            retificar(img), lang="por", config="--psm 6", timeout=25
        )
    # O Tesseract embutido no PyMuPDF dispensa um binário local.
    idioma = Path(os.getenv("TESSDATA_LOCAL", "."))
    if not (idioma / "por.traineddata").is_file():
        raise ValueError(
            "Instale Tesseract com o idioma por, forneça por.traineddata ou cole o texto."
        )
    import pymupdf

    rgb = cv2.cvtColor(retificar(img), cv2.COLOR_GRAY2RGB)
    pix = pymupdf.Pixmap(
        pymupdf.csRGB, rgb.shape[1], rgb.shape[0], rgb.tobytes(), False
    )
    resultado = pix.pdfocr_tobytes(language="por", tessdata=str(idioma))
    with pymupdf.open(stream=resultado, filetype="pdf") as doc:
        return doc[0].get_text()


@lru_cache(maxsize=1)
def reconhecer():
    import whisper

    return whisper.load_model(os.getenv("WHISPER_MODELO", "base"))


def ouvir():
    import numpy as np
    import sounddevice as sd

    if not audio_lock.acquire(blocking=False):
        raise ValueError("Áudio ocupado.")
    try:
        parar.clear()
        partes = []
        with sd.InputStream(samplerate=16000, channels=1, dtype="float32") as stream:
            for _ in range(100):
                if parar.is_set():
                    break
                partes.append(stream.read(1600)[0].ravel().copy())
        if not partes or max(float(np.abs(x).max()) for x in partes) < 0.005:
            raise ValueError("Áudio vazio. Tente outra vez ou digite.")
        return (
            reconhecer()
            .transcribe(np.concatenate(partes), language="pt", fp16=False)["text"]
            .strip()
        )
    finally:
        audio_lock.release()


def falar(texto):
    import pyttsx3

    if not audio_lock.acquire(blocking=False):
        raise ValueError("Áudio ocupado.")
    try:
        motor = pyttsx3.init()
        motor.say(texto)
        motor.runAndWait()
    finally:
        audio_lock.release()
