# La vaina de la música

Convertí tus fotos y videos de un concierto en un **álbum web** con todo lo que pasó ese día: tus momentos ordenados por hora, el setlist, el clima, la gira, la reseña de la prensa, la ficha del artista y más. Funciona con **cualquier IA** (Claude, Gemini, ChatGPT…) y se abre con doble clic. Tus fotos no se suben a ningún lado.

👉 Mirá el ejemplo: abrí `ejemplo/romeo-escenario/index.html`.

## Dos formas de usarlo

### A. Modo completo (una IA que corre programas: Claude Code, Gemini CLI, Codex…)

1. Bajá esta carpeta (o clonala con git) y abrila con tu IA.
2. Decile: **"Leé AGENTS.md y armame el álbum de mi concierto. Mis fotos están en `<carpeta>`."**
3. La IA va a: leer las fechas reales de tus archivos → proponerte qué eventos encontró → pedirte que confirmes → buscar datos del show (con fuentes) → elegir las mejores piezas → hacerte 3 o 4 preguntas → armar el álbum.
4. Abrí `albumes/<tu-concierto>/index.html`.

Requisitos: Python 3, `ffmpeg` y `pip install pillow pillow-heif` (la IA te lo explica si falta algo).

### B. Modo express (un chat común, sin instalar nada)

Seguí `PROMPT-EXPRESS.md`: la IA te devuelve un `evento.json` y lo abrís en `visor.html` con tu carpeta de fotos.

## Para tu vida entera

Cuando tengas varios álbumes en `albumes/`:

```bash
python3 herramientas/indice.py albumes --nombre "Tu nombre"
```

Abrí `albumes/indice.html`: línea de tiempo, artistas más vistos, ciudades y filtros.

## Qué hay en cada carpeta

| Carpeta / archivo | Para qué |
|---|---|
| `AGENTS.md` | Las instrucciones para la IA (el método paso a paso) |
| `CONTRATO.md` + `esquema/` | El formato de datos (`evento.json`) |
| `herramientas/` | `inventario` · `validar` · `preparar` · `clima` · `armar` · `indice` · `exportar` |
| `plantilla/` | Las páginas HTML (álbum e índice) |
| `visor.html` | Abre un álbum sin instalar nada |
| `ejemplo/` | Álbum de ejemplo, solo escenario y calle, sin personas |
| `albumes/` | **Tus** álbumes (no se suben a git) |

## Privacidad y respeto

- Tus fotos, videos y GPS quedan en tu computadora. A internet salen solo búsquedas de texto (artista, lugar, fecha) y la consulta del clima.
- La IA no inventa: cada dato externo tiene fuente, y lo que no encuentra no se muestra (queda en el menú ⓘ).
- Pósters y fotos oficiales se enlazan con su crédito; **no se copian**.
- Antes de compartir un álbum, revisá quién aparece. `exportar.py` arma un zip sin originales.

## Uso personal

La vaina de la música es para que **cada persona arme su propio álbum**, no para comercializarlo. Las fotos ajenas que uses (por ejemplo una foto de prensa del artista en la portada) se muestran con su crédito y su origen. Si publicás o vendés un álbum, el uso de esas fotos es responsabilidad tuya.

## Estado

Versión 0.2, solo en español. Pendiente de definir: licencia del proyecto.

`visor.html` incluye [heic2any](https://github.com/alexcorvi/heic2any) (licencia MIT, ver `herramientas/heic2any.LICENSE.md`) para mostrar fotos HEIC en cualquier navegador.
