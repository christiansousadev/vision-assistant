import argparse
import importlib.util
import json
import os
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from dotenv import load_dotenv

from .acoes import decidir
from .banco import Historico
from .orquestrador import responder


def demonstrar(roteiro, saida):
    with TemporaryDirectory() as temp:
        db = Historico(Path(temp) / "demo.sqlite")
        s = db.abrir("demo")
        diferencas = []
        confirmadas = []
        acao = None
        enviadas = 0
        for linha in roteiro.read_text(encoding="utf8").splitlines():
            p = json.loads(linha)
            if p.get("confirmar"):
                if not acao:
                    raise ValueError(
                        "O roteiro precisa criar uma proposta antes de confirmá-la."
                    )
                resposta = decidir(db, s, acao, True)
                confirmadas.append(resposta["tarefa_id"])
            else:
                r = responder(db, s, **p)
                if r["acao_id"]:
                    acao = r["acao_id"]
                    with db.transacao() as con:
                        enviadas = con.execute(
                            "SELECT count(*) FROM receptor"
                        ).fetchone()[0]
                elif r["pedido"]:
                    diferencas.append(r["pedido"]["diferenca"])
        with db.transacao() as con:
            total = con.execute("SELECT count(*) FROM receptor").fetchone()[0]
        resumo = dict(
            diferencas=diferencas,
            tarefas=total,
            confirmacoes=len(confirmadas),
            entregas_antes_de_confirmar=enviadas,
        )
        saida.mkdir(parents=True, exist_ok=True)
        (saida / "resumo.json").write_text(json.dumps(resumo, indent=2))
        (saida / "historico.json").write_text(
            json.dumps(db.buscar(s), ensure_ascii=False, indent=2), encoding="utf8"
        )
        return resumo


def main():
    load_dotenv()
    ap = argparse.ArgumentParser()
    ap.add_argument("comando", choices=["demo", "servir", "diagnostico"])
    ap.add_argument("--modo", choices=["demo", "local"], default="demo")
    ap.add_argument("--host", choices=["127.0.0.1", "localhost"], default="127.0.0.1")
    ap.add_argument("--porta", type=int, default=8140)
    ap.add_argument("--roteiro", type=Path, default=Path("dados/exemplo/sessao.jsonl"))
    ap.add_argument("--saida", type=Path, default=Path("saida/demo"))
    args = ap.parse_args()
    if args.comando == "demo":
        print(demonstrar(args.roteiro, args.saida))
    elif args.comando == "diagnostico":
        import httpx

        for nome in ("cv2", "whisper", "sounddevice", "pyttsx3", "pytesseract"):
            print(
                nome,
                "disponível"
                if importlib.util.find_spec(nome)
                else "instale requirements-dispositivos.txt",
            )
        for cmd in ("ffmpeg", os.getenv("TESSERACT", "tesseract")):
            print(cmd, shutil.which(cmd) or "instale e configure no PATH")
        print(
            "Idioma do OCR embutido",
            "disponível"
            if (Path(os.getenv("TESSDATA_LOCAL", ".")) / "por.traineddata").exists()
            else "opcional, veja modelos/README.md",
        )
        for url in (
            "http://127.0.0.1:5740/healthz/readiness",
            os.getenv("OLLAMA_URL", "http://127.0.0.1:11434") + "/api/tags",
        ):
            try:
                r = httpx.get(url, timeout=2, trust_env=False)
                print(url, r.status_code)
            except httpx.HTTPError:
                print(url, "indisponível, ver modelos/README.md")
    else:
        import uvicorn

        from .api import criar

        uvicorn.run(criar(args.modo), host=args.host, port=args.port)


if __name__ == "__main__":
    main()
