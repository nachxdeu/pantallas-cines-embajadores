# Pantallas de sesiones · Cines Embajadores

## Qué hay en la carpeta

| Archivo | Para qué sirve |
|---|---|
| `pantalla.html` | Pantalla **vertical** (9:16, 1080×1920) con las sesiones de **hoy**. |
| `semana.html` | Pantalla 16:9 con las sesiones de **toda la semana** (hoy y los 6 días siguientes). |
| `cartelera.js` | Las sesiones de la semana. **Lo genera el script; no hay que tocarlo.** |
| `actualizar_cartelera.py` | Lee cinesembajadores.es/madrid y regenera `cartelera.js` y los carteles. |
| `carteles/` | Los carteles de las películas de la semana (los que dejan de usarse se borran solos). |
| `certificados/` | Certificado intermedio que necesita el script para conectarse a la web del cine. |

Todo tiene que estar en la misma carpeta.

## Verlas en internet (lo más fácil)

Las pantallas están publicadas con GitHub Pages y se recargan automáticamente cada 15 minutos. En el ordenador del cine solo hay que abrir el enlace y ponerlo a pantalla completa (F11):

- Menú con todos los enlaces: https://nachxdeu.github.io/pantallas-cines-embajadores/
- Hoy: https://nachxdeu.github.io/pantallas-cines-embajadores/pantalla.html
- Semana: https://nachxdeu.github.io/pantallas-cines-embajadores/semana.html

## Abrir las pantallas

Abre la pantalla en el navegador a pantalla completa (modo quiosco). Hay dos:

- **Hoy:** `pantalla.html`, para una pantalla **en vertical**. Muestra las sesiones de hoy, marca en dorado la próxima y quita las que ya han pasado.
- **Semana:** `semana.html`, para una pantalla **en horizontal**. Muestra una tabla de películas × días que va pasando de página cada 15 segundos.

Las dos aceptan los mismos parámetros:

- Solo Glorieta: `?cine=glorieta`
- Solo Río: `?cine=rio`
- Los dos cines: sin parámetro
- Para probar: `&fecha=2026-12-19&hora=18:00` simula un día y una hora.

Ejemplo en Chrome con modo quiosco:

```
chrome --kiosk "file:///ruta/a/la/carpeta/semana.html?cine=rio"
```

La pantalla se recarga sola cada 15 minutos, así que ve los datos nuevos sin hacer nada.

## Actualizar la cartelera a mano

```
python3 actualizar_cartelera.py
```

Necesita Python 3, sin instalar nada más. Si la web no responde, deja la cartelera que había.

## Actualización automática (GitHub Actions)

En GitHub, la Action `.github/workflows/actualizar-cartelera.yml` ejecuta el script **cada 15 minutos** (minutos 07, 22, 37 y 52, sujetos a retrasos de GitHub) y sube a este repositorio la cartelera y los carteles nuevos. Solo hace commit si algo ha cambiado.

- **Ver cómo va:** pestaña **Actions** → "Actualizar cartelera".
- **Lanzarla a mano:** botón **Run workflow**.
- **Aviso:** GitHub puede retrasar unos minutos las ejecuciones programadas.

### Llevar la cartelera a las pantallas

El ordenador de cada pantalla necesita una copia del repositorio que se actualice sola.

**Mac o Linux / Raspberry Pi.** Clónalo una vez:

```
git clone https://github.com/nachxdeu/pantallas-cines-embajadores.git
```

Luego ejecuta `crontab -e` y añade:

```
15 * * * * cd /ruta/a/pantallas-cines-embajadores && git pull -q
```

**Windows.** Crea en el Programador de tareas una tarea que se repita cada hora:

- Programa: `git`
- Argumentos: `pull -q`
- Iniciar en: la carpeta del repositorio

Como el repositorio es privado, ese ordenador necesita acceso de lectura. Con `gh auth login` basta, o también con una *deploy key* de solo lectura.

### Sin GitHub (opcional)

También puedes ejecutar el script directamente en el ordenador de la pantalla con cron:

```
5 * * * * /usr/bin/python3 /ruta/a/la/carpeta/actualizar_cartelera.py >> /ruta/a/la/carpeta/actualizar.log 2>&1
```

## Si algo falla

- Mira la pestaña **Actions** de GitHub, o `actualizar.log` si lo ejecutas en local.
- Si pone que "la web ha cambiado de formato", es que han rediseñado cinesembajadores.es y hay que adaptar el script.
