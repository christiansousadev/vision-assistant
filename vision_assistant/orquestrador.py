import re
import unicodedata
from pathlib import Path

from .acoes import propor
from .pedidos import conferir, formatar

EXEMPLOS = Path(__file__).resolve().parents[1] / "dados/exemplo"
CENAS = ("calculadora", "pedido-350", "pedido-350-divergente")


def responder(historico, chave, pergunta, cena=None, texto=None, imagem=None):
    pergunta = pergunta.strip()
    if not pergunta:
        raise ValueError("Digite uma pergunta.")
    normal = (
        unicodedata.normalize("NFKD", pergunta.casefold())
        .encode("ascii", "ignore")
        .decode()
    )
    s = historico.buscar(chave)
    modo = s["modo"]
    if cena and cena not in CENAS:
        raise ValueError("Cena desconhecida.")
    fonte = "comando"
    pedido = None
    acao = None
    if re.match(
        r"^(?:por favor,? )?(?:crie|criar|abra|abrir) (?:uma )?(?:tarefa|revisao)\b",
        normal,
    ):
        intencao = "criar_revisao"
        if not s["texto"]:
            raise ValueError("Leia e confira o pedido antes de solicitar uma revisão.")
        if texto is not None and texto.strip() != s["texto"]:
            raise ValueError("Confira o texto alterado antes de solicitar uma revisão.")
        pedido = conferir(s["texto"])
        resposta = "Confira a proposta e confirme a entrega ao receptor local."
        fonte = "pedido conferido"
    elif any(t in normal for t in ("objeto", "cena", "mesa", "descreva", "imagem")):
        intencao = "descrever"
        if modo == "demo":
            resposta = (
                "Uma calculadora sobre a mesa."
                if cena == "calculadora"
                else "Um pedido de compra impresso."
            )
            fonte = "descrição simulada"
        else:
            from .adaptadores import descrever

            resposta, fonte = descrever(imagem, pergunta)
    elif any(
        t in normal
        for t in ("leia", "total", "pedido", "documento", "confira", "conferir")
    ):
        intencao = "conferir"
        if texto is not None:
            bruto = texto.strip()
            fonte = "texto revisado"
        elif modo == "demo" and cena in CENAS[1:]:
            bruto = (EXEMPLOS / (cena + ".txt")).read_text(encoding="utf8").strip()
            fonte = "OCR simulado"
        elif modo == "local" and imagem:
            from .adaptadores import ocr

            bruto = ocr(imagem).strip()
            fonte = "Tesseract"
        else:
            raise ValueError("Selecione um pedido ou cole o texto a conferir.")
        pedido = conferir(bruto)
        historico.atualizar(chave, bruto)
        fonte += " + cálculo em centavos"
        resposta = f"{pedido['pedido']} • {len(pedido['itens'])} itens. Soma de {formatar(pedido['calculado'])}. Diferença de {formatar(pedido['diferenca'])}."
    elif "historico" in normal:
        intencao = "historico"
        resposta = f"{len(s['mensagens'])} perguntas anteriores nesta sessão."
        fonte = "SQLite"
    else:
        intencao = "esclarecer"
        resposta = (
            "Você quer identificar um objeto, conferir um pedido ou criar uma tarefa?"
        )
    with historico.transacao() as db:
        if intencao == "criar_revisao":
            if (
                db.execute("SELECT versao FROM sessao WHERE id=?", (chave,)).fetchone()[
                    "versao"
                ]
                != s["versao"]
            ):
                raise ValueError("O pedido mudou durante a revisão.")
            acao = propor(db, s, pedido)
        db.execute(
            "INSERT INTO mensagem(sessao,pergunta,intencao,resposta,fonte) VALUES(?,?,?,?,?)",
            (chave, pergunta, intencao, resposta, fonte),
        )
    return {"texto": resposta, "fonte": fonte, "pedido": pedido, "acao_id": acao}
