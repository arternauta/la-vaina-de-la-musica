#!/usr/bin/env python3
"""Empaqueta un álbum en un .zip para compartirlo (sin originales ni archivos de trabajo).

Uso:  python3 herramientas/exportar.py ruta/al/evento.json [--salida mi-album.zip]

Incluye: index.html, evento.json y solo los archivos de media/ que el álbum usa.
No incluye: originales, inventario.json, copias .bak, ni nada fuera de lo que cita el evento.json.
Antes de compartir, revisa qué piezas se ven (publico:false oculta una pieza) y qué personas aparecen.
"""
import json, os, sys, zipfile


def main(ruta, salida):
    base = os.path.dirname(os.path.abspath(ruta))
    d = json.load(open(ruta, encoding="utf-8"))
    usados = {"evento.json"}
    if os.path.exists(os.path.join(base, "index.html")):
        usados.add("index.html")
    else:
        print("Falta index.html: corré primero armar.py"); return 1
    for m in d.get("media", []):
        if m.get("publico", True) is False:
            continue
        for k in ("archivo", "miniatura", "clip"):
            if m.get(k):
                usados.add(m[k])
    for o in d.get("modulos", {}).get("material_oficial", []) or []:
        if o.get("archivo"):
            usados.add(o["archivo"])
    e = d.get("modulos", {}).get("entrada", {}) or {}
    if e.get("imagen"):
        usados.add(e["imagen"])
    faltan = [u for u in usados if not os.path.exists(os.path.join(base, u))]
    if faltan:
        print("Faltan archivos:", faltan[:5]); return 1
    # El evento.json exportado no incluye el campo `origen` (nombres de archivos originales de tu computadora)
    d2 = json.loads(json.dumps(d))
    for m in d2.get("media", []):
        m.pop("origen", None); m.pop("origen_clip", None)
    if (d2.get("privacidad") or {}).get("publicar_nombres") is False:
        pe = (d2.get("modulos") or {}).get("personal")
        if pe and pe.get("con_quien"):
            pe["con_quien"] = ["(oculto)"] * len(pe["con_quien"])  # queda la cantidad, no los nombres
    salida = salida or (d["evento"].get("id") or "album") + ".zip"
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for u in sorted(usados):
            if u == "evento.json":
                z.writestr("evento.json", json.dumps(d2, ensure_ascii=False, indent=1))
            else:
                z.write(os.path.join(base, u), u)
    print(f"{salida}: {len(usados)} archivos, {os.path.getsize(salida) / 1e6:.0f} MB")
    return 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--") and sys.argv[sys.argv.index(a) - 1] != "--salida"]
    if len(args) != 1:
        print(__doc__); sys.exit(2)
    sal = sys.argv[sys.argv.index("--salida") + 1] if "--salida" in sys.argv else None
    sys.exit(main(args[0], sal))
