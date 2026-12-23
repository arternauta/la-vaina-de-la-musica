#!/usr/bin/env python3
"""Paso 1 del método: leer una carpeta de fotos y videos y proponer qué eventos hay adentro.

Uso:
  python3 herramientas/inventario.py CARPETA [--utc -5] [--hueco-horas 4]
                                     [--desde AAAA-MM-DD] [--hasta AAAA-MM-DD]
                                     [--salida inventario.json]

Qué hace:
  * Lee la FECHA REAL DE CAPTURA de cada archivo (metadatos internos, NO la fecha del archivo:
    al copiar o exportar, la fecha del archivo cambia y los videos pierden la suya).
  * Lee el GPS (si hay) y lo deja solo en inventario.json. Ese archivo es LOCAL: no se sube ni se comparte.
  * Une cada Live Photo (foto + clip) en un solo momento.
  * Agrupa los archivos en salidas/eventos por huecos de tiempo y propone cuáles parecen un show.

Funciona con lo que haya instalado, de mejor a peor: exiftool, Pillow (+ pillow-heif), ffprobe, mdls (macOS).
Si una fecha sale del archivo y no de sus metadatos, se marca "fecha_dudosa".
"""
import argparse, collections, datetime as dt, json, os, re, shutil, statistics, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

FOTO = {"jpg", "jpeg", "png", "heic", "heif", "webp", "tif", "tiff", "dng", "gif"}
VIDEO = {"mov", "mp4", "m4v", "avi", "mkv", "3gp", "mts"}
CAPTURA = re.compile(r"captura|screenshot|screen shot|screen_shot|^img_e?\d+\.png$", re.I)

HERR = {
    "exiftool": shutil.which("exiftool"),
    "ffprobe": shutil.which("ffprobe"),
    "mdls": shutil.which("mdls"),
    "pil": False,
    "pillow_heif": False,
}
try:
    from PIL import Image
    HERR["pil"] = True
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
        HERR["pillow_heif"] = True
    except Exception:
        pass
except Exception:
    Image = None


def a_utc(naive, offset_h):
    return (naive - dt.timedelta(hours=offset_h)).replace(tzinfo=dt.timezone.utc)


def parse_exif_fecha(s):
    s = str(s).strip().split(".")[0]
    for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S"):
        try:
            return dt.datetime.strptime(s[:19], fmt)
        except ValueError:
            pass
    return None


def parse_offset(s):
    m = re.match(r"^([+-])(\d{2}):?(\d{2})$", str(s or "").strip())
    if not m:
        return None
    v = int(m.group(2)) + int(m.group(3)) / 60
    return v if m.group(1) == "+" else -v


def gps_pil(ex):
    try:
        g = ex.get_ifd(0x8825)
        if not g or 2 not in g or 4 not in g:
            return None
        def dec(v, ref):
            x = float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600
            return -x if ref in ("S", "W") else x
        return round(dec(g[2], g.get(1, "N")), 5), round(dec(g[4], g.get(3, "E")), 5)
    except Exception:
        return None


def foto_info(path, utc):
    """-> (fecha_utc, fuente, dudosa, gps)"""
    if HERR["pil"]:
        try:
            im = Image.open(path)
            ex = im.getexif()
            sub = ex.get_ifd(0x8769) if ex else {}
            f = sub.get(36867) or sub.get(36868) or ex.get(306)
            n = parse_exif_fecha(f) if f else None
            if n:
                off = parse_offset(sub.get(36880))
                return a_utc(n, off if off is not None else utc), "exif", False, gps_pil(ex)
        except Exception:
            pass
    if HERR["mdls"]:
        try:
            out = subprocess.run(["mdls", "-raw", "-name", "kMDItemContentCreationDate", path], capture_output=True, text=True, timeout=20).stdout.strip()
            m = re.match(r"(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2}) \+0000", out)
            if m:
                lat = subprocess.run(["mdls", "-raw", "-name", "kMDItemLatitude", path], capture_output=True, text=True, timeout=20).stdout.strip()
                lon = subprocess.run(["mdls", "-raw", "-name", "kMDItemLongitude", path], capture_output=True, text=True, timeout=20).stdout.strip()
                g = (round(float(lat), 5), round(float(lon), 5)) if lat not in ("", "(null)") and lon not in ("", "(null)") else None
                return dt.datetime.strptime(m.group(1) + " " + m.group(2), "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc), "spotlight", False, g
        except Exception:
            pass
    return dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc), "fecha_del_archivo", True, None


