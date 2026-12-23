#!/usr/bin/env python3
"""Arma el index.html de un álbum a partir de su evento.json.

Uso:  python3 herramientas/armar.py ruta/al/evento.json
      python3 herramientas/armar.py --visor

- Valida primero (si hay errores, no arma nada).
- Lee plantilla/album.html y mete el evento.json adentro (la página funciona abriéndola
  con doble clic: no necesita servidor).
- Saca dos colores de acento de las miniaturas del propio álbum, así cada concierto
  se ve distinto. Si no está Pillow, usa una paleta por defecto.
- Escribe index.html al lado del evento.json.
"""
import colorsys, html, json, os, subprocess, sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POR_DEFECTO = ("#8b5cf6", "#ff8a3d")


def paleta(base, media):
    try:
        from PIL import Image
    except ImportError:
        return POR_DEFECTO
    cubos = {}  # matiz (0-35) -> peso acumulado, y color promedio
    for m in media:
        ruta = os.path.join(base, m.get("miniatura") or m.get("archivo") or "")
        if not os.path.isfile(ruta) or not ruta.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        try:
            im = Image.open(ruta).convert("RGB")
            im.thumbnail((48, 48))
        except Exception:
            continue
        for r, g, b in im.getdata():
            h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
            if s < 0.45 or v < 0.35:
                continue
            k = int(h * 36) % 36
            peso = s * v
            c = cubos.setdefault(k, [0.0, 0.0, 0.0, 0.0])
            c[0] += peso; c[1] += r * peso; c[2] += g * peso; c[3] += b * peso
    if not cubos:
        return POR_DEFECTO
    orden = sorted(cubos.items(), key=lambda kv: -kv[1][0])
    elegidos = []
    for k, c in orden:
        if all(min(abs(k - j), 36 - abs(k - j)) >= 4 for j, _ in elegidos):  # matices distintos (>=40 grados)
            elegidos.append((k, c))
        if len(elegidos) == 2:
            break
    if len(elegidos) < 2:
        return POR_DEFECTO
    def hexa(c):
        r, g, b = (c[1] / c[0], c[2] / c[0], c[3] / c[0])
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        r, g, b = colorsys.hsv_to_rgb(h, max(s, .6), max(v, .85))  # que se lean sobre fondo oscuro
        return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))
    return hexa(elegidos[0][1]), hexa(elegidos[1][1])


def main(ruta):
    ruta = os.path.abspath(ruta)
    base = os.path.dirname(ruta)
    r = subprocess.run([sys.executable, os.path.join(RAIZ, "herramientas", "validar.py"), ruta], capture_output=True, text=True)
    print(r.stdout.strip().splitlines()[-1] if r.stdout.strip() else "")
    if r.returncode != 0:
        print(r.stdout)
        print("No se armó el álbum: corregí los errores del evento.json.")
        return 1
    d = json.load(open(ruta, encoding="utf-8"))
    a1, a2 = paleta(base, [m for m in d.get("media", []) if m.get("publico", True)])
    plantilla = open(os.path.join(RAIZ, "plantilla", "album.html"), encoding="utf-8").read()
    datos = json.dumps(d, ensure_ascii=False).replace("</", "<\\/").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")
    out = (plantilla.replace("__TITULO__", html.escape(d["evento"]["titulo"]))
                    .replace("__A1__", a1).replace("__A2__", a2)
                    .replace("/*__HEIC2ANY__*/", "")
                    .replace("__MODO__", "album")
                    .replace("__EVENTO_JSON__", datos))
    destino = os.path.join(base, "index.html")
    open(destino, "w", encoding="utf-8").write(out)
    print(f"Álbum armado: {destino}  (acentos {a1} {a2})")
    return 0


def visor():
    """visor.html: una sola página que la persona abre y a la que le arrastra su evento.json
    y la carpeta de fotos y videos. No instala nada ni sube nada (todo pasa en el navegador)."""
    plantilla = open(os.path.join(RAIZ, "plantilla", "album.html"), encoding="utf-8").read()
    lib = os.path.join(RAIZ, "herramientas", "heic2any.min.js")
    if os.path.isfile(lib):  # decodificador de HEIC (MIT) para que las fotos del iPhone se vean en cualquier navegador
        plantilla = plantilla.replace("/*__HEIC2ANY__*/", open(lib, encoding="utf-8").read().replace("</script", "<\\/script"))
    import json as _j
    ins = os.path.join(RAIZ, "instrucciones-ia.txt")
    if os.path.isfile(ins):
        plantilla = plantilla.replace('/*__INSTR__*/""', _j.dumps(open(ins, encoding="utf-8").read(), ensure_ascii=False).replace("</", "<\\/"))
    out = (plantilla.replace("__TITULO__", "Visor de álbum — La vaina de la música")
                    .replace("__A1__", POR_DEFECTO[0]).replace("__A2__", POR_DEFECTO[1])
                    .replace("__MODO__", "visor").replace("__EVENTO_JSON__", "null"))
    destino = os.path.join(RAIZ, "visor.html")
    open(destino, "w", encoding="utf-8").write(out)
    print(f"Visor armado: {destino}")
    return 0


if __name__ == "__main__":
    if sys.argv[1:] == ["--visor"]:
        sys.exit(visor())
    if len(sys.argv) != 2:
        print(__doc__ + "\n       python3 herramientas/armar.py --visor     (arma visor.html, el modo sin instalar nada)"); sys.exit(2)
    sys.exit(main(sys.argv[1]))
