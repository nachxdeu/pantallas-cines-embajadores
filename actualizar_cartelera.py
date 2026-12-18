#!/usr/bin/env python3
"""
Actualiza la cartelera de las pantallas de Cines Embajadores (Madrid).

Lee https://cinesembajadores.es/madrid/, se queda con las sesiones de la
semana (hoy y los 6 días siguientes), descarga los carteles que falten, borra los que ya no se usan y escribe
cartelera.js junto a pantalla.html (solo si algo ha cambiado).

Uso:
    python3 actualizar_cartelera.py                    # semana desde hoy
    python3 actualizar_cartelera.py --dia 2026-12-16   # semana desde otro día

Solo usa la biblioteca estándar de Python 3 (no hay que instalar nada).
Si la web no responde o no se puede leer, NO toca la cartelera que ya había.
"""
import argparse
import datetime as dt
import html
import json
import os
import re
import ssl
import sys
import tempfile
import time
import urllib.request

URL = "https://cinesembajadores.es/madrid/"
CARPETA = os.path.dirname(os.path.abspath(__file__))
CARTELES = os.path.join(CARPETA, "carteles")
SALIDA = os.path.join(CARPETA, "cartelera.js")
UA = {"User-Agent": "Mozilla/5.0 (pantallas-cartelera)"}

# La web del cine no envía su certificado intermedio (Sectigo DV R36). Los Mac lo
# completan solos, pero Linux (y GitHub Actions) no; por eso lo llevamos aquí.
# La verificación SSL sigue activa: solo se añade ese intermedio público.
SSL_CTX = ssl.create_default_context()
_INTERMEDIO = os.path.join(CARPETA, "certificados", "sectigo-dv-r36.pem")
if os.path.exists(_INTERMEDIO):
    SSL_CTX.load_verify_locations(cafile=_INTERMEDIO)


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def descargar(url, intentos=3):
    for i in range(intentos):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            if i == intentos - 1:
                raise
            log(f"Reintentando {url} ({e})")
            time.sleep(5 * (i + 1))


def atributos(tag):
    """Devuelve los atributos data-* de una etiqueta como diccionario."""
    return {k: html.unescape(v) for k, v in re.findall(r'data-([a-z]+)="([^"]*)"', tag)}


def limpiar_titulo(t):
    t = html.unescape(t).strip()
    t = re.sub(r"\s*\((VOSE|DOBLADA AL ESPA[ÑN]OL|V\.?O\.?S\.?E\.?)\)\s*$", "", t, flags=re.I)
    return t


def nombre_cartel(url):
    base = url.split("?")[0].rsplit("/", 1)[-1]
    nombre, _, ext = base.rpartition(".")
    nombre = re.sub(r"[^a-z0-9]+", "-", nombre.lower()).strip("-") or "cartel"
    return f"{nombre}.{ext.lower() or 'jpg'}"


DIAS = 7  # hoy + 6 días

# Películas que NO deben salir en las pantallas (se compara sin mayúsculas, al inicio del título).
EXCLUIR = [
    "cortos tai",
]


def fecha_de(dd_mm, hoy):
    """Convierte "02/01" en fecha, deduciendo el año (la web no lo pone)."""
    try:
        d, m = (int(x) for x in dd_mm.split("/"))
        f = dt.date(hoy.year, m, d)
    except ValueError:
        return None
    if f < hoy - dt.timedelta(days=180):   # p. ej. en diciembre, "02/01" es enero del año que viene
        f = f.replace(year=hoy.year + 1)
    return f


