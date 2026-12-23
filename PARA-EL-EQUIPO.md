# La vaina de la música — para el equipo (v0.2)

## Qué es
Una persona le pasa a una IA las fotos y videos de un concierto. La IA arma un **álbum web** (un `index.html` que se abre con doble clic) con sus momentos ordenados por hora y los datos públicos del show: setlist, clima, gira, prensa, ficha del artista. No inventa datos: cada dato lleva fuente y lo que no encuentra no se muestra.

## Verlo en 2 minutos
1. Abre `ejemplo/romeo-escenario/index.html` en el navegador (mejor Chrome o Safari).
2. Toca **▶ Mira la noche**: recorrido de ~1 minuto con la hora en pantalla.
3. Toca el botón **ⓘ** (abajo a la derecha): fuentes y lo que no se encontró. Esos detalles no están en la presentación a propósito.
4. Prueba también **▶ Reproducir este capítulo** y, en el celular, la galería.

El ejemplo usa solo piezas de escenario y calle, sin personas identificables. El álbum completo de la persona que lo armó no viene en este paquete.

## Cómo se usa
- **Modo completo** (una IA que corre programas, tipo Claude Code o Gemini CLI): abrir esta carpeta y decir "Lee AGENTS.md y armame el álbum. Mis fotos están en <carpeta>". Está en `README.md`.
- **Modo express** (un chat común): `PROMPT-EXPRESS.md` + `visor.html`. La IA devuelve un `evento.json` y la persona lo abre en el visor con su carpeta de fotos. No se instala nada.

## Cómo probarlo (15–20 minutos)
Lo ideal es que cada persona pruebe con **un concierto suyo** y con **la IA que use normalmente**.

1. Elige un show al que fuiste y juntá entre 15 y 40 fotos y videos en una carpeta (con celular de cualquier marca).
2. Abre `PROMPT-EXPRESS.md`, copia el texto, completa los datos y pégalo en tu chat (ChatGPT, Gemini, Claude, lo que uses). Si tu IA puede buscar en internet, activala. Pasale los nombres de tus archivos, y las fotos si te deja.
3. Guarda lo que te devuelve como `evento.json`.
4. Abre `visor.html`, elige el `evento.json` y la carpeta con tus fotos, y toca **Abrir álbum**.
5. Mira el álbum: portada, recorrido de la noche, galería (también en el celular), menú ⓘ.
6. Completa `FEEDBACK.md` (hay una plantilla corta) y mandalo a quien coordina la prueba.

Si tu IA puede correr programas (Claude Code, Gemini CLI), prueba el **modo completo** del `README.md` y avisa cuál de los dos usaste.

**Qué nos importa que mires**
- ¿La IA entendió las instrucciones o se perdió? ¿Inventó algo? (Revisa fechas, setlist y reseñas.)
- ¿El `evento.json` que devolvió abre en el visor sin errores?
- ¿Le faltó algo que esperabas ver? ¿Sobró algo?
- ¿El recorrido de la noche te gustó o se hizo largo?
- ¿Algo no se vio en tu navegador o en tu celular?

## Qué probamos y qué no
**Probado**
- Un álbum real (Romeo Santos, Panamá 2023): 213 archivos, 28 piezas elegidas, de punta a punta.
- Cuatro álbumes inventados muy distintos (mínimo de 3 fotos, 70 piezas sin horas ni capítulos, festival con varios escenarios, 100 clips): se arman, se ven y no dan errores. Sin horas no aparece el recorrido; con muchas piezas la galería se recorta.
- El visor, con una foto HEIC real, en un navegador que no la lee.

**No probado todavía**
- Que **otra persona** con **otra IA** (Gemini, ChatGPT) siga `AGENTS.md` o `PROMPT-EXPRESS.md` y obtenga un buen `evento.json`. Es la prueba que más importa y falta.
- Fotos y videos de **Android**, cámaras o exportaciones de Google Fotos (fechas en otro formato). `inventario.py` los lee por metadatos, pero solo lo probamos con material de iPhone.
- **Windows y Linux** (las herramientas se escribieron en Mac; usan `ffmpeg` y Python 3).
- Pantallas de celular reales (solo emulamos el tamaño), Firefox, y el sonido del recorrido.

**Límites conocidos**
- Los videos HDR del iPhone pueden no verse fuera de Safari en el modo express. El modo completo los convierte solo.
- La calidad de los datos del show depende de lo que la IA encuentre en internet. El clima sale de un modelo, no de una estación: puede no registrar una lluvia fuerte.
- Solo español por ahora.

## Decisiones que quedan abiertas
- **Licencia** del proyecto: no se eligió ninguna.
- **Foto del artista en la portada**: la puede traer una persona de internet con crédito (`portada_externa`). Se usa para el álbum personal, no para vender. El ejemplo público no la usa.
- **Nombres de las personas** que aparecen: el álbum puede ocultarlos (`publicar_nombres: false`).

## Qué hay en la carpeta
`README.md` (uso) · `AGENTS.md` (instrucciones para la IA) · `CONTRATO.md` y `esquema/` (formato de datos) · `herramientas/` (inventario, validar, preparar, clima, armar, índice, exportar) · `plantilla/` · `visor.html` · `ejemplo/`.
