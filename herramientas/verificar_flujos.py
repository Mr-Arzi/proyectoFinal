#!/usr/bin/env python3
"""Recorre la matriz de flujos de docs/01-diagnostico.md (sección 10) contra un despliegue real.

Uso:
    python3 herramientas/verificar_flujos.py [--base URL] [--grupos N,C,L,O]

Solo usa la biblioteca estándar de Python 3. Cada flujo actúa como un navegador: pide la
página, lee el formulario de Faces (campos, jakarta.faces.ViewState y botón) y lo envía.
Compara lo observado con el resultado deducido del código de 2012 y escribe una tabla
Markdown con el estado de cada flujo: Coincide, Difiere o No alcanzable.

C-02 cambia de forma temporal la fecha de un artículo en la base, con psql como
usrtiendasw (la contraseña es la del script de 2012), y la restaura al terminar.
Requisitos: la aplicación desplegada en --base, la base tiendasw cargada según
docs/03-base-de-datos.md y psql en el PATH.

Termina con código 1 si algún flujo difiere del resultado esperado.
"""
import argparse
import html
import http.cookiejar
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from datetime import date
from html.parser import HTMLParser

# Idioma de un navegador en México: decide el formato del precio (f:convertNumber).
ACEPTA_IDIOMA = "es-MX,es;q=0.9"
CLAVES_SCRIPT = ["SW00001", "SW00002", "SW00003", "SW00004"]
# No hay h:messages en ninguna vista. Con PROJECT_STAGE=Development, Mojarra añade al final del
# body una lista con los mensajes no mostrados (también Mojarra 2.1.1 del original, con el id
# javax_faces_developmentstage_messages). Es lo único visible de un error de validación.
LISTA_DESARROLLO = re.compile(r'<ul id="jakarta_faces_developmentstage_messages"[^>]*>(.*?)</ul>', re.S)


# ---------------------------------------------------------------- lectura de páginas

class Pagina(HTMLParser):
    """Formularios, enlaces y textos con clase de una respuesta HTML de Faces."""

    def __init__(self, url, estado, cuerpo):
        super().__init__(convert_charrefs=True)
        self.url, self.estado, self.cuerpo = url, estado, cuerpo
        self.formularios, self.enlaces, self.textos_clase, self.imagenes = [], [], [], []
        self._form = None
        self._enlace = None
        self._span = None
        self.feed(cuerpo)
        self.texto = html.unescape(re.sub(r"<[^>]+>", " ", cuerpo))
        self.texto = re.sub(r"\s+", " ", self.texto)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "form":
            self._form = {"id": a.get("id"), "accion": a.get("action"), "campos": [], "botones": [], "enlaces": []}
            self.formularios.append(self._form)
        elif tag == "input" and self._form is not None:
            tipo = (a.get("type") or "text").lower()
            if tipo == "submit":
                self._form["botones"].append((a.get("name"), a.get("value", "")))
            else:
                self._form["campos"].append({"nombre": a.get("name"), "tipo": tipo, "valor": a.get("value", ""),
                                             "id": a.get("id"), "deshabilitado": "disabled" in a})
        elif tag == "textarea" and self._form is not None:
            self._form["campos"].append({"nombre": a.get("name"), "tipo": "textarea", "valor": "",
                                         "id": a.get("id"), "deshabilitado": "disabled" in a})
        elif tag == "a":
            self._enlace = {"href": a.get("href"), "onclick": a.get("onclick") or "", "texto": ""}
            self.enlaces.append(self._enlace)
            if self._form is not None and "cljs(" in self._enlace["onclick"]:
                self._form["enlaces"].append(self._enlace)
        elif tag == "span" and a.get("class"):
            self._span = {"clase": a["class"].strip(), "texto": "", "estilo": a.get("style", "")}
            self.textos_clase.append(self._span)
        elif tag == "img":
            self.imagenes.append(a.get("src", ""))

    def handle_endtag(self, tag):
        if tag == "form":
            self._form = None
        elif tag == "a":
            self._enlace = None
        elif tag == "span":
            self._span = None

    def handle_data(self, datos):
        if self._enlace is not None:
            self._enlace["texto"] += datos
        if self._span is not None:
            self._span["texto"] += datos

    # consultas de conveniencia
    def enlace(self, texto):
        for e in self.enlaces:
            if e["texto"].strip() == texto:
                return e
        return None

    def formulario_con_campo(self, sufijo):
        for f in self.formularios:
            if any((c["id"] or "").endswith(sufijo) for c in f["campos"]):
                return f
        return None

    def con_clase(self, clase):
        return [s["texto"].strip() for s in self.textos_clase if s["clase"] == clase]

    def botones(self, valor):
        return [b for f in self.formularios for b in f["botones"] if b[1] == valor]

    def mensajes_visibles(self):
        """Mensajes de la lista de Development (vacía si no aparece)."""
        m = LISTA_DESARROLLO.search(self.cuerpo)
        if not m:
            return []
        return [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", li))).strip()
                for li in re.findall(r"<li[^>]*>(.*?)</li>", m.group(1), re.S)]

    def estado_imagenes(self, navegador):
        """Pide cada imagen de la página como lo haría el navegador; devuelve {código: cantidad}."""
        cuenta = {}
        for src in sorted(set(self.imagenes)):
            codigo = navegador.estado_de(urllib.parse.urljoin(self.url, src))
            cuenta[codigo] = cuenta.get(codigo, 0) + 1
        return cuenta


