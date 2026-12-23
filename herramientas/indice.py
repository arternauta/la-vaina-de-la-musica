#!/usr/bin/env python3
"""Arma "Mi vida en conciertos": una página índice con todos tus álbumes.

Uso:  python3 herramientas/indice.py CARPETA_CON_ALBUMES [--titulo "Mi vida en conciertos"] [--nombre "Ana"]

Busca CARPETA/*/evento.json (cada álbum en su subcarpeta, ya armado con armar.py) y escribe
CARPETA/indice.html con línea de tiempo, estadísticas, artistas más vistos y ciudades.
Los álbumes con errores se saltean y se avisa. La página abre con doble clic.
"""
import html, json, os, re, sys, unicodedata

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
import validar  # noqa: E402


def slug(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def arg(n, d=None):
    return sys.argv[sys.argv.index(n) + 1] if n in sys.argv else d


def main(carpeta):
    albumes, saltados = [], []
    for nombre in sorted(os.listdir(carpeta)):
        dd = os.path.join(carpeta, nombre)
        ruta = os.path.join(dd, "evento.json")
        if not os.path.isfile(ruta):
            continue
        try:
            d = json.load(open(ruta, encoding="utf-8"))
        except Exception as e:
            saltados.append((nombre, f"JSON ilegible: {e}")); continue
        err, _, media, _, _ = validar.validar(d, dd)
        if err:
            saltados.append((nombre, err[0])); continue
        if not os.path.exists(os.path.join(dd, "index.html")):
            saltados.append((nombre, "falta index.html (corré armar.py)")); continue
        ev = d["evento"]; lug = ev.get("lugar", {})
        pub = [m for m in media if m.get("publico", True)]
        portada = next((m for m in pub if m["id"] == ev.get("portada")), None) or next((m for m in pub if m.get("destacado")), None) or (pub[0] if pub else None)
        thumb = (portada.get("miniatura") or portada.get("archivo")) if portada else None
        artistas = [{"nombre": s["artista"], "id": s.get("artista_id") or slug(s["artista"]), "rol": s.get("rol", "principal")} for s in ev.get("sets", [])]
        albumes.append({
            "id": ev.get("id") or nombre, "titulo": ev["titulo"], "fecha": ev["fecha"],
            "lugar": lug.get("nombre", ""), "ciudad": lug.get("ciudad", ""), "pais": lug.get("pais", ""),
            "tipo": ev.get("tipo", "concierto"), "etiquetas": ev.get("etiquetas", []), "artistas": artistas,
            "piezas": len(pub), "portada": (nombre + "/" + thumb) if thumb else None, "href": nombre + "/index.html"})
    if not albumes:
        print("No encontré álbumes válidos en", carpeta)
        for n, m in saltados:
            print("  -", n, ":", m)
        return 1
    albumes.sort(key=lambda a: a["fecha"])
    plantilla = open(os.path.join(RAIZ, "plantilla", "indice.html"), encoding="utf-8").read()
    datos = json.dumps({"titulo": arg("--titulo", "Mi vida en conciertos"), "nombre": arg("--nombre", ""), "albumes": albumes}, ensure_ascii=False).replace("</", "<\\/")
    out = plantilla.replace("__TITULO__", html.escape(arg("--titulo", "Mi vida en conciertos"))).replace("__DATOS__", datos)
    destino = os.path.join(carpeta, "indice.html")
    open(destino, "w", encoding="utf-8").write(out)
    print(f"{len(albumes)} álbumes -> {destino}")
    for n, m in saltados:
        print(f"  saltado: {n} ({m})")
    return 0


if __name__ == "__main__":
    a = [x for i, x in enumerate(sys.argv[1:], 1) if not x.startswith("--") and sys.argv[i - 1] not in ("--titulo", "--nombre")]
    if len(a) != 1 or not os.path.isdir(a[0]):
        print(__doc__); sys.exit(2)
    sys.exit(main(a[0]))
