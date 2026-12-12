from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

pasta = Path(__file__).resolve().parents[1] / "dados/exemplo"


def fonte(n):
    for nome in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(nome, n)
        except OSError:
            pass
    return ImageFont.load_default(size=n)


for entrada in pasta.glob("pedido*.txt"):
    imagem = Image.new("RGB", (960, 650), "#fffefa")
    d = ImageDraw.Draw(imagem)
    for i, linha in enumerate(entrada.read_text(encoding="utf8").splitlines()):
        y = 69 + i * 106
        d.text((68, y), linha, font=fonte(42 if i in (0, 4) else 37), fill="#192939")
        if i in (0, 3):
            d.line((65, y + 77, 890, y + 77), fill="#79848c", width=2)
    imagem.save(entrada.with_suffix(".png"))

imagem = Image.new("RGB", (960, 650), "#d7e6df")
d = ImageDraw.Draw(imagem)
d.rounded_rectangle((300, 40, 662, 610), 36, fill="#19354c")
d.rounded_rectangle((332, 72, 630, 175), 12, fill="#d4edc9")
d.text((493, 90), "350", font=fonte(58), fill="#19354c")
for i, valor in enumerate("789/456*123-0.=+"):
    x = 332 + i % 4 * 78
    y = 213 + i // 4 * 96
    d.rounded_rectangle(
        (x, y, x + 64, y + 77), 14, fill="#ffc66c" if i % 4 == 3 else "#eff7fa"
    )
    d.text((x + 19, y + 16), valor, font=fonte(38), fill="#19354c")
imagem.save(pasta / "calculadora.png")
