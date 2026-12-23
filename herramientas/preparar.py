#!/usr/bin/env python3
"""Paso 5 del método: crear las copias livianas que usa el álbum, a partir de los originales.

Uso:
  python3 herramientas/preparar.py ruta/al/evento.json --origen CARPETA_DE_ORIGINALES [--forzar]

Para cada pieza de media con `origen` (nombre del archivo original):
  foto  -> media/<id>.jpg (1600 px) + media/<id>_t.jpg (600 px, miniatura)
  live  -> lo mismo + media/<id>.mp4 (clip de hasta 4 s)       [`origen_clip` = el video del Live Photo]
  video -> media/<id>.mp4 (720p, hasta 30 s, con audio) + media/<id>.jpg (póster)

Si a la pieza le faltan `archivo`, `miniatura` o `clip`, los completa en el evento.json
(guarda antes una copia en evento.json.bak). Los originales NO se tocan ni se mueven.

Necesita: ffmpeg (videos). Fotos: Pillow (y pillow-heif para HEIC) o, en macOS, sips.
"""
import json, os, shutil, subprocess, sys

FFMPEG = shutil.which("ffmpeg"); FFPROBE = shutil.which("ffprobe"); SIPS = shutil.which("sips")
try:
    from PIL import Image, ImageOps
    try:
        import pillow_heif; pillow_heif.register_heif_opener()
    except Exception:
        pass
except Exception:
    Image = None


def indice_originales(carpeta):
    idx = {}
    for raiz, dirs, files in os.walk(carpeta):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            idx.setdefault(f.lower(), os.path.join(raiz, f))
    return idx


def foto(origen, destino, destino_t):
    """Convierte a JPG (respeta la orientación del celular)."""
    tmp = destino + ".tmp.jpg"
    try:
        if Image is not None:
            try:
                im = ImageOps.exif_transpose(Image.open(origen))
            except Exception:
                im = None
        else:
            im = None
        if im is None:
            if not SIPS:
                raise RuntimeError("No pude abrir la foto. Instalá Pillow y pillow-heif (pip install pillow pillow-heif).")
            subprocess.run([SIPS, "-s", "format", "jpeg", "-Z", "1600", origen, "--out", tmp], capture_output=True, check=True)
            im = ImageOps.exif_transpose(Image.open(tmp)) if Image is not None else None
            if im is None:
                shutil.move(tmp, destino); return
        im = im.convert("RGB"); im.thumbnail((1600, 1600)); im.save(destino, quality=80, optimize=True)
        im.thumbnail((600, 600)); im.save(destino_t, quality=75)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def duracion(origen):
    if not FFPROBE:
        return 0.0
    r = subprocess.run([FFPROBE, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", origen], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return 0.0


def video(origen, destino, maximo):
    # Los iPhone graban en HDR de 10 bits: Chrome y otros no lo reproducen. Se pasa a SDR de 8 bits (anda en todos los navegadores).
    subprocess.run([FFMPEG, "-v", "error", "-y", "-i", origen, "-t", str(maximo), "-vf", "scale='min(720,iw)':-2,format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv",
                    "-c:v", "libx264", "-crf", "28", "-preset", "fast", "-profile:v", "high", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", destino],
                   capture_output=True, check=True)


def poster(origen, destino, seg):
    subprocess.run([FFMPEG, "-v", "error", "-y", "-ss", str(seg), "-i", origen, "-frames:v", "1", "-vf", "scale='min(720,iw)':-2", destino],
                   capture_output=True, check=True)


def main(ruta, origen_dir, forzar):
    base = os.path.dirname(os.path.abspath(ruta))
    d = json.load(open(ruta, encoding="utf-8"))
    idx = indice_originales(origen_dir)
    os.makedirs(os.path.join(base, "media"), exist_ok=True)
    cambios, hechos, fallas, bytes_total = False, 0, [], 0

    for m in d.get("media", []):
        mid, tipo = m["id"], m["tipo"]
        o = idx.get(os.path.basename(m.get("origen", "")).lower())
        if not o:
            fallas.append(f"{mid}: no encontré el original '{m.get('origen')}' en {origen_dir}")
            continue
        oc = idx.get(os.path.basename(m.get("origen_clip", "")).lower()) if m.get("origen_clip") else None
        if tipo == "video" and not (FFMPEG):
            fallas.append(f"{mid}: hace falta ffmpeg para los videos"); continue
        # nombres por contrato
        if tipo == "video":
            nuevos = {"archivo": f"media/{mid}.mp4", "miniatura": f"media/{mid}.jpg", "clip": f"media/{mid}.mp4"}
        else:
            nuevos = {"archivo": f"media/{mid}.jpg", "miniatura": f"media/{mid}_t.jpg"}
            if tipo == "live":
                nuevos["clip"] = f"media/{mid}.mp4"
        for k, v in nuevos.items():
            if not m.get(k):
                m[k] = v; cambios = True
        try:
            if tipo in ("foto", "live"):
                dest = os.path.join(base, m["archivo"])
                if forzar or not os.path.exists(dest):
                    foto(o, dest, os.path.join(base, m["miniatura"])); hechos += 1
                if tipo == "live" and oc:
                    dc = os.path.join(base, m["clip"])
                    if (forzar or not os.path.exists(dc)) and FFMPEG:
                        video(oc, dc, 4); hechos += 1
            else:
                dv = os.path.join(base, m["clip"])
                dur = duracion(o)
                if forzar or not os.path.exists(dv):
                    video(o, dv, 30); hechos += 1
                dp = os.path.join(base, m["miniatura"])
                if forzar or not os.path.exists(dp):
                    poster(o, dp, min(dur / 2, 3))
                if not m.get("duracion_s") and dur:
                    m["duracion_s"] = round(min(dur, 30), 1); cambios = True
        except Exception as e:
            fallas.append(f"{mid}: {e}")

    for raiz, _, files in os.walk(os.path.join(base, "media")):
        bytes_total += sum(os.path.getsize(os.path.join(raiz, f)) for f in files)
    if cambios:
        shutil.copy(ruta, ruta + ".bak")
        json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("evento.json completado (copia en evento.json.bak)")
    print(f"{hechos} archivos creados · media/ pesa {bytes_total / 1e6:.0f} MB · {len(fallas)} problemas")
    for f in fallas:
        print("  -", f)
    return 1 if fallas else 0


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--origen" not in sys.argv or len(args) != 2:
        print(__doc__); sys.exit(2)
    sys.exit(main(args[0], args[1], "--forzar" in sys.argv))
