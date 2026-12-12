import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from vision_assistant.__main__ import demonstrar
from vision_assistant.acoes import decidir
from vision_assistant.api import criar
from vision_assistant.banco import Historico
from vision_assistant.orquestrador import responder


def test_roteiro(tmp_path):
    assert demonstrar(Path("dados/exemplo/sessao.jsonl"), tmp_path) == json.loads(
        Path("esperado/sessao.json").read_text()
    )


def test_conferencia_e_cancelamento(tmp_path):
    c = TestClient(criar("demo", tmp_path / "db"))
    sessao = c.post("/sessoes").json()["id"]
    outra = c.post("/sessoes").json()["id"]
    url = "/sessoes/" + sessao + "/perguntas"
    c.post(
        url, json={"pergunta": "Confira o pedido", "cena": "pedido-350-divergente"}
    ).raise_for_status()

    def propor():
        return (
            "/acoes/"
            + c.post(url, json={"pergunta": "Crie uma tarefa"}).json()["acao_id"]
        )

    antiga = propor()
    assert c.post(antiga + "/confirmar", json={"sessao_id": outra}).status_code == 404
    c.post(
        url, json={"pergunta": "Leia o pedido", "cena": "pedido-350"}
    ).raise_for_status()
    assert c.post(antiga + "/confirmar", json={"sessao_id": sessao}).status_code == 422
    nova = propor()
    assert (
        c.post(nova + "/cancelar", json={"sessao_id": sessao}).json()["estado"]
        == "cancelada"
    )
    assert c.post(nova + "/confirmar", json={"sessao_id": sessao}).status_code == 422
    assert c.get("/sessoes/" + outra).json()["texto"] is None
    assert c.post("/capturar").status_code == 409
    assert c.delete("/sessoes/" + sessao).is_success
    assert c.get("/sessoes/" + sessao).status_code == 404


def test_erro_e_reenvio(tmp_path):
    db = Historico(tmp_path / "db")
    chave = db.abrir("demo")
    with pytest.raises(ValueError):
        responder(db, chave, "leia o pedido", texto="Crie uma tarefa")
    assert not db.buscar(chave)["acoes"]
    responder(db, chave, "leia o pedido", cena="pedido-350")
    acao = responder(db, chave, "crie uma tarefa")["acao_id"]
    recebidos = set()

    def enviar(payload):
        primeira = not recebidos
        recebidos.add(payload["acao_id"])
        if primeira:
            raise TimeoutError
        return "REV-1"

    assert (
        decidir(db, chave, acao, True, enviar)["estado"]
        == "aguardando_confirmacao_do_receptor"
    )
    assert decidir(db, chave, acao, True, enviar)["tarefa_id"] == "REV-1"
    assert recebidos == {acao}


def test_local_digitado(tmp_path):
    c = TestClient(criar("local", tmp_path / "db"))
    sessao = c.post("/sessoes").json()["id"]
    r = c.post(
        f"/sessoes/{sessao}/perguntas",
        json={
            "pergunta": "Confira o total",
            "texto": "Pedido: PC-22\nCabo 2 x 1,25\nTotal: 3,00",
        },
    )
    assert r.json()["pedido"]["diferenca"] == 50