class Navegador:
    """Una sesión HTTP con sus propias cookies, como una pestaña de navegador."""

    def __init__(self, base):
        self.base = base.rstrip("/")
        self.cookies = http.cookiejar.CookieJar()
        self.abridor = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.cookies))

    def _pedir(self, url, datos=None):
        if not url.startswith("http"):
            url = urllib.parse.urljoin(self.base + "/", url)
        cuerpo = urllib.parse.urlencode(datos).encode("utf-8") if datos is not None else None
        peticion = urllib.request.Request(url, data=cuerpo, headers={"Accept-Language": ACEPTA_IDIOMA})
        try:
            with self.abridor.open(peticion, timeout=30) as r:
                return Pagina(r.geturl(), r.status, r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            return Pagina(url, e.code, e.read().decode("utf-8", "replace"))

    def get(self, ruta):
        return self._pedir(ruta)

    def estado_de(self, url):
        try:
            with self.abridor.open(url, timeout=30) as r:
                return r.status
        except urllib.error.HTTPError as e:
            return e.code

    def enviar(self, pagina, formulario, valores=None, boton=None, enlace=None):
        """Envía un formulario de Faces como lo haría el navegador."""
        datos = {}
        for c in formulario["campos"]:
            if c["nombre"] and not c["deshabilitado"] and c["tipo"] not in ("checkbox",):
                datos[c["nombre"]] = c["valor"]
        for sufijo, valor in (valores or {}).items():
            nombre = next(c["nombre"] for c in formulario["campos"] if (c["id"] or "").endswith(sufijo))
            datos[nombre] = valor
        if boton is not None:
            datos[boton[0]] = boton[1]
        if enlace is not None:  # h:commandLink: mojarra.jsfcljs(form, {'id':'id'}, '')
            for k, v in re.findall(r"'([^']+)':'([^']*)'", enlace["onclick"]):
                datos[k] = v
        accion = formulario["accion"] or pagina.url
        return self._pedir(accion, datos)

    def sesion(self):
        return next((c.value for c in self.cookies if c.name == "JSESSIONID"), None)

    def entrar(self, usuario, contrasena):
        p = self.get("faces/login.xhtml")
        f = p.formulario_con_campo(":txtCve")
        return self.enviar(p, f, {":txtCve": usuario, ":txtPwd": contrasena}, boton=f["botones"][0])


# ---------------------------------------------------------------- utilidades

def psql(sql):
    """Ejecuta SQL en tiendasw como usrtiendasw (la cuenta de la aplicación)."""
    entorno = dict(os.environ, PGPASSWORD="usrtiendasw", PGCLIENTENCODING="UTF8")
    r = subprocess.run(["psql", "-X", "-At", "-h", "localhost", "-U", "usrtiendasw", "-d", "tiendasw",
                        "-v", "ON_ERROR_STOP=1", "-c", sql], capture_output=True, text=True, env=entorno)
    if r.returncode != 0:
        raise RuntimeError("psql: " + r.stderr.strip())
    return r.stdout.strip()


class Resultado:
    def __init__(self):
        self.diferencias, self.notas = [], []

    def exigir(self, condicion, descripcion):
        if not condicion:
            self.diferencias.append(descripcion)

    def nota(self, texto):
        self.notas.append(texto)


def sin_sesion(url):
    """Quita el ;jsessionid=... que el contenedor añade a las URL de la primera respuesta."""
    return re.sub(r";jsessionid=[^?#]*", "", url or "")


def revisar_imagenes(r, p, n):
    """D1: todas las imágenes de la página (vista y plantilla) deben servirse con 200."""
    servidas = p.estado_imagenes(n)
    r.exigir(set(servidas) == {200}, f"D1: imágenes de la página por código HTTP {servidas}")
    r.nota(f"imágenes {servidas}")


def es_login(p):
    return p.formulario_con_campo(":txtCve") is not None


def es_inicio(p):
    return "Bienvenido a SOFT W-LEARN" in p.texto


def menu(p):
    return [e["texto"].strip() for e in p.enlaces if e["texto"].strip() in
            ("Inicio", "Consultar catálogo", "Login", "Logout")]


def valores_login(p):
    f = p.formulario_con_campo(":txtCve")
    return {c["id"].split(":")[-1]: c["valor"] for c in f["campos"] if c["id"]}


# ---------------------------------------------------------------- flujos N, C, L y O

def n01(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("")
    r.exigir(p.estado == 200, f"estado {p.estado}")
    r.exigir(es_inicio(p), "no se dibuja index.xhtml")
    r.exigir("Contenido por omisión" not in p.texto, "plantilla sin cuerpo")
    r.exigir(menu(p) == ["Inicio", "Consultar catálogo", "Login"], f"menú {menu(p)}")
    r.nota(f"GET {p.url} → {p.estado}; se dibuja index (plantillaIndex); menú: {', '.join(menu(p))}")
    revisar_imagenes(r, p, n)
    q = n.get("faces/index.xhtml")
    r.exigir(es_inicio(q), "faces/index.xhtml no dibuja el inicio")
    r.nota("también bajo /faces/index.xhtml:")
    revisar_imagenes(r, q, n)
    return r


def n02(base):
    r, n = Resultado(), Navegador(base)
    e = n.get("").enlace("Consultar catálogo")
    p = n.get(e["href"])
    r.exigir(sin_sesion(e["href"]).endswith("/faces/consultarCatalogo.xhtml"), f"href {e['href']}")
    r.exigir(p.estado == 200 and "Catálogo" in p.texto, "no se dibuja el catálogo")
    r.nota(f"enlace GET {sin_sesion(e['href'])} → {p.estado}, catálogo con {len(p.con_clase('txtClave'))} "
           f"artículos (en la primera respuesta el enlace lleva ;jsessionid, porque la sesión es nueva)")
    return r


def n03(base):
    r, n = Resultado(), Navegador(base)
    e = n.get("").enlace("Login")
    p = n.get(e["href"])
    r.exigir(sin_sesion(e["href"]).endswith("/faces/login.xhtml"), f"href {e['href']}")
    r.exigir(p.estado == 200 and es_login(p), "no se dibuja el formulario de login")
    r.nota(f"enlace GET {sin_sesion(e['href'])} → {p.estado}, formulario con usuario y contraseña")
    revisar_imagenes(r, p, n)
    return r


def revisar_catalogo(r, p, n):
    claves = p.con_clase("txtClave")
    r.exigir(sorted(claves) == CLAVES_SCRIPT, f"claves {claves}")
    # Ruta que pide el navegador (resuelta contra la URL de la página), no el texto del atributo.
    rutas = [urllib.parse.urlsplit(urllib.parse.urljoin(p.url, sin_sesion(i))).path
             for i in p.imagenes if "imagenes/" in i]
    r.exigir(len(rutas) == 4 and all(x.endswith(f"/imagenes/{c}.jpg") for x, c in zip(rutas, claves)),
             f"imágenes {rutas}")
    revisar_imagenes(r, p, n)
    fila = dict(zip(claves, zip(p.con_clase("txtNombre"), p.con_clase("txtMarca"), p.con_clase("txtCategoria"),
                                p.con_clase("txtPrecio"), p.con_clase("txtExistencia"))))
    fechas = [t for t in p.con_clase("txtFecha") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t)]
    r.exigir(fila.get("SW00001", ("",))[0] == "Office 2010", "nombre de SW00001")
    r.exigir(fila.get("SW00001", ("", "", ""))[2] == "Ofimática", "acento de Ofimática")
    r.exigir(len(fechas) == 4, f"fechas {fechas}")
    r.exigir(len(p.con_clase("txtRequisitosHW")) == 4 and len(p.con_clase("txtDescripcion")) == 4,
             "requisitos o descripción")
    return claves, fila, fechas


def c01(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("faces/consultarCatalogo.xhtml")
    claves, fila, fechas = revisar_catalogo(r, p, n)
    botones = [b[1] for f in p.formularios for b in f["botones"]]
    r.exigir(botones == [], f"botones {botones}")
    r.exigir("aún no sale" not in p.texto, "leyenda de fecha futura")
    precios = {c: fila[c][3] for c in claves}
    r.nota(f"4 artículos en el orden {', '.join(claves)}; fechas {', '.join(fechas)}; precios {precios}"
           f" (formato de la región de la JVM; no cambia con Accept-Language); existencias "
           f"{[fila[c][4] for c in claves]}; sin botones")
    return r


def c02(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("faces/consultarCatalogo.xhtml")
    r.exigir("aún no sale" not in p.texto, "leyenda con los datos del script")
    original = psql("select fechasalida from articulo where clave = 'SW00004'")
    futura = date(date.today().year + 4, 7, 21).isoformat()
    try:
        psql(f"update articulo set fechasalida = '{futura}' where clave = 'SW00004'")
        q = n.get("faces/consultarCatalogo.xhtml")
        leyendas = [s for s in q.textos_clase if s["clase"] == "txtFecha" and "aún no sale" in s["texto"]]
        r.exigir(len(leyendas) == 1 and "color:red" in leyendas[0]["estilo"].replace(" ", ""),
                 f"leyendas {leyendas}")
        # La leyenda debe ir en la fila de SW00004: es el único artículo con fecha futura.
        posicion = q.cuerpo.find("aún no sale")
        anterior = max(q.cuerpo.rfind(f">{c}<", 0, posicion) for c in CLAVES_SCRIPT)
        r.exigir(q.cuerpo.rfind(">SW00004<", 0, posicion) == anterior, "la leyenda no está en SW00004")
    finally:
        psql(f"update articulo set fechasalida = '{original}' where clave = 'SW00004'")
    r.exigir(psql("select fechasalida from articulo where clave = 'SW00004'") == original, "fecha no restaurada")
    r.nota(f"sin leyenda con los datos del script; con SW00004 en {futura} (cambio temporal en la base, ya "
           f"restaurado a {original}) aparece en rojo \"* El producto aún no sale a la venta\" solo en SW00004")
    return r


def c03(base):
    r, n = Resultado(), Navegador(base)
    n.entrar("admin", "123456")
    p = n.get("faces/consultarCatalogo.xhtml")
    revisar_catalogo(r, p, n)
    cuenta = {v: len(p.botones(v)) for v in ("Modificar", "Eliminar", "Agregar", "Enviar")}
    r.exigir(cuenta == {"Modificar": 4, "Eliminar": 4, "Agregar": 1, "Enviar": 0}, f"botones {cuenta}")
    r.nota(f"sesión de admin: mismos 4 artículos con botones {cuenta}")
    return r


def c04(base):
    r = Resultado()
    r.nota("no alcanzable con los datos del script: ningún cliente puede iniciar sesión (ver L-03 y F8)")
    r.estado = "No alcanzable"
    return r


def login_fallido(base, usuario, contrasena, esperado_cve, mensajes=()):
    """mensajes: fragmentos que debe tener, en orden, cada mensaje de la lista de Development."""
    r, n = Resultado(), Navegador(base)
    p = n.entrar(usuario, contrasena)
    r.exigir(p.estado == 200, f"estado {p.estado}")
    r.exigir(es_login(p), "no se queda en login")
    r.exigir(not es_inicio(p), "navega al inicio")
    valores = valores_login(p) if es_login(p) else {}
    r.exigir(valores.get("txtCve") == esperado_cve, f"usuario mostrado {valores.get('txtCve')!r}")
    r.exigir(valores.get("txtPwd") == "", "la contraseña no queda vacía")
    vistos = p.mensajes_visibles()
    r.exigir(len(vistos) == len(mensajes) and all(f in m for f, m in zip(mensajes, vistos)),
             f"mensajes de Development {vistos}")
    r.exigir("Login" in menu(p) and "Logout" not in menu(p), f"menú {menu(p)}")
    visibles = ("lista \"Unhandled Messages\" de Development: " + " / ".join(vistos)) if vistos \
        else "sin mensaje visible"
    r.nota(f"POST {usuario!r}/{contrasena!r} → {p.estado}, sigue en login con usuario {valores.get('txtCve')!r}, "
           f"contraseña vacía, {visibles}; sin sesión iniciada")
    return r


def l01(base):
    r, n = Resultado(), Navegador(base)
    p = n.entrar("admin", "123456")
    r.exigir(es_inicio(p), "no se dibuja index")
    r.exigir(sin_sesion(p.url).endswith("/faces/login.xhtml"), f"URL {p.url} (se esperaba forward)")
    r.exigir("Logout" in menu(p) and "Login" not in menu(p), f"menú {menu(p)}")
    r.exigir("Bienvenido admin" in p.texto, "falta 'Bienvenido admin'")
    r.nota(f"POST admin/123456 → {p.estado}, se dibuja index con la URL {sin_sesion(p.url).split('/proyectoUII')[1]} "
           f"(forward); menú {', '.join(menu(p))} y \"Bienvenido admin\"")
    revisar_imagenes(r, p, n)
    return r


# El resultado "failure" no tiene vista. En Development, Mojarra (también la 2.1.1 del original,
# NavigationHandlerImpl) añade un mensaje de navegación sin coincidencia; su texto en español trae
# {1} y {2} sin sustituir por un error de comillas del propio Messages_es.properties.
SIN_NAVEGACION = ("No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml'",)


def l02(base):
    return login_fallido(base, "admin", "654321", "admin", SIN_NAVEGACION)


def l03(base):
    return login_fallido(base, "opp026", "123456", "opp026", SIN_NAVEGACION)


def l04(base):
    return login_fallido(base, "nadie1", "123456", "nadie1", SIN_NAVEGACION)


def l05(base):
    # required falla en los dos campos; los validadores no se ejecutan con el valor vacío.
    return login_fallido(base, "", "", "", (":txtCve: Error de validación", ":txtPwd: Error de validación"))


def l06(base):
    # Fallan f:validateLength (mínimo 3) y ValidarUsuarioNombre.
    return login_fallido(base, "ad", "123456", "ad", (":txtCve: Error de validación", "nombre incorrecto"))


def l07(base):
    # Solo falla ValidarUsuarioNombre: el apóstrofo no llega al SQL.
    return login_fallido(base, "adm'in", "123456", "adm'in", ("nombre incorrecto",))


def l08(base):
    # Fallan f:validateLength (6 a 12) y ValidarUsuarioPsswd.
    r1 = login_fallido(base, "admin", "12345", "admin", (":txtPwd: Error de validación", "contraseña incorrecta"))
    r2 = login_fallido(base, "admin", "1234567890123", "admin",
                       (":txtPwd: Error de validación", "contraseña incorrecta"))
    r1.diferencias += r2.diferencias
    r1.notas += r2.notas
    return r1


def l10(base):
    r, n = Resultado(), Navegador(base)
    n.entrar("admin", "123456")
    p = n.get("faces/login.xhtml")
    r.exigir("El usuario ya se identificó como admin" in p.texto, "falta el texto de usuario identificado")
    r.exigir(not es_login(p), "se dibuja el formulario")
    r.nota("GET login con sesión de admin → \"El usuario ya se identificó como admin\", sin campos")
    return r


def o01(base):
    r, n = Resultado(), Navegador(base)
    p = n.entrar("admin", "123456")
    sesion_antes = n.sesion()
    f = next(f for f in p.formularios if f["enlaces"])
    enlace = next(e for e in f["enlaces"] if e["texto"].strip() == "Logout")
    q = n.enviar(p, f, enlace=enlace)
    r.exigir(es_inicio(q), "no se dibuja index")
    r.exigir(menu(q) == ["Inicio", "Consultar catálogo", "Login"], f"menú {menu(q)}")
    r.exigir(n.sesion() not in (None, sesion_antes), "no cambia la sesión")
    s = n.get("faces/login.xhtml")
    r.exigir(es_login(s), "la sesión anterior sigue identificada")
    r.exigir("Bienvenido admin" not in q.texto, "D2: la página dibujada tras el logout sigue diciendo 'Bienvenido admin'")
    r.nota(f"clic en Logout (commandLink) → {q.estado}, se dibuja index con menú {', '.join(menu(q))}"
           f"{' y Bienvenido admin' if 'Bienvenido admin' in q.texto else ''}; JSESSIONID nuevo; la petición "
           f"siguiente ya no tiene sesión iniciada (login vuelve a pedir usuario y contraseña)")
    return r


FLUJOS = {
    "N-01": n01, "N-02": n02, "N-03": n03,
    "C-01": c01, "C-02": c02, "C-03": c03, "C-04": c04,
    "L-01": l01, "L-02": l02, "L-03": l03, "L-04": l04, "L-05": l05, "L-06": l06, "L-07": l07, "L-08": l08,
    "L-10": l10,
    "O-01": o01,
}


def main():
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--base", default="http://localhost:8080/proyectoUII")
    a.add_argument("--grupos", default="N,C,L,O", help="letras de los flujos a ejecutar, separadas por comas")
    args = a.parse_args()
    grupos = {g.strip() for g in args.grupos.split(",")}
    difieren = 0
    print(f"Base: {args.base} | Accept-Language: {ACEPTA_IDIOMA} | fecha: {date.today().isoformat()}\n")
    print("| ID | Estado | Resultado observado |\n|---|---|---|")
    for ident, flujo in FLUJOS.items():
        if ident[0] not in grupos:
            continue
        try:
            r = flujo(args.base)
            estado = getattr(r, "estado", None) or ("Difiere" if r.diferencias else "Coincide")
            texto = "; ".join(r.notas)
            if r.diferencias:
                texto += " — DIFERENCIAS: " + "; ".join(r.diferencias)
        except Exception as e:  # un fallo del propio flujo también es una diferencia
            estado, texto = "Difiere", f"excepción en el script: {e!r}"
        difieren += estado == "Difiere"
        print(f"| {ident} | {estado} | {texto.replace('|', '/')} |")
    sys.exit(1 if difieren else 0)


if __name__ == "__main__":
    main()