def iso6709(s):
    m = re.match(r"^([+-]\d+\.\d+)([+-]\d+\.\d+)", s or "")
    return (round(float(m.group(1)), 5), round(float(m.group(2)), 5)) if m else None


def video_info(path, utc):
    if HERR["ffprobe"]:
        try:
            out = subprocess.run([HERR["ffprobe"], "-v", "error", "-show_entries", "format_tags:format=duration", "-of", "json", path],
                                 capture_output=True, text=True, timeout=30).stdout
            j = json.loads(out or "{}")
            t = {k.lower(): v for k, v in (j.get("format", {}).get("tags") or {}).items()}
            dur = float(j.get("format", {}).get("duration") or 0)
            g = iso6709(t.get("com.apple.quicktime.location.iso6709"))
            c = t.get("com.apple.quicktime.creationdate")  # hora local CON desfase: la más fiable en iPhone
            if c:
                m = re.match(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})([+-]\d{2}):?(\d{2})", c)
                if m:
                    n = dt.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S")
                    return a_utc(n, parse_offset(m.group(2) + ":" + m.group(3))), "quicktime_creationdate", False, g, dur
            c = t.get("creation_time")
            if c:
                n = parse_exif_fecha(c.replace("Z", ""))
                if n and n.year > 1990:
                    return n.replace(tzinfo=dt.timezone.utc), "creation_time", False, g, dur
            return dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc), "fecha_del_archivo", True, g, dur
        except Exception:
            pass
    if HERR["mdls"]:
        try:
            out = subprocess.run(["mdls", "-raw", "-name", "kMDItemContentCreationDate", path], capture_output=True, text=True, timeout=20).stdout.strip()
            m = re.match(r"(\d{4}-\d{2}-\d{2}) (\d{2}:\d{2}:\d{2}) \+0000", out)
            if m and not out.startswith(str(dt.datetime.now().year)):
                return dt.datetime.strptime(m.group(1) + " " + m.group(2), "%Y-%m-%d %H:%M:%S").replace(tzinfo=dt.timezone.utc), "spotlight", False, None, 0.0
        except Exception:
            pass
    return dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc), "fecha_del_archivo", True, None, 0.0


def leer(args_path):
    path, rel, utc = args_path
    ext = rel.rsplit(".", 1)[-1].lower()
    nombre = os.path.basename(rel)
    try:
        if ext in FOTO:
            f, fu, dud, g = foto_info(path, utc); dur = None
            tipo = "foto"
        else:
            f, fu, dud, g, dur = video_info(path, utc)
            tipo = "video"
        return {"archivo": rel, "tipo": tipo, "utc": f.strftime("%Y-%m-%dT%H:%M:%SZ"), "fuente_fecha": fu, "fecha_dudosa": dud,
                "gps": list(g) if g else None, "duracion_s": round(dur, 1) if dur else None,
                "bytes": os.path.getsize(path), "posible_captura": bool(tipo == "foto" and CAPTURA.search(nombre) and ext == "png")}
    except Exception as e:
        return {"archivo": rel, "error": str(e)}


def local(utc_s, utc_h):
    return dt.datetime.strptime(utc_s, "%Y-%m-%dT%H:%M:%SZ") + dt.timedelta(hours=utc_h)


