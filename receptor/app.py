import os
from typing import Literal
from uuid import UUID

import psycopg
from fastapi import FastAPI
from psycopg.types.json import Jsonb
from pydantic import BaseModel, Field

app = FastAPI()


class Revisao(BaseModel):
    acao_id: UUID
    tipo: Literal["criar_revisao"]
    pedido: str = Field(pattern=r"^PC-[0-9]+$")
    declarado: int = Field(ge=0)
    calculado: int = Field(ge=0)
    diferenca: int


@app.get("/saude")
def saude():
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute("SELECT id FROM tarefas LIMIT 1")
    return {"ok": True}


@app.post("/revisoes")
def receber(item: Revisao):
    if item.declarado - item.calculado != item.diferenca:
        return {"erro": "Diferença inválida."}
    payload = item.model_dump(mode="json")
    with psycopg.connect(os.environ["DATABASE_URL"]) as db:
        db.execute(
            "INSERT INTO tarefas(acao_id,dados) VALUES (%s,%s) ON CONFLICT DO NOTHING",
            (item.acao_id, Jsonb(payload)),
        )
        chave, dados = db.execute(
            "SELECT id,dados FROM tarefas WHERE acao_id=%s", (item.acao_id,)
        ).fetchone()
        if dados != payload:
            return {"erro": "Conflito de conteúdo."}
        return {"tarefa_id": f"REV-{chave}", "acao_id": str(item.acao_id)}
