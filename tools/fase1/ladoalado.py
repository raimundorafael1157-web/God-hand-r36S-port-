#!/usr/bin/env python3
# Junta lado a lado: quadro do jogo | pontos reconstruídos | sobreposição (pontos sobre o quadro escurecido). PNG.
# Uso: ladoalado.py <quadro.ppm> <reconstrução.ppm> <saída.png>
import sys
from PIL import Image
q = Image.open(sys.argv[1]).convert("RGB")
r = Image.open(sys.argv[2]).convert("RGB").resize(q.size)
esc = Image.eval(q, lambda v: v // 3)
mask = r.convert("L").point(lambda v: 255 if v > 0 else 0)
sob = esc.copy(); sob.paste(r, (0, 0), mask)
out = Image.new("RGB", (q.width * 3, q.height))
for i, im in enumerate((q, r, sob)):
    out.paste(im, (i * q.width, 0))
out.save(sys.argv[3])
print(sys.argv[3], out.size)