def parear(items):
    """Live Photo = misma raíz de nombre, una foto y un video, a menos de 5 s."""
    por = collections.defaultdict(list)
    for it in items:
        por[os.path.splitext(it["archivo"])[0].lower()].append(it)
    for lst in por.values():
        fotos = [i for i in lst if i["tipo"] == "foto"]; vids = [i for i in lst if i["tipo"] == "video"]
        if len(fotos) == 1 and len(vids) == 1:
            a = dt.datetime.strptime(fotos[0]["utc"], "%Y-%m-%dT%H:%M:%SZ"); b = dt.datetime.strptime(vids[0]["utc"], "%Y-%m-%dT%H:%M:%SZ")
            if abs((a - b).total_seconds()) <= 5:
                fotos[0]["par"] = vids[0]["archivo"]; vids[0]["par_de"] = fotos[0]["archivo"]


def agrupar(items, hueco_h, utc_h):
    validos = sorted([i for i in items if "utc" in i and not i.get("par_de")], key=lambda i: i["utc"])
    grupos, actual, prev = [], [], None
    for it in validos:
        t = dt.datetime.strptime(it["utc"], "%Y-%m-%dT%H:%M:%SZ")
        if prev is not None and (t - prev).total_seconds() > hueco_h * 3600:
            grupos.append(actual); actual = []
        actual.append(it); prev = t
    if actual:
        grupos.append(actual)
    out = []
    for n, g in enumerate(grupos, 1):
        ts = [dt.datetime.strptime(i["utc"], "%Y-%m-%dT%H:%M:%SZ") for i in g]
        ini, fin = ts[0], ts[-1]
        fotos = sum(1 for i in g if i["tipo"] == "foto"); vids = sum(1 for i in g if i["tipo"] == "video")
        gps = [i["gps"] for i in g if i.get("gps")]
        centro = [round(statistics.median(x[0] for x in gps), 3), round(statistics.median(x[1] for x in gps), 3)] if gps else None
        horas = collections.Counter((t + dt.timedelta(hours=utc_h)).hour for t in ts)
        noche = sum(c for h, c in horas.items() if h >= 19 or h <= 3) / len(g)
        # ráfagas: tramos continuos con huecos de menos de 20 minutos
        raf, cur = [], [ts[0]]
        for a, b in zip(ts, ts[1:]):
            if (b - a).total_seconds() > 1200:
                raf.append(cur); cur = []
            cur.append(b)
        raf.append(cur)
        rafagas = [{"inicio_local": (r[0] + dt.timedelta(hours=utc_h)).strftime("%Y-%m-%d %H:%M"), "fin_local": (r[-1] + dt.timedelta(hours=utc_h)).strftime("%H:%M"), "n": len(r)} for r in raf if len(r) >= 5]
        puntaje = round(0.4 * noche + 0.3 * min(1, vids / 10) + 0.3 * min(1, len(g) / 30), 2)
        out.append({
            "id": f"g{n:03d}",
            "inicio_local": (ini + dt.timedelta(hours=utc_h)).strftime("%Y-%m-%d %H:%M"),
            "fin_local": (fin + dt.timedelta(hours=utc_h)).strftime("%Y-%m-%d %H:%M"),
            "duracion_h": round((fin - ini).total_seconds() / 3600, 1),
            "momentos": len(g), "fotos": fotos, "videos": vids,
            "con_gps": len(gps), "centro_gps": centro,
            "pico_hora_local": max(horas, key=horas.get),
            "fraccion_de_noche": round(noche, 2),
            "rafagas": rafagas[:6],
            "capturas_de_pantalla": sum(1 for i in g if i.get("posible_captura")),
            "fechas_dudosas": sum(1 for i in g if i.get("fecha_dudosa")),
            "puntaje_show": puntaje,
            "archivos": [i["archivo"] for i in g],
        })
    return out


