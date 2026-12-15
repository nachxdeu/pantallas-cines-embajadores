# Pantallas de sesiones · Cines Embajadores

## Qué hay en la carpeta

| Archivo | Para qué sirve |
|---|---|
| `pantalla.html` | La pantalla 16:9 que se abre en el navegador de cada pantalla. |
| `cartelera.js` | Los datos del día. **Lo genera el script; no hay que tocarlo.** |
| `actualizar_cartelera.py` | Lee cinesembajadores.es/madrid y regenera `cartelera.js` y los carteles. |
| `carteles/` | Los carteles descargados (los que no se usan se borran a los 14 días). |

Todo tiene que estar en la misma carpeta.

## Abrir la pantalla

Abre `pantalla.html` en el navegador a pantalla completa (modo quiosco):

- Solo Glorieta: `pantalla.html?cine=glorieta`
- Solo Río: `pantalla.html?cine=rio`
- Los dos cines: `pantalla.html`

Ejemplo en Chrome con modo quiosco:

```
chrome --kiosk "file:///ruta/a/la/carpeta/pantalla.html?cine=rio"
```

La pantalla se recarga sola cada 15 minutos, así que ve los datos nuevos sin hacer nada.

## Actualizar la cartelera a mano

```
python3 actualizar_cartelera.py
```

Necesita Python 3, sin instalar nada más. Si la web no responde, deja la cartelera que había.

## Que se actualice solo (cada hora)

Conviene ejecutarlo cada hora y no solo una vez al día. Así cambia de día pasada la medianoche y recoge los cambios de última hora que se hagan en la web.

**Mac o Linux / Raspberry Pi (cron).** Ejecuta `crontab -e` y añade esta línea, cambiando la ruta:

```
5 * * * * /usr/bin/python3 /ruta/a/la/carpeta/actualizar_cartelera.py >> /ruta/a/la/carpeta/actualizar.log 2>&1
```

**Windows (Programador de tareas).** Crea una tarea básica que se repita cada hora:

- Programa: `python`
- Argumentos: `"C:\ruta\a\la\carpeta\actualizar_cartelera.py"`

## Si algo falla

- Mira `actualizar.log`.
- Si pone que "la web ha cambiado de formato", es que han rediseñado cinesembajadores.es y hay que adaptar el script.
