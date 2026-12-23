# Modo express (para ChatGPT, Gemini o cualquier chat, sin instalar nada)

Sirve cuando tu IA **no puede ejecutar programas** ni tocar tus archivos. Tú le pasás una lista de nombres de archivos, ella te devuelve **un solo archivo** (`evento.json`), y lo abres en `visor.html` junto con la carpeta de tus fotos. Tus fotos nunca salen de tu computadora.

## Cómo usarlo

1. Abre un chat nuevo con tu IA (con búsqueda en internet activada si la tiene).
2. Pega el texto de abajo y completa lo que está entre `< >`.
3. Si puedes, adjuntale 15–40 fotos representativas (o la lista de nombres con horas) para que ponga los pies de foto.
4. Copia el JSON que te devuelve en un archivo llamado `evento.json`.
5. Abre `visor.html` en tu navegador, elige `evento.json` y la carpeta con tus fotos y videos, y toca **Abrir álbum**.

> **Formatos del iPhone.** No tienes que convertir nada: el visor trae adentro un decodificador y muestra las fotos HEIC en cualquier navegador (las grandes pueden tardar unos segundos).
> Los videos grabados en HDR pueden no reproducirse fuera de Safari; si alguno no anda, el visor avisa y ahí lo abres en Safari. El modo completo (`preparar.py`) los convierte solo.

## El texto para pegar

```
Vas a ayudarme a armar el álbum de un concierto al que fui. Respondé SOLO con un JSON válido (versión 0.2 del contrato "La vaina de la música"), sin explicaciones ni texto alrededor.

Datos del evento:
- Artista: <artista>
- Fecha: <AAAA-MM-DD>
- Lugar y ciudad: <estadio/sala, ciudad, país>
- Zona horaria (ej. America/Panama): <zona>
- Mis archivos (nombre y hora local si la sé):
<IMG_0001.HEIC 18:40 | IMG_0002.MOV 23:45 | ...>
- Cosas mías que quiero que aparezcan: <con quién fui, qué sentí, etc.>

Reglas:
1. Busca en internet: póster o flyer oficial, fotos oficiales (solo links con crédito, no las copies), ficha del artista (parafraseá, no copies), reseñas y crónicas de ese show (con tipo y fecha), setlist, datos de la gira y del lugar, y qué pasó ese día en la ciudad.
2. NO inventes nada. Cada dato externo lleva "fuentes" (ids de la lista "fuentes") y "confianza" ("alta"|"media"|"baja"). Si no lo encontrás, ponelo en "sin_datos" y no lo escribas en ningún otro lado.
3. Una nota previa o un anuncio NO es una reseña: marcalo con "tipo": "nota_previa" o "anuncio".
4. Setlist: "estado": "verificado" solo si una fuente dice que se tocó; "referencia_prensa" si es de prensa; "ninguno" si no hay. Pon "orden_garantizado": false si no es seguro.
5. Nada de coordenadas GPS en ningún campo.
6. Cada archivo mío va en "media" con "id" único, "tipo" ("foto"|"video"|"live"), "origen" (el nombre exacto que te pasé; para un Live Photo, "origen_clip" con el nombre del video), "hora_local" ("HH:MM") y un "pie" corto. Marca "destacado": true en 3–6.
7. Agrupa las piezas en "capitulos" (antes, camino, espera, show, después).
8. "confirmado_por_usuario": true.

Estructura:
{"version":"0.2","evento":{"id":"artista-ciudad-año","titulo":"","fecha":"","zona_horaria":"","confirmado_por_usuario":true,"tipo":"concierto","lugar":{"nombre":"","ciudad":"","pais":""},"sets":[{"artista":"","rol":"principal"}],"portada":"<id de media>"},
"capitulos":[{"id":"","titulo":""}],
"media":[{"id":"","tipo":"foto","origen":"","hora_local":"","pie":"","capitulo":""}],
"modulos":{"artista_ficha":{"resumen":[""],"datos":[{"etiqueta":"","valor":""}],"url":"","fuentes":[],"confianza":"media"},"material_oficial":[{"tipo":"poster","titulo":"","url":"","credito":"","fuentes":[]}],"setlist":{"estado":"","orden_garantizado":false,"canciones":[""],"fuentes":[],"confianza":"media"},"prensa":[{"medio":"","titulo":"","url":"","tipo":"resena","fecha":"","resumen":"","fuentes":[]}],"gira":{"nombre":"","detalle":"","fuentes":[],"confianza":"media"},"lugar_ficha":{"detalle":"","capacidad":0,"fuentes":[],"confianza":"media"},"clima":{"estado":"","detalle":"","fuentes":[],"confianza":"media"},"personal":{"con_quien":[],"veces_visto":null,"preguntas_pendientes":[]}},
"sin_datos":[""],
"fuentes":[{"id":"","tipo":"web","titulo":"","url":"","consultada":"AAAA-MM-DD"}],
"generado_con":{"herramienta":"","modelo":"","fecha":""},
"privacidad":{"publicar_nombres":false}}
(Omite los módulos para los que no encuentres datos.)
```

## Qué pierde el modo express

- No se calcula el clima medido (puedes pedirle a la IA que lo busque y lo ponga con fuente).
- No hay miniaturas livianas: las fotos se cargan tal cual. Para un álbum grande, usa el modo completo.
- Los pies de foto y las horas dependen de lo que le cuentes.