def main():
    ap = argparse.ArgumentParser(description="Inventario de fotos y videos agrupado por eventos")
    ap.add_argument("carpeta")
    ap.add_argument("--utc", type=float, default=None, help="Desfase horario del lugar, en horas (ej. -5 para Panamá). Por defecto, el de esta computadora.")
    ap.add_argument("--hueco-horas", type=float, default=4.0, help="Hueco de tiempo que separa un evento de otro (por defecto 4 h)")
    ap.add_argument("--desde"); ap.add_argument("--hasta")
    ap.add_argument("--salida", default="inventario.json")
    a = ap.parse_args()
    utc = a.utc if a.utc is not None else time.localtime().tm_gmtoff / 3600
    if not os.path.isdir(a.carpeta):
        print("No existe la carpeta:", a.carpeta); return 2
    print("Herramientas:", ", ".join(f"{k}={'sí' if v else 'no'}" for k, v in HERR.items()))
    if not (HERR["pil"] or HERR["mdls"]):
        print("AVISO: sin Pillow ni mdls las fotos usan la fecha del archivo (poco fiable). Instalá Pillow: pip install pillow pillow-heif")
    if not HERR["ffprobe"]:
        print("AVISO: sin ffprobe (viene con ffmpeg) los videos usan la fecha del archivo (poco fiable).")
    trabajos = []
    for raiz, dirs, files in os.walk(a.carpeta):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            e = f.rsplit(".", 1)[-1].lower() if "." in f else ""
            if f.startswith(".") or (e not in FOTO and e not in VIDEO):
                continue
            p = os.path.join(raiz, f)
            trabajos.append((p, os.path.relpath(p, a.carpeta), utc))
    print(f"{len(trabajos)} archivos de foto y video. Leyendo metadatos...")
    with ThreadPoolExecutor(8) as ex:
        items = list(ex.map(leer, trabajos))
    errores = [i for i in items if "error" in i]; items = [i for i in items if "error" not in i]
    if a.desde: items = [i for i in items if local(i["utc"], utc).strftime("%Y-%m-%d") >= a.desde]
    if a.hasta: items = [i for i in items if local(i["utc"], utc).strftime("%Y-%m-%d") <= a.hasta]
    parear(items)
    grupos = agrupar(items, a.hueco_horas, utc)
    dudosas = sum(1 for i in items if i["fecha_dudosa"])
    res = {"version": "0.1", "carpeta": os.path.abspath(a.carpeta), "generado": dt.datetime.now().isoformat(timespec="seconds"), "desfase_horas": utc,
           "herramientas": HERR, "archivos_total": len(items), "fechas_dudosas": dudosas, "errores": errores[:50],
           "aviso": "Contiene coordenadas GPS. Es un archivo LOCAL: no lo subas ni lo compartas.",
           "grupos": grupos, "archivos": items}
    with open(a.salida, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(f"\n{len(items)} archivos leídos, {dudosas} con fecha dudosa, {len(errores)} con error. {len(grupos)} grupos (hueco {a.hueco_horas} h, desfase {utc:+g} h).")
    print("Candidatos a show (mayor puntaje primero):\n")
    print(f"{'grupo':6} {'inicio':17} {'dur(h)':>6} {'fotos':>5} {'vids':>5} {'gps':>4} {'noche':>5} {'punt':>5}")
    for g in sorted(grupos, key=lambda g: -g["puntaje_show"])[:12]:
        print(f"{g['id']:6} {g['inicio_local']:17} {g['duracion_h']:>6} {g['fotos']:>5} {g['videos']:>5} {g['con_gps']:>4} {g['fraccion_de_noche']:>5} {g['puntaje_show']:>5}")
    print(f"\nGuardado en {a.salida}  (local: contiene GPS).")
    if dudosas:
        print(f"OJO: {dudosas} archivos no tienen fecha de captura legible y se ubicaron por la fecha del archivo.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
