# Pantallas de sesiones · Cines Embajadores

## Qué hay en la carpeta

| Archivo | Para qué sirve |
|---|---|
| `pantalla.html` | La pantalla 16:9 que se abre en el navegador de cada pantalla. |
| `cartelera.js` | Los datos del día. **Lo genera el script; no hay que tocarlo.** |
| `actualizar_cartelera.py` | Lee cinesembajadores.es/madrid y regenera `cartelera.js` y los carteles. |
| `carteles/` | Los carteles de la cartelera del día (los que dejan de usarse se borran solos). |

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

## Actualización automática (GitHub Actions)

En GitHub, la Action `.github/workflows/actualizar-cartelera.yml` ejecuta el script **cada hora** y sube a este repositorio la cartelera y los carteles nuevos. Solo hace commit si algo ha cambiado.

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
