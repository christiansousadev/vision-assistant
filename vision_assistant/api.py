from base64 import b64decode
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import adaptadores
from .acoes import decidir
from .banco import Historico
from .orquestrador import CENAS, EXEMPLOS, responder


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=1, max_length=600)
    cena: str | None = None
    texto: str | None = Field(default=None, max_length=10000)
    imagem: str | None = Field(default=None, max_length=12000000)


class Acao(BaseModel):
    sessao_id: str


def criar(modo="demo", arquivo="local/historico.sqlite"):
    app = FastAPI(title="VisionAssistant")
    db = Historico(arquivo)
    pasta = Path(__file__).parent / "templates"
    app.add_middleware(
        TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
    )
    app.mount("/ui", StaticFiles(directory=pasta), name="ui")

    @app.middleware("http")
    async def origem(req: Request, next_call):
        if req.method in ("POST", "DELETE") and req.headers.get("origin") not in (
            None,
            str(req.base_url).rstrip("/"),
        ):
            return JSONResponse({"detail": "Use a interface local."}, 403)
        return await next_call(req)

    def local():
        if modo != "local":
            raise HTTPException(409, "Entrada disponível somente no modo local.")

    @app.exception_handler(ValueError)
    async def entrada(req, exc):
        return JSONResponse({"detail": str(exc)}, 422)

    @app.exception_handler(LookupError)
    async def ausente(req, exc):
        return JSONResponse({"detail": str(exc)}, 404)

    async def indisponivel(req, exc):
        return JSONResponse(
            {
                "detail": "Componente indisponível. Verifique o diagnóstico ou use o modo texto."
            },
            503,
        )

    for erro in (OSError, ImportError, RuntimeError, httpx.HTTPError):
        app.add_exception_handler(erro, indisponivel)

    @app.get("/")
    def index():
        return FileResponse(pasta / "index.html")

    @app.get("/cenas/{nome}")
    def cena(nome: str):
        if nome not in CENAS:
            raise HTTPException(404)
        return FileResponse(EXEMPLOS / (nome + ".png"))

    @app.post("/sessoes")
    def nova():
        return db.buscar(db.abrir(modo))

    @app.get("/sessoes")
    def sessoes():
        with db.transacao() as con:
            return [
                dict(l)
                for l in con.execute(
                    "SELECT id,inicio,modo FROM sessao WHERE modo=? ORDER BY rowid DESC LIMIT 100",
                    (modo,),
                )
            ]

    def validar(chave):
        if db.buscar(chave)["modo"] != modo:
            raise HTTPException(409, "Modo incompatível.")

    @app.get("/sessoes/{chave}")
    def consultar(chave: str):
        validar(chave)
        return db.buscar(chave)

    @app.delete("/sessoes/{chave}")
    def apagar(chave: str):
        validar(chave)
        db.excluir(chave)
        return {"excluida": True}

    @app.post("/sessoes/{chave}/perguntas")
    def perguntar(chave: str, p: Pergunta):
        validar(chave)
        imagem = None
        if p.imagem:
            local()
            imagem = adaptadores.validar_imagem(b64decode(p.imagem, validate=True))
        return responder(db, chave, p.pergunta, p.cena, p.texto, imagem)

    @app.post("/acoes/{chave}/confirmar")
    def confirmar(chave: str, p: Acao):
        validar(p.sessao_id)
        return decidir(db, p.sessao_id, chave, True)

    @app.post("/acoes/{chave}/cancelar")
    def cancelar(chave: str, p: Acao):
        validar(p.sessao_id)
        return decidir(db, p.sessao_id, chave, False)

    @app.post("/capturar")
    def capturar():
        local()
        return Response(adaptadores.capturar(), media_type="image/png")

    @app.post("/ouvir")
    def ouvir():
        local()
        try:
            return {"texto": adaptadores.ouvir()}
        except ValueError:
            raise
        except Exception as exc:
            raise HTTPException(
                503,
                "Falha ao capturar ou transcrever. Use texto ou verifique o microfone.",
            ) from exc

    @app.post("/parar")
    def parar():
        local()
        adaptadores.parar.set()
        return {"ok": True}

    @app.post("/falar")
    def falar(p: Pergunta):
        local()
        adaptadores.falar(p.pergunta)
        return {"ok": True}

    return app
