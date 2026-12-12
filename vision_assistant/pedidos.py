import re
from decimal import Decimal


def formatar(valor):
    return f"R$ {Decimal(valor) / 100:.2f}".replace(".", ",")


def centavos(texto):
    return int(Decimal(texto.replace(",", ".")) * 100)


def conferir(texto):
    linhas = [l.strip() for l in texto.splitlines() if l.strip()]
    if len(linhas) < 3:
        raise ValueError("Documento incompleto. Revise o texto reconhecido.")
    numero = re.fullmatch(r"Pedido\s*:\s*(PC-\d+)", linhas[0], re.I)
    total = re.fullmatch(r"Total\s*:\s*(?:R\$\s*)?(\d+[.,]\d{2})", linhas[-1], re.I)
    if not numero or not total:
        raise ValueError("Confira o número do pedido e a linha Total.")
    itens = []
    for linha in linhas[1:-1]:
        m = re.fullmatch(
            r"(.+?)\s+(\d+)\s*[x×]\s*(?:R\$\s*)?(\d+[.,]\d{2})", linha, re.I
        )
        if not m or int(m[2]) <= 0:
            raise ValueError("Confira a linha de item: " + linha)
        qtd = int(m[2])
        valor = centavos(m[3])
        itens.append(
            {"nome": m[1], "quantidade": qtd, "preco": valor, "subtotal": valor * qtd}
        )
    declarado = centavos(total[1])
    calculado = sum(i["subtotal"] for i in itens)
    return dict(
        pedido=numero[1].upper(),
        declarado=declarado,
        calculado=calculado,
        diferenca=declarado - calculado,
        itens=itens,
    )
