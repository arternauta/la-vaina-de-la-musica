# Contrato de datos — La vaina de la música (v0.2)

Un álbum es **una carpeta con un `evento.json`** y una carpeta `media/`. La página HTML se arma leyendo ese archivo y nada más. Eso hace el proyecto replicable: cualquier IA, o una persona a mano, puede producir ese archivo.

- Esquema formal: `esquema/evento.schema.json`
- Validador: `python3 herramientas/validar.py ruta/al/evento.json`
- Ejemplo real: `ejemplo/romeo-escenario/evento.json`

## Reglas para la IA (las que no se negocian)

1. **Nunca inventar.** Si no se encontró un dato, no se rellena: se agrega el nombre del dato a `sin_datos`. La página **no lo muestra** en la presentación: queda en el menú ⓘ ("Lo que no se encontró").
2. **Todo dato de afuera lleva fuente.** Cada módulo apunta a `fuentes[]` y declara `confianza` (alta, media o baja). Los datos que salen de los archivos de la persona usan una fuente de tipo `archivos`.
3. **El evento lo confirma la persona.** La IA propone ("¿fue Romeo Santos, Rod Carew, 23/05/2023?") y recién con el sí se pone `confirmado_por_usuario: true` y se arma el álbum.
4. **Los pies de foto describen lo que se ve** o lo que la persona escribió. Nada de relatos inventados.
5. **Setlist sin garantía no se presenta como verdad.** El campo `setlist.estado` distingue `verificado` (hay una fuente que lista ESE show), `referencia_prensa` (narrado en una nota, orden no garantizado), `propio_de_mis_videos` y `ninguno`.
6. **Privacidad por defecto.** **`evento.json` nunca lleva GPS** (el validador lo rechaza), nombres propios no publicados, y `publico: false` en cualquier pieza que la persona no quiera mostrar. Los originales no se copian ni se suben a ningún lado: solo se consultan datos públicos (artista, fecha, lugar).

## Recorrido de la noche (automático)

No lleva datos propios: se arma solo con las piezas que tienen `hora_local`. Las ordena por hora (con `dia_siguiente` después de medianoche), toma hasta 30 repartidas a lo largo de la noche y las reproduce en pantalla completa con la hora grande y un color que va cambiando. Tiene ritmo de película: cortes de largo variado, fotos con zoom lento, una tarjeta de título cada vez que cambia el capítulo (por eso conviene que cada pieza lleve `capitulo`) y, en un par de momentos, tres clips a la vez. Dura alrededor de un minuto. Cada capítulo también tiene su propio botón "Reproducir este capítulo", con los clips completos. **Si hay menos de 5 piezas con hora, el botón no aparece.** Por eso conviene que cada pieza lleve `hora_local`.

## Portada con foto del artista (`evento.portada_externa`) — opcional

Por defecto la portada (hero) es una pieza tuya (`evento.portada`). Si quieres una foto del artista que **no es tuya**, va en `evento.portada_externa`:

- La foto la elige la persona. La IA **nunca la descarga sin que la persona lo pida o lo autorice**. Si hay una con licencia libre (Wikimedia Commons) y de una fecha cercana al show, se prefiere; si no, se puede usar una foto de prensa. El proyecto es de uso personal: lo que se haga con un álbum que se publica o se vende es responsabilidad de quien lo arma.
- Obligatorios: `archivo` (copia en `media/`), `credito` (autor), `licencia` (ej. "CC BY-SA 2.0" o "uso personal, sin licencia libre") y `url` (página de origen). El validador rechaza la portada si falta alguno.
- Recomendado: `fecha` (de cuándo es la foto). Se muestra junto al crédito para que no pase por una foto de esa noche: si es de otro año, se dice.
- La página muestra el crédito y la licencia en el hero, con link al origen. Tiene que quedar visible: es una condición de las licencias.
- Para lo que no entra aquí (pósters, fotos de prensa con derechos) se usa `material_oficial`: solo link y crédito, sin copia.

## Búsquedas por defecto

La IA busca siempre, sin que se lo pidan: póster/flyer y material de apoyo, fotos oficiales, ficha del artista, opiniones y prensa, setlist, gira, lugar, contexto del día y clima. Lo que no aparece va a `sin_datos`.

## Presentación vs. detalle

La página principal muestra solo lo que existe, sin fuentes ni avisos. Las fuentes, la confianza y lo no encontrado viven en el menú ⓘ ("Fuentes y detalles"). Hoy el álbum sale **solo en español**.

## Obligatorio y opcional

| Bloque | ¿Obligatorio? | Qué contiene |
|---|---|---|
| `version`, `evento` (título, fecha), `media` | Sí | Qué fue, cuándo, y las piezas |
| `capitulos` | No | Cómo se agrupa la historia |
| `modulos.*` | No | Cada uno aparece en la página **solo si existe** |
| `sin_datos` | No | Lo que se buscó y no se encontró |
| `fuentes`, `privacidad` | Recomendado | De dónde salió cada cosa y qué no se publica |

## Módulos disponibles

`linea_de_tiempo` · `numeros` · `clima` · `gira` · `lugar_ficha` · `artista_ficha` · `material_oficial` · `setlist` · `playlist` · `entrada` · `prensa` · `contexto_dia` · `personal`

- `material_oficial[]`: póster, flyer, fotos oficiales. Siempre con `url` y `credito`; **no se copian al álbum**.
- `artista_ficha`: resumen parafraseado + datos clave (`datos: [{etiqueta, valor}]`) + link.
- `prensa[]`: lleva `tipo` (`resena | cronica | anuncio | nota_previa | entrevista`) y `fecha`. Un anuncio no es una reseña.
- `setlist.canciones` acepta texto o `{titulo, hora_local, media[], nota}` para enlazar una canción con tus clips.

`personal` es el único que no se busca en internet: son las 3 o 4 preguntas que solo la persona puede contestar (con quién fue, qué momento le marcó, cuántas veces vio al artista, una frase para recordarlo). Las que faltan quedan en `preguntas_pendientes`.

## Tipos de evento

- **Un show:** `evento.sets` tiene 1 o 2 entradas (artista y telonero).
- **Un festival:** `evento.sets` tiene muchas entradas con `escenario` y `inicio_local`.
- **Una noche sin datos públicos** (un bar, un cumpleaños con banda): se completan `evento` y `media`, y todo lo demás queda en `sin_datos`. El álbum sale igual.

## Piezas (`media`)

- `tipo: foto | video | live`. `live` es una foto con un clip corto (Live Photo): un solo ítem con `archivo` (imagen) y `clip` (video).
- Siempre se publican copias livianas: imágenes a 1600 px y videos a 720p. Los originales quedan donde están.
- `hora_local` es la hora de la zona del evento; si pasó la medianoche, `dia_siguiente: true`.
- `origen` (y `origen_clip` para un Live) guarda el nombre del archivo original: lo usan `preparar.py` para crear las copias y `visor.html` para encontrar cada archivo en tu carpeta. `exportar.py` lo quita del zip.

## Cuidado con las fechas de los archivos

Al copiar o exportar, los archivos de video pueden perder su fecha de captura y quedar con la fecha de copia. La fecha real de un video está en su metadato interno (`creation_time`), y la de una foto en su EXIF. Para ubicar un evento, la IA tiene que leer esos metadatos y no la fecha del archivo.
