#!/usr/bin/env python3
"""Trae el clima medido de la noche del evento y lo guarda en modulos.clima.

Uso:
  python3 herramientas/clima.py ruta/al/evento.json [--lat 9.03 --lon -79.49] [--desde 18:00 --hasta 01:00] [--lluvia] [--estado lluvia]

Fuente: Open-Meteo, datos históricos (open-meteo.com, licencia CC BY 4.0). Es un MODELO sobre una malla de ~25 km,
no una estación: sirve para temperatura y humedad, pero puede NO registrar una lluvia local fuerte.
Por eso la lluvia en mm no se guarda salvo que pidas --lluvia (revisá que coincida con lo que cuenta la prensa).

Qué se envía a internet: el nombre de la ciudad (o las coordenadas que pases) y las fechas. Nada de tus fotos ni de tu persona.
"""
import json, os, shutil, sys, urllib.parse, urllib.request


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "la-vaina-de-la-musica/0.2"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def arg(nombre, default=None):
    return sys.argv[sys.argv.index(nombre) + 1] if nombre in sys.argv else default


def main(ruta):
    d = json.load(open(ruta, encoding="utf-8"))
    ev = d["evento"]; lugar = ev.get("lugar", {})
    lat, lon = arg("--lat"), arg("--lon")
    if not (lat and lon):
        q = lugar.get("ciudad")
        if not q:
            print("Falta evento.lugar.ciudad (o pasá --lat y --lon)."); return 2
        r = get("https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode({"name": q, "count": 10, "language": "es"}))
        res = r.get("results") or []
        pais = (lugar.get("pais") or "").lower()
        cand = [x for x in res if pais and pais in (x.get("country", "") or "").lower()] or res
        if not cand:
            print(f"No encontré '{q}'. Pasá --lat y --lon."); return 2
        lat, lon = cand[0]["latitude"], cand[0]["longitude"]
        print(f"Lugar usado: {cand[0].get('name')}, {cand[0].get('country')} ({lat:.2f}, {lon:.2f})")
    tz = ev.get("zona_horaria") or "auto"
    f = ev["fecha"]
    import datetime as dt
    f2 = (dt.date.fromisoformat(f) + dt.timedelta(days=1)).isoformat()
    h = get("https://archive-api.open-meteo.com/v1/archive?" + urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "start_date": f, "end_date": f2,
        "hourly": "temperature_2m,relative_humidity_2m,precipitation", "timezone": tz}))["hourly"]
    d0, d1 = arg("--desde", "18:00"), arg("--hasta", "01:00")
    sel = []
    for i, t in enumerate(h["time"]):
        dia, hh = t.split("T")
        ok = (dia == f and hh >= d0) or (dia == f2 and hh <= d1) if d1 < d0 else (dia == f and d0 <= hh <= d1)
        if ok and h["temperature_2m"][i] is not None:
            sel.append(i)
    if not sel:
        print("El archivo meteorológico no devolvió datos para esas horas."); return 1
    temp = [h["temperature_2m"][i] for i in sel]; hum = [h["relative_humidity_2m"][i] for i in sel]; pre = [h["precipitation"][i] or 0 for i in sel]
    cl = d.setdefault("modulos", {}).setdefault("clima", {})
    cl["temperatura_c"] = round(sum(temp) / len(temp), 1)
    cl["humedad_pct"] = round(sum(hum) / len(hum))
    if "--lluvia" in sys.argv:
        cl["lluvia_mm"] = round(sum(pre), 1)
    if arg("--estado"):
        cl["estado"] = arg("--estado")
    cl.setdefault("detalle", f"Entre {min(temp):.0f} y {max(temp):.0f} °C, con humedad de {min(hum):.0f} a {max(hum):.0f} % ({d0} a {d1}).")
    cl["confianza"] = cl.get("confianza", "media")
    fid = "w_meteo"
    d.setdefault("fuentes", [])
    if not any(x["id"] == fid for x in d["fuentes"]):
        d["fuentes"].append({"id": fid, "tipo": "web", "titulo": "Open-Meteo: datos meteorológicos históricos (modelo, malla de ~25 km)",
                             "url": "https://open-meteo.com/en/docs/historical-weather-api", "consultada": dt.date.today().isoformat()})
    cl["fuentes"] = sorted(set(cl.get("fuentes", []) + [fid]))
    shutil.copy(ruta, ruta + ".bak")
    json.dump(d, open(ruta, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"Temperatura media {cl['temperatura_c']} °C · humedad media {cl['humedad_pct']} % · lluvia del modelo {sum(pre):.1f} mm en {len(sel)} horas")
    if "--lluvia" not in sys.argv and sum(pre) < 1:
        print("Ojo: el modelo casi no registra lluvia. Si la prensa o tus fotos muestran lluvia, no uses --lluvia.")
    return 0


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--") and not (sys.argv[sys.argv.index(x) - 1] in ("--lat", "--lon", "--desde", "--hasta", "--estado"))]
    if len(a) != 1:
        print(__doc__); sys.exit(2)
    sys.exit(main(a[0]))
