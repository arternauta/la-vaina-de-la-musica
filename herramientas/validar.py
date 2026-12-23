#!/usr/bin/env python3
"""Valida un evento.json contra el contrato v0.2 (sin dependencias externas).

Uso:
  python3 herramientas/validar.py ruta/al/evento.json
  python3 herramientas/validar.py ruta/al/evento.json --visor   # no exige que existan los archivos de media

Errores  -> el álbum no se puede armar.
Avisos   -> se arma igual, pero hay algo que revisar (sobre todo datos sin fuente).
"""
import json, os, re, sys

HORA = re.compile(r"^\d{2}:\d{2}$")
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
URL = re.compile(r"^https?://", re.I)
# Módulos cuyos datos vienen de afuera y por lo tanto necesitan fuente y confianza
CON_FUENTE = ["linea_de_tiempo", "numeros", "clima", "gira", "lugar_ficha", "setlist",
              "entrada", "contexto_dia", "playlist", "artista_ficha"]
PROHIBIDAS = ("gps", "lat", "lon", "latitud", "longitud", "coordenadas")


def buscar_gps(o, ruta=""):
    """El evento.json no puede llevar coordenadas: se avisa si aparecen."""
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k.lower() in PROHIBIDAS:
                out.append(f"{ruta}.{k}" if ruta else k)
            out += buscar_gps(v, f"{ruta}.{k}" if ruta else k)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            out += buscar_gps(v, f"{ruta}[{i}]")
    return out