def leer_cartelera(pagina, hoy):
    fin = hoy + dt.timedelta(days=DIAS - 1)
    peliculas = []
    for bloque in re.split(r'<li class="movie"', pagina)[1:]:
        m = re.search(r"<h2>\s*<a[^>]*>([^<]*)</a>", bloque)
        if not m:
            continue
        titulo_web = html.unescape(m.group(1)).strip()
        if any(titulo_web.lower().startswith(x) for x in EXCLUIR):
            continue

        sesiones, vistas = [], set()
        for fila in re.finditer(r"<p\s[^>]*data-hora=[^>]*>", bloque, flags=re.S):
            tag = fila.group()
            a = atributos(tag)
            fecha = fecha_de(a.get("dia", ""), hoy)
            if not fecha or not (hoy <= fecha <= fin) or not a.get("hora"):
                continue
            recinto = a.get("recinto", "")
            cine = "rio" if ("Río" in recinto or "Rio" in recinto or a.get("sala", "").upper().startswith("RIO")) else "glorieta"
            ses = {"fecha": fecha.isoformat(), "hora": a["hora"], "sala": a.get("sala", ""), "cine": cine}
            clave = (ses["fecha"], ses["hora"], ses["sala"])
            if clave not in vistas:
                vistas.add(clave)
                enlace = re.match(r'\s*<a\b[^>]*href="https://www\.reservaentradas\.com/entrada/madrid/(cineembajadores(?:rio)?)/[^/"]+/(\d+)/?"', bloque[fila.end():])
                if enlace:
                    ses["_venta"] = enlace.groups()
                sesiones.append(ses)
        if not sesiones:
            continue

        poster = re.search(r'<div class="poster">.*?<img[^>]*\ssrc="([^"]+)"', bloque, flags=re.S)
        dur = re.search(r"(\d+)\s*min\.", bloque)
        dob = re.search(r'class="doblaje">([^<]*)<', bloque)
        edad = re.search(r'class="ages"[^>]*>\s*<img[^>]*src="[^"]*/([a-z0-9]+)\.png"', bloque)

        es_vose = "VOSE" in titulo_web.upper() or (dob and "O.S" in dob.group(1).upper())
        edad_txt = ""
        if edad:
            e = edad.group(1).lower()
            edad_txt = "tp" if e == "tp" else re.sub(r"\D", "", e)

        sesiones.sort(key=lambda s: (s["fecha"], s["hora"]))
        peliculas.append({
            "titulo": limpiar_titulo(titulo_web),
            "version": "VOSE" if es_vose else "Castellano",
            "duracion": int(dur.group(1)) if dur else None,
            "edad": edad_txt,
            "poster_url": html.unescape(poster.group(1)) if poster else "",
            "sesiones": sesiones,
        })
    return peliculas



def aviso_venta(mapa, ses):
    fecha = dt.date.fromisoformat(ses["fecha"]).strftime("%d/%m/%Y")
    if not re.search(re.escape(fecha) + r"</b>.{0,180}?>" + re.escape(ses["hora"]) + r"</b>", mapa, re.S):
        return None
    # Solo plazas del plano de esta sesión, nunca los iconos de la leyenda.
    plazas = {}
    for tag, clase in re.findall(r'(<a\b[^>]*\bdata-fila="[^"]+"[^>]*>)\s*<g\b[^>]*class="([^"]+)"', mapa):
        a = atributos(tag)
        if not a.get("id") or a.get("sala") != ses["sala"]:
            return None
        tipo = set(clase.split()) & {"butaca1", "butaca2", "butaca-minusvalidos", "butaca-bloqueada"}
        if len(tipo) != 1 or a["id"] in plazas:
            return None
        plazas[a["id"]] = tipo.pop()
    if len(plazas) != mapa.count('data-fila="'):
        return None
    libres = sum(t in ("butaca1", "butaca-minusvalidos") for t in plazas.values())
    # Una sala sin mapa o con plazas bloqueadas no confirma un lleno.
    if plazas and all(t == "butaca2" for t in plazas.values()):
        return "agotadaHasta"
    if 0 < 4 * libres <= len(plazas):
        return "ultimasHasta"
    return None


def consultar_disponibilidad(peliculas):
    ahora = dt.datetime.now()
    limite = time.monotonic() + 300
    anteriores = datos_actuales() or {}
    def clave(s):
        return (s["fecha"], s["hora"], s["sala"])
    conocidas = {clave(s): (s.get("ultimasHasta") or s.get("agotadaHasta")) for p in anteriores.get("peliculas", []) for s in p["sesiones"]}
    turno = ahora.minute // 15
    pendientes = []
    for p in peliculas:
        for s in p["sesiones"]:
            venta = s.pop("_venta", None)
            inicio = dt.datetime.fromisoformat(s["fecha"] + "T" + s["hora"])
            if venta and inicio > ahora:
                if (inicio.date() == ahora.date() or conocidas.get(clave(s))
                        or clave(s) not in conocidas or int(venta[1]) % 4 == turno):
                    pendientes.append((inicio, venta, s))
    errores = 0
    for inicio, (cine, codigo), ses in sorted(pendientes, key=lambda x: x[0]):
        if time.monotonic() > limite or errores >= 4:
            log("Disponibilidad parcial. Se mantienen los horarios sin avisos no verificados.")
            break
        url = f"https://www.reservaentradas.com/entrada/sessionone/buy/{cine}/tickets/{codigo}"
        try:
            mapa = descargar(url, intentos=1).decode("utf-8", errors="replace")
            aviso = aviso_venta(mapa, ses)
            if aviso:
                # Mantener la lectura hasta el inicio, salvo que la siguiente
                # consulta la sustituya antes. Cada ejecución reconstruye las sesiones.
                ses[aviso] = int(inicio.timestamp())
                ses["ventaComprobada"] = int(time.time())
            errores = 0
        except Exception as exc:
            log(f"Aviso: no se pudo consultar la disponibilidad de {codigo}: {exc}")
            errores += 1
            if getattr(exc, "code", None) in (403, 429):
                break
        time.sleep(0.7)

