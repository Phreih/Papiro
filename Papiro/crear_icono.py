"""Genera icono.ico (y icono_vista.png) para Papiro.
Requiere Pillow:  pip install pillow
"""
from PIL import Image, ImageDraw

S = 1024
K = S / 512
FONDO = (0x21, 0x00, 0x3B, 255)    # negro morado
SIMBOLO = (0x58, 0x00, 0x9E, 255)  # morado


def r(*v):
    return tuple(x * K for x in v)


img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)

# Fondo: cuadrado con esquinas redondeadas
d.rounded_rectangle((0, 0, S - 1, S - 1), radius=int(S * 0.22), fill=FONDO)

# Hoja del papiro
d.rectangle(r(150, 150, 362, 362), fill=SIMBOLO)

# Rollos (arriba y abajo), separados de la hoja con un borde del color del fondo
for y1, y2 in ((96, 172), (340, 416)):
    d.rounded_rectangle(r(112, y1, 400, y2), radius=38 * K, fill=SIMBOLO,
                        outline=FONDO, width=int(9 * K))
    cy = (y1 + y2) / 2
    d.ellipse(r(355, cy - 17, 389, cy + 17), fill=FONDO)      # extremo del rollo
    d.ellipse(r(364, cy - 8, 380, cy + 8), fill=SIMBOLO)

# Líneas de texto sobre la hoja
for y, x2 in ((200, 320), (238, 320), (276, 320), (314, 262)):
    d.rounded_rectangle(r(192, y, x2, y + 14), radius=7 * K, fill=FONDO)

base = img.resize((256, 256), Image.LANCZOS)
base.save("icono.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48),
                              (64, 64), (128, 128), (256, 256)])
img.resize((512, 512), Image.LANCZOS).save("icono_vista.png")
print("Listo: icono.ico")