def validar(d, base, visor=False):
    err, avi = [], []
    if d.get("version") not in ("0.1", "0.2"):
        err.append("version debe ser '0.1' o '0.2'")
    ev = d.get("evento") or {}
    if not ev.get("titulo"):
        err.append("evento.titulo es obligatorio")
    if not FECHA.match(ev.get("fecha", "")):
        err.append("evento.fecha es obligatoria con formato AAAA-MM-DD")
    if ev.get("id") and not SLUG.match(ev["id"]):
        err.append("evento.id debe ser un slug (minúsculas, números y guiones)")
    if not ev.get("confirmado_por_usuario"):
        avi.append("evento.confirmado_por_usuario no es true: la persona tiene que confirmar el evento antes de armar el álbum")
    if not ev.get("zona_horaria"):
        avi.append("evento.zona_horaria falta: las horas locales quedan ambiguas")

    fuentes = {f.get("id") for f in d.get("fuentes", [])}
    caps = {c.get("id") for c in d.get("capitulos", [])}

    media = d.get("media") or []
    if not media:
        err.append("media está vacío: no hay nada para mostrar")
    ids = set()
    for m in media:
        i = m.get("id", "?")
        if i in ids:
            err.append(f"media {i}: id repetido")
        ids.add(i)
        if m.get("tipo") not in ("foto", "video", "live"):
            err.append(f"media {i}: tipo inválido")
        if not m.get("archivo") and not m.get("origen"):
            err.append(f"media {i}: necesita 'archivo' (copia liviana) u 'origen' (archivo original)")
        if not visor:
            for campo in ("archivo", "miniatura", "clip"):
                p = m.get(campo)
                if p and not os.path.exists(os.path.join(base, p)):
                    err.append(f"media {i}: no existe {campo} -> {p}")
        if m.get("hora_local") and not HORA.match(m["hora_local"]):
            err.append(f"media {i}: hora_local debe ser HH:MM")
        if m.get("capitulo") and m["capitulo"] not in caps:
            avi.append(f"media {i}: capitulo '{m['capitulo']}' no está en capitulos (irá a 'Otros momentos')")
        if m.get("tipo") == "live" and not (m.get("clip") or m.get("origen_clip")):
            avi.append(f"media {i}: es 'live' pero no tiene clip")

    mods = d.get("modulos") or {}
    for nombre in CON_FUENTE:
        mod = mods.get(nombre)
        if mod is None:
            continue
        refs = mod.get("fuentes") or []
        if not refs:
            avi.append(f"modulos.{nombre}: sin fuentes (regla: ningún dato sin fuente)")
        for r in refs:
            if r not in fuentes:
                err.append(f"modulos.{nombre}: la fuente '{r}' no está en fuentes[]")
        if not mod.get("confianza"):
            avi.append(f"modulos.{nombre}: sin confianza (alta/media/baja)")
    for s in ev.get("sets", []):
        for r in s.get("fuentes", []):
            if r not in fuentes:
                err.append(f"set {s.get('artista')}: la fuente '{r}' no está en fuentes[]")

    sl = mods.get("setlist")
    if sl:
        if sl.get("estado") not in ("verificado", "referencia_prensa", "propio_de_mis_videos", "ninguno"):
            err.append("modulos.setlist.estado inválido")
        if sl.get("estado") == "referencia_prensa" and sl.get("orden_garantizado"):
            avi.append("setlist: 'referencia_prensa' no debería declarar orden_garantizado=true")
        for c in sl.get("canciones", []):
            if isinstance(c, dict):
                for mid in c.get("media", []):
                    if mid not in ids:
                        err.append(f"setlist: la canción '{c.get('titulo')}' apunta a media '{mid}' que no existe")

    pe = d["evento"].get("portada_externa")
    if pe:
        for k in ("archivo", "credito", "licencia", "url"):
            if not pe.get(k):
                err.append(f"portada_externa: falta '{k}' (una foto que no es tuya siempre lleva autor, licencia y origen)")
        if pe.get("url") and not URL.match(pe["url"]):
            err.append(f"portada_externa: url inválida {pe['url']}")
        if pe.get("archivo") and not visor and not os.path.isfile(os.path.join(base, pe["archivo"])):
            err.append(f"portada_externa: no existe el archivo {pe['archivo']}")
        if not pe.get("fecha"):
            avi.append("portada_externa sin 'fecha': aclarar de cuándo es la foto para no hacerla pasar por la del día")

    for mo in mods.get("material_oficial", []) or []:
        if not mo.get("credito"):
            err.append(f"material_oficial '{mo.get('titulo', mo.get('tipo'))}': falta el crédito")
        if not mo.get("archivo") and not mo.get("url"):
            err.append(f"material_oficial '{mo.get('titulo', mo.get('tipo'))}': necesita archivo o url")
        if mo.get("url") and not URL.match(mo["url"]):
            err.append(f"material_oficial: url inválida {mo['url']}")
    pl = mods.get("playlist")
    if pl and pl.get("url") and not URL.match(pl["url"]):
        err.append("playlist.url debe empezar con http(s)://")
    for p in mods.get("prensa", []) or []:
        if not URL.match(p.get("url", "")):
            err.append(f"prensa '{p.get('titulo')}': url inválida")

    for u in d.get("fuentes", []):
        if u.get("tipo") == "web" and not u.get("url"):
            avi.append(f"fuente {u.get('id')}: es web y no tiene url")
    for x in buscar_gps(d):
        err.append(f"{x}: el evento.json no puede llevar coordenadas (quedan solo en inventario.json, local)")

    # Material que siempre se busca: si no está, tiene que figurar en sin_datos (así se sabe que se intentó)
    sd = " ".join(d.get("sin_datos", [])).lower()
    for mod_, clave in (("material_oficial", "poster"), ("artista_ficha", "artista"), ("prensa", "prensa")):
        if not mods.get(mod_) and clave not in sd:
            avi.append(f"falta '{mod_}' y no figura en sin_datos: es parte de lo que siempre se busca (póster/flyer, ficha del artista, prensa)")
    if not d.get("sin_datos") and not mods.get("setlist"):
        avi.append("no hay setlist ni 'sin_datos': ¿se buscó y no se anotó lo que faltó?")
    return err, avi, media, mods, fuentes


def main(ruta, visor=False):
    base = os.path.dirname(os.path.abspath(ruta))
    try:
        d = json.load(open(ruta, encoding="utf-8"))
    except Exception as e:
        print(f"ERROR: no se pudo leer el JSON: {e}")
        return 1
    err, avi, media, mods, fuentes = validar(d, base, visor)
    for e in err:
        print("ERROR ", e)
    for a in avi:
        print("AVISO ", a)
    pub = sum(1 for m in media if m.get("publico", True))
    print(f"\n{len(media)} piezas ({pub} públicas), {len(mods)} módulos, {len(d.get('sin_datos', []))} marcados 'sin datos', {len(fuentes)} fuentes.")
    print("RESULTADO:", "NO VÁLIDO" if err else ("válido con avisos" if avi else "válido"))
    return 1 if err else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(args[0], "--visor" in sys.argv))