def bajar_carteles(peliculas):
    os.makedirs(CARTELES, exist_ok=True)
    usados = set()
    for p in peliculas:
        url = p.pop("poster_url")
        p["cartel"] = ""
        if not url:
            continue
        nombre = nombre_cartel(url)
        ruta = os.path.join(CARTELES, nombre)
        if not os.path.exists(ruta):
            try:
                datos = descargar(url)
                with open(ruta, "wb") as f:
                    f.write(datos)
                log(f"Cartel descargado: {nombre}")
            except Exception as e:  # noqa: BLE001
                log(f"AVISO: no se pudo bajar el cartel de «{p['titulo']}»: {e}")
                continue
        p["cartel"] = f"carteles/{nombre}"
        usados.add(nombre)
    return usados


def borrar_carteles_sin_usar(usados):
    """Borra los carteles que no salen en la cartelera generada."""
    for f in os.listdir(CARTELES):
        ruta = os.path.join(CARTELES, f)
        if f not in usados and os.path.isfile(ruta):
            os.remove(ruta)
            log(f"Cartel borrado (ya no se usa): {f}")


def datos_actuales():
    """Lee cartelera.js tal como está ahora, o None si no existe o no se entiende."""
    try:
        with open(SALIDA, encoding="utf-8") as f:
            m = re.search(r"window\.CARTELERA = (.*);\s*$", f.read(), flags=re.S)
        return json.loads(m.group(1)) if m else None
    except (OSError, ValueError):
        return None


def escribir(dia, peliculas):
    """Escribe cartelera.js. Devuelve False si no había nada nuevo (no toca el archivo)."""
    anterior = datos_actuales()
    if anterior and anterior.get("fecha") == dia.isoformat() and anterior.get("peliculas") == peliculas:
        return False
    datos = {
        "fecha": dia.isoformat(),                                   # primer día de la semana
        "hasta": (dia + dt.timedelta(days=DIAS - 1)).isoformat(),   # último día
        "actualizado": dt.datetime.now().isoformat(timespec="minutes"),
        "peliculas": peliculas,
    }
    js = ("// Generado automáticamente por actualizar_cartelera.py. No editar a mano.\n"
          "window.CARTELERA = " + json.dumps(datos, ensure_ascii=False, indent=1) + ";\n")
    fd, tmp = tempfile.mkstemp(dir=CARPETA, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(js)
    os.replace(tmp, SALIDA)  # cambio atómico: la pantalla nunca lee un archivo a medias
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dia", help="Primer día de la semana (AAAA-MM-DD). Por defecto, hoy.")
    args = ap.parse_args()
    dia = dt.date.fromisoformat(args.dia) if args.dia else dt.date.today()

    try:
        pagina = descargar(URL).decode("utf-8", errors="replace")
    except Exception as e:  # noqa: BLE001
        log(f"ERROR: no se pudo leer {URL}: {e}. Se mantiene la cartelera anterior.")
        return 1

    peliculas = leer_cartelera(pagina, dia)
    if not peliculas:
        if '<li class="movie"' not in pagina:
            log("ERROR: la web ha cambiado de formato y no se encuentran películas. "
                "Se mantiene la cartelera anterior.")
            return 2
        log(f"Aviso: no hay sesiones del {dia:%d/%m} en adelante.")

    consultar_disponibilidad(peliculas)
    usados = bajar_carteles(peliculas)
    borrar_carteles_sin_usar(usados)
    n = sum(len(p["sesiones"]) for p in peliculas)
    hoy_n = sum(1 for p in peliculas for x in p["sesiones"] if x["fecha"] == dia.isoformat())
    resumen = f"{len(peliculas)} películas, {n} sesiones en la semana ({hoy_n} hoy)"
    if escribir(dia, peliculas):
        log(f"Cartelera desde el {dia:%d/%m/%Y} actualizada: {resumen}.")
    else:
        log(f"Sin cambios en la cartelera desde el {dia:%d/%m/%Y}: {resumen}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
