import json
import os
from uuid import uuid4

import httpx


def propor(db, sessao, pedido):
    chave = sessao["id"]
    versao = sessao["versao"]
    anterior = db.execute(
        """SELECT * FROM proposta WHERE sessao=? AND versao=?
            AND estado IN ('pendente','entregue','aguardando_confirmacao_do_receptor')""",
        (chave, versao),
    ).fetchone()
    if anterior:
        return anterior["id"]
    identificador = str(uuid4())
    acao = {k: pedido[k] for k in ("pedido", "declarado", "calculado", "diferenca")}
    acao.update(acao_id=identificador, tipo="criar_revisao")
    db.execute(
        "INSERT INTO proposta VALUES (?,?,?,'pendente',?,NULL)",
        (identificador, chave, versao, json.dumps(acao)),
    )
    return identificador


def receptor_http(payload):
    url = os.getenv("N8N_WEBHOOK", "http://127.0.0.1:5740/webhook/revisar-pedido")
    if httpx.URL(url).host not in ("localhost", "127.0.0.1", "::1"):
        raise ValueError("Configure um webhook local.")
    r = httpx.post(url, json=payload, timeout=8, trust_env=False)
    r.raise_for_status()
    resposta = r.json()
    if resposta.get("acao_id") != payload["acao_id"] or not resposta.get("tarefa_id"):
        raise ValueError("O receptor não confirmou a proposta.")
    return resposta["tarefa_id"]


def decidir(historico, sessao, acao, confirmar, enviar=None):
    with historico.transacao() as db:
        item = db.execute(
            """SELECT p.*,s.modo,s.versao AS atual FROM proposta p JOIN sessao s ON s.id=p.sessao
            WHERE p.id=? AND p.sessao=?""",
            (acao, sessao),
        ).fetchone()
        if not item:
            raise LookupError("Ação desconhecida nesta sessão.")
        if item["estado"] == "entregue":
            if not confirmar:
                raise ValueError("Entrega já confirmada.")
            return {"estado": "entregue", "tarefa_id": item["tarefa"]}
        if (
            item["estado"] not in ("pendente", "aguardando_confirmacao_do_receptor")
            or item["atual"] != item["versao"]
        ):
            raise ValueError(
                "Proposta encerrada ou modificada. Confira o pedido e solicite outra."
            )
        tarefa = None
        if not confirmar:
            if item["estado"] != "pendente":
                raise ValueError("Consulte a entrega já iniciada.")
            estado = "cancelada"
        else:
            try:
                if enviar or item["modo"] == "local":
                    tarefa = (enviar or receptor_http)(json.loads(item["payload"]))
                else:
                    tarefa = "SIM-" + acao[:8]
                    db.execute(
                        "INSERT OR IGNORE INTO receptor VALUES (?,?,?)",
                        (acao, tarefa, item["payload"]),
                    )
                estado = "entregue"
            except (httpx.HTTPError, ValueError, TimeoutError):
                estado = "aguardando_confirmacao_do_receptor"
        db.execute(
            "UPDATE proposta SET estado=?,tarefa=? WHERE id=?", (estado, tarefa, acao)
        )
        return {"estado": estado, "tarefa_id": tarefa}
