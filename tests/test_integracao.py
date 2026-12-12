"""Testes voluntários. A entrega ao n8n grava uma tarefa fictícia no PostgreSQL."""

import os
import time
from pathlib import Path
from uuid import uuid4

import pytest


@pytest.mark.skipif(
    os.getenv("TESTAR_OCR") != "1", reason="Requer Tesseract e idioma português"
)
def test_documentos():
    from vision_assistant.adaptadores import ocr
    from vision_assistant.pedidos import conferir

    for sufixo, esperado in [("", 0), ("-divergente", 1500)]:
        arquivo = Path(f"dados/exemplo/pedido-350{sufixo}.png")
        inicio = time.perf_counter()
        resultado = conferir(ocr(arquivo.read_bytes()))
        print(arquivo.name, round(time.perf_counter() - inicio, 2), "s")
        assert resultado["calculado"] == 35000
        assert resultado["diferenca"] == esperado


@pytest.mark.skipif(
    os.getenv("TESTAR_N8N") != "1", reason="Requer o Compose local ativo"
)
def test_reenvio_n8n():
    from vision_assistant.acoes import receptor_http

    payload = dict(
        acao_id=str(uuid4()),
        tipo="criar_revisao",
        pedido="PC-350",
        declarado=36500,
        calculado=35000,
        diferenca=1500,
    )
    entrega = receptor_http(payload)
    assert entrega.startswith("REV-")
    assert receptor_http(payload) == entrega
