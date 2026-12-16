#!/usr/bin/env python3
"""Recorre la matriz de flujos de docs/01-diagnostico.md (sección 10) contra un despliegue real.

Uso:
    python3 herramientas/verificar_flujos.py [--base URL] [--grupos N,C,L,O,E,A,F] [--registro server.log]
    python3 herramientas/verificar_flujos.py --base-caida [--registro server.log]   (C-05 y L-09)

Solo usa la biblioteca estándar de Python 3. Cada flujo actúa como un navegador: pide la
página, lee el formulario de Faces (campos, jakarta.faces.ViewState y botón) y lo envía.
Compara lo observado con el resultado deducido del código de 2012 y escribe una tabla
Markdown con el estado de cada flujo: Coincide, Difiere o No alcanzable.

C-02 cambia de forma temporal la fecha de un artículo en la base, con psql como
usrtiendasw (la contraseña es la del script de 2012), y la restaura al terminar. Los flujos E
dan de alta, cambian y dan de baja artículos a través de la aplicación: antes se guarda una
copia de la tabla articulo (\\copy de psql) y al terminar se restaura y se comprueba que quede idéntica.
Requisitos: la aplicación desplegada en --base, la base tiendasw cargada según
docs/03-base-de-datos.md (sin cambios) y psql en el PATH. Con --registro, además se comprueban
las trazas que la aplicación deja en el server.log de GlassFish.

C-05 y L-09 necesitan la base detenida: se ejecutan aparte con --base-caida, que primero
comprueba que PostgreSQL no responde.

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
        self._textarea = None
        self.tipo = None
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
            self._textarea = {"nombre": a.get("name"), "tipo": "textarea", "valor": "",
                              "id": a.get("id"), "deshabilitado": "disabled" in a}
            self._form["campos"].append(self._textarea)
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
        elif tag == "textarea" and self._textarea is not None:
            # Como el navegador: se descarta un salto de línea justo después de <textarea>.
            valor = self._textarea["valor"]
            self._textarea["valor"] = valor[2:] if valor.startswith("\r\n") else \
                valor[1:] if valor.startswith("\n") else valor
            self._textarea = None

    def handle_data(self, datos):
        if self._textarea is not None:
            self._textarea["valor"] += datos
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
                p = Pagina(r.geturl(), r.status, r.read().decode("utf-8", "replace"))
                p.tipo = r.headers.get("Content-Type")
        except urllib.error.HTTPError as e:
            p = Pagina(url, e.code, e.read().decode("utf-8", "replace"))
            p.tipo = e.headers.get("Content-Type")
        return p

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
        for c in formulario["campos"]:  # el navegador envía los textarea con CRLF
            if c["tipo"] == "textarea" and c["nombre"] in datos:
                datos[c["nombre"]] = re.sub(r"\r\n|\r|\n", "\r\n", datos[c["nombre"]])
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

def psql(*ordenes, transaccion=False, exigir=True):
    """Ejecuta SQL u órdenes de psql en tiendasw como usrtiendasw (la cuenta de la aplicación)."""
    entorno = dict(os.environ, PGPASSWORD="usrtiendasw", PGCLIENTENCODING="UTF8")
    linea = ["psql", "-X", "-At", "-h", "localhost", "-U", "usrtiendasw", "-d", "tiendasw", "-v", "ON_ERROR_STOP=1"]
    if transaccion:
        linea.append("-1")
    for o in ordenes:
        linea += ["-c", o]
    r = subprocess.run(linea, capture_output=True, text=True, env=entorno)
    if exigir and r.returncode != 0:
        raise RuntimeError("psql: " + r.stderr.strip())
    return r.stdout.strip() if r.returncode == 0 else None


class Registro:
    """Líneas nuevas del server.log de GlassFish (opcional, con --registro)."""
    ruta = None

    def __init__(self):
        self.inicio = os.path.getsize(self.ruta) if self.ruta else None

    def nuevo(self):
        if self.ruta is None:
            return None
        with open(self.ruta, "rb") as f:
            f.seek(self.inicio)
            return f.read().decode("utf-8", "replace")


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
    # Desde la v2.1 el formulario público de filtro tiene el botón "Filtrar"; los botones de la
    # tabla (formulario "articulos") siguen sin aparecer sin sesión.
    botones = [b[1] for f in p.formularios if f["id"] == "articulos" for b in f["botones"]]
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


# ---------------------------------------------------------------- flujos E (edición, administrador)

# Mensaje de Development cuando almacena() devuelve "error" o "failure", que no tienen vista.
SIN_NAVEGACION_EDICION = "No se puede encontrar el caso de navegación coincidente del ID de vista '/articuloEdicion.xhtml'"
NUEVO = {"txtClave": "PRU0001", "txtNombre": "Prueba E-02 ñ", "txtMarca": "Marca", "txtCategoria": "Educativo",
         "txtPrecio": "99.5", "txtExistencia": "3", "txtFecha": "2012-05-20", "txtRequisitosHW": "HW 1\nHW 2",
         "txtRequisitosSW": "SW", "txtDescripcion": "Descripción con acentos: áéíóú"}


def admin(base):
    n = Navegador(base)
    n.entrar("admin", "123456")
    return n


def catalogo(n):
    p = n.get("faces/consultarCatalogo.xhtml")
    return p, next(f for f in p.formularios if f["id"] == "articulos")


def abrir_edicion(n, etiqueta, clave=None):
    """Pulsa "Agregar", o "Modificar"/"Eliminar" en la fila del artículo indicado."""
    p, f = catalogo(n)
    botones = [b for b in f["botones"] if b[1] == etiqueta]
    boton = botones[p.con_clase("txtClave").index(clave)] if clave else botones[0]
    return n.enviar(p, f, boton=boton)


def campos(p):
    f = p.formulario_con_campo(":txtClave")
    return {c["id"].split(":")[-1]: c for c in f["campos"] if c["id"]} if f else {}


def guardar(n, p, valores):
    f = p.formulario_con_campo(":txtClave")
    return n.enviar(p, f, {":" + k: v for k, v in valores.items()}, boton=f["botones"][0])


def titulo(p):
    """Texto "${oEdicion.ope} artículo" del <p> de articuloEdicion.xhtml:12 (None si no está)."""
    m = re.search(r"<p>([^<]*) artículo</p>", html.unescape(p.cuerpo))
    return m.group(1) + " artículo" if m else None


def es_catalogo(p):
    return "Sólo los clientes registrados pueden comprar." in p.texto


def bd(sql):
    return psql(sql)


def fila(clave):
    """Huella de la fila completa (para comprobar que no cambió)."""
    return bd(f"select md5(a::text) from articulo a where clave = '{clave}'")


def se_queda_con_mensaje(r, q, etiqueta_ope, fragmento):
    r.exigir(not es_catalogo(q) and titulo(q) == etiqueta_ope, f"no se queda en el formulario ({titulo(q)})")
    vistos = q.mensajes_visibles()
    r.exigir(len(vistos) == 1 and fragmento in vistos[0], f"mensajes de Development {vistos}")
    return vistos


def e01(base):
    r, n = Resultado(), admin(base)
    reg = Registro()
    p = abrir_edicion(n, "Agregar")
    c = campos(p)
    r.exigir(titulo(p) == "insertar artículo", f"título {titulo(p)}")
    r.exigir(p.botones("Agregar") != [], "falta el botón Agregar")
    # Vacío, salvo precio y existencia: son float e int primitivos en Articulo y se dibujan como 0.0 y 0.
    valores = {k: c[k]["valor"] for k in NUEVO}
    r.exigir(valores == dict({k: "" for k in NUEVO}, txtPrecio="0.0", txtExistencia="0"), f"campos {valores}")
    img = [urllib.parse.urlsplit(urllib.parse.urljoin(p.url, sin_sesion(i))).path for i in p.imagenes if "imagenes/" in i]
    r.exigir(img == ["/proyectoUII/imagenes/.jpg"], f"imagen {img}")
    codigo = n.estado_de(urllib.parse.urljoin(p.url, img[0])) if img else None
    r.exigir(codigo == 404, f"la imagen vacía responde {codigo}")
    # La traza la escribe e.printStackTrace() en System.err; se cuenta como dato (dónde acaba System.err
    # depende de cómo se arrancó el servidor), no como requisito.
    trazas = reg.nuevo().count("falta indicar clave") if reg.ruta else None
    r.nota(f"\"insertar artículo\", botón Agregar, campos vacíos salvo precio 0.0 y existencia 0 (tipos primitivos); "
           f"imagen {img[0] if img else '-'} → "
           f"{codigo} (rota); " + (f"trazas de buscar() sin clave en server.log: {trazas}" if trazas is not None
                                   else "server.log no comprobado"))
    return r


def e02(base):
    r, n = Resultado(), admin(base)
    q = guardar(n, abrir_edicion(n, "Agregar"), NUEVO)
    claves = q.con_clase("txtClave")
    r.exigir(es_catalogo(q) and "PRU0001" in claves and len(claves) == 5, f"catálogo {claves}")
    guardado = bd("select concat_ws('|', nombre, fechasalida, precio, existencia, imagen, bajalogica, descripcion,"
                  " replace(requisitoshw, chr(13), '\\r')) from articulo where clave = 'PRU0001'")
    # Nota 1 del diagnóstico, con la región de la vista (es_ES, la de la JVM) y la JVM en UTC−6: "YYYY-MM-dd" lee
    # 2012-05-20 como el lunes de la semana 1 de 2012 (2012-01-02T00:00Z) y insertar() lo guarda como 2012-01-01.
    esperado = "Prueba E-02 ñ|2012-01-01|99.5|3|PRU0001|0|Descripción con acentos: áéíóú|HW 1\\r\nHW 2"
    r.exigir(guardado == esperado, f"fila guardada {guardado!r}")
    mostrada = dict(zip(claves, [t for t in q.con_clase("txtFecha") if re.fullmatch(r"\d{4}-\d{2}-\d{2}", t)]))
    r.nota(f"fecha escrita 2012-05-20 → guardada {guardado.split('|')[1] if guardado else '-'} (patrón YYYY con la "
           f"semana de es_ES, que empieza en lunes, y JVM en UTC−6; nota 1); el catálogo la muestra como {mostrada.get('PRU0001')}; imagen = clave; acentos y "
           f"salto de línea (CRLF) conservados; se navega al catálogo con 5 artículos")
    return r


def alta_fallida(base, cambios, fragmento, clave_ausente=None):
    r, n = Resultado(), admin(base)
    valores = dict(NUEVO, **cambios)
    q = guardar(n, abrir_edicion(n, "Agregar"), valores)
    vistos = se_queda_con_mensaje(r, q, "insertar artículo", fragmento)
    conservados = campos(q)
    r.exigir(all(conservados[k]["valor"] == v for k, v in valores.items() if k in ("txtClave", "txtNombre")),
             "el formulario no conserva lo escrito")
    if clave_ausente:
        r.exigir(bd(f"select count(*) from articulo where clave = '{clave_ausente}'") == "0", "se guardó")
    r.nota(f"{cambios} → sigue en \"insertar artículo\" con lo escrito; lista \"Unhandled Messages\": "
           f"{' / '.join(vistos)}; no se guarda nada")
    return r


def e03(base):
    return alta_fallida(base, {"txtClave": "PRU0003", "txtNombre": ""}, ":txtNombre: Error de validación", "PRU0003")


def e04(base):
    return alta_fallida(base, {"txtClave": "PRU0004", "txtPrecio": "abc"}, ":txtPrecio:", "PRU0004")


def e05(base):
    return alta_fallida(base, {"txtClave": "PRU0005", "txtFecha": "20/05/2012"}, ":txtFecha:", "PRU0005")


def e06(base):
    return alta_fallida(base, {"txtClave": "PRU0006", "txtPrecio": "0"}, SIN_NAVEGACION_EDICION, "PRU0006")


def e07(base):
    antes = fila("SW00001")
    r = alta_fallida(base, {"txtClave": "SW00001"}, SIN_NAVEGACION_EDICION)
    r.exigir(fila("SW00001") == antes, "SW00001 cambió")
    return r


def e08(base):
    return alta_fallida(base, {"txtClave": "PRU0008", "txtNombre": "O'Reilly"}, SIN_NAVEGACION_EDICION, "PRU0008")


def e09(base):
    r, n = Resultado(), admin(base)
    p = abrir_edicion(n, "Modificar", "SW00002")
    c = campos(p)
    r.exigir(titulo(p) == "modificar artículo", f"título {titulo(p)}")
    r.exigir(c["txtClave"]["valor"] == "SW00002" and c["txtClave"]["deshabilitado"], "clave")
    r.exigir(c["txtNombre"]["valor"] == "Windows 7 Ultimate 32 & 64 bits", f"nombre {c['txtNombre']['valor']!r}")
    r.exigir(c["txtFecha"]["valor"] == "2008-03-15", f"fecha {c['txtFecha']['valor']!r}")
    r.exigir(p.botones("Modificar") != [], "falta el botón Modificar")
    r.nota(f"\"modificar artículo\" con SW00002, clave deshabilitada, fecha {c['txtFecha']['valor']}, precio "
           f"{c['txtPrecio']['valor']!r}, existencia {c['txtExistencia']['valor']}, botón Modificar")
    return r


def e10(base):
    r, n = Resultado(), admin(base)
    antes = (fila("SW00002"), bd("select fechasalida from articulo where clave = 'SW00002'"))
    q = guardar(n, abrir_edicion(n, "Modificar", "SW00002"), {})
    despues = (fila("SW00002"), bd("select fechasalida from articulo where clave = 'SW00002'"))
    r.exigir(es_catalogo(q), "no navega al catálogo")
    r.exigir(despues[1] == antes[1], f"fecha {antes[1]} → {despues[1]}")
    r.exigir(despues[0] == antes[0], "la fila cambió")
    r.nota(f"guardar sin cambios → catálogo; fecha {antes[1]} → {despues[1]} (se conserva con la JVM en UTC−6: "
           f"modificar() suma un día a la medianoche GMT leída); el resto de la fila, idéntico (md5)")
    return r


def cambio_fallido(base, clave, cambios):
    r, n = Resultado(), admin(base)
    antes = fila(clave)
    q = guardar(n, abrir_edicion(n, "Modificar", clave), cambios)
    vistos = se_queda_con_mensaje(r, q, "modificar artículo", SIN_NAVEGACION_EDICION)
    r.exigir(fila(clave) == antes, f"{clave} cambió")
    r.nota(f"{clave} {cambios or 'sin cambios'} → sigue en \"modificar artículo\"; lista \"Unhandled Messages\": "
           f"{' / '.join(vistos)}; la fila no cambia")
    return r


def e11(base):
    return cambio_fallido(base, "SW00001", {"txtExistencia": "0"})


def e12(base):
    return cambio_fallido(base, "SW00003", {})


def e13(base):
    r, n = Resultado(), admin(base)
    q = guardar(n, abrir_edicion(n, "Modificar", "SW00002"), {"txtFecha": "1999-01-02"})
    f1 = bd("select fechasalida from articulo where clave = 'SW00002'")
    r.exigir(es_catalogo(q) and f1 == "1999-01-02", f"1999-01-02 → {f1}")
    # El convertidor lee la fecha a medianoche GMT; el validador la formatea en la zona de la JVM (UTC−6), así que
    # 10000-01-01 llega como 9999-12-31 18:00 y pasa. Solo se rechaza a partir de 10000-01-02.
    s = guardar(n, abrir_edicion(n, "Modificar", "SW00002"), {"txtFecha": "10000-01-01"})
    f2 = bd("select fechasalida from articulo where clave = 'SW00002'")
    r.exigir(es_catalogo(s) and f2 == "10000-01-01", f"10000-01-01 → {f2}")
    t = guardar(n, abrir_edicion(n, "Modificar", "SW00002"), {"txtFecha": "10000-01-02"})
    vistos = se_queda_con_mensaje(r, t, "modificar artículo", "fecha incorrecta")
    f3 = bd("select fechasalida from articulo where clave = 'SW00002'")
    r.exigir(f3 == "10000-01-01", f"10000-01-02 → {f3}")
    r.nota(f"1999-01-02 → aceptada y guardada ({f1}); 10000-01-01 → aceptada y guardada ({f2}), porque en UTC−6 el "
           f"validador ve 9999-12-31; 10000-01-02 → rechazada por ValidarFechaSalida ({' / '.join(vistos)})")
    return r


def e14(base):
    r, n = Resultado(), admin(base)
    p = abrir_edicion(n, "Eliminar", "SW00004")
    c = campos(p)
    r.exigir(titulo(p) == "eliminar artículo", f"título {titulo(p)}")
    r.exigir(all(x["deshabilitado"] for k, x in c.items() if k.startswith("txt")), "hay campos editables")
    r.exigir(c["txtClave"]["valor"] == "SW00004" and c["txtFecha"]["valor"] == "2010-07-21",
             f"clave/fecha {c['txtClave']['valor']} {c['txtFecha']['valor']}")
    r.exigir(p.botones("Eliminar") != [], "falta el botón Eliminar")
    r.nota(f"\"eliminar artículo\" de solo lectura ({sum(k.startswith('txt') for k in c)} campos deshabilitados) con SW00004, fecha "
           f"{c['txtFecha']['valor']} (patrón YYYY, correcta fuera de fin de diciembre), botón Eliminar")
    return r


def e15(base):
    r, n = Resultado(), admin(base)
    q = guardar(n, abrir_edicion(n, "Eliminar", "SW00004"), {})
    claves = q.con_clase("txtClave")
    r.exigir(es_catalogo(q) and "SW00004" not in claves, f"catálogo {claves}")
    baja = bd("select bajalogica from articulo where clave = 'SW00004'")
    r.exigir(baja == "1", f"bajalogica {baja}")
    r.nota(f"Eliminar → catálogo sin SW00004 ({len(claves)} artículos); en la base bajalogica = {baja} (baja lógica)")
    return r


def e16(base):
    r, n = Resultado(), admin(base)
    abrir_edicion(n, "Modificar", "SW00001")
    menu_catalogo = n.get("").enlace("Consultar catálogo")
    n.get(menu_catalogo["href"])
    p = abrir_edicion(n, "Modificar", "SW00002")
    c = campos(p)
    r.exigir(c["txtClave"]["valor"] == "SW00001", f"muestra {c['txtClave']['valor']}")
    r.nota(f"Modificar SW00001, menú Consultar catálogo, Modificar SW00002 → el formulario muestra "
           f"{c['txtClave']['valor']} ({c['txtNombre']['valor']}): oEdicion conserva el artículo anterior (F3)")
    return r


# ---------------------------------------------------------------- flujos A (acceso directo y sesión)

def a01(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("faces/articuloEdicion.xhtml")
    r.exigir("Sección restringida" in p.texto and p.enlace("Menú principal") is not None, "falta la restricción")
    r.exigir(titulo(p) == " artículo", f"título {titulo(p)!r}")  # "${oEdicion.ope} artículo" con ope vacío
    r.exigir(campos(p) == {}, "se dibuja un formulario")
    r.nota(f"GET sin sesión → {p.estado}, \"Sección restringida\" con el enlace \"Menú principal\"; título "
           f"\"{titulo(p)}\" (ope vacío); sin formulario")
    return r


def a02(base):
    r, n = Resultado(), admin(base)
    p = n.get("faces/articuloEdicion.xhtml")
    r.exigir("No existe el artículo" in p.texto and campos(p) == {}, "falta \"No existe el artículo\"")
    r.nota(f"GET con sesión de admin recién iniciada → {p.estado}, \"No existe el artículo\", sin formulario")
    return r


def a03(base):
    r, n = Resultado(), admin(base)
    abrir_edicion(n, "Modificar", "SW00001")
    p = n.get("faces/articuloEdicion.xhtml")
    c = campos(p)
    r.exigir(titulo(p) == "modificar artículo" and c.get("txtClave", {}).get("valor") == "SW00001",
             f"{titulo(p)} {c.get('txtClave', {}).get('valor')}")
    r.nota("tras abandonar \"Modificar\" en SW00001, GET por URL → formulario \"modificar artículo\" con SW00001")
    return r


def a04(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("articuloEdicion.xhtml")
    crudo = "<ui:composition" in p.cuerpo and "#{oEdicion.articulo.clave}" in p.cuerpo
    r.exigir(p.estado == 200 and crudo, f"estado {p.estado}, fuente sin procesar: {crudo}")
    r.nota(f"GET /proyectoUII/articuloEdicion.xhtml → {p.estado}, Content-Type {p.tipo}; el cuerpo es el fuente "
           f"XHTML sin procesar ({len(p.cuerpo)} caracteres, con <ui:composition> y las expresiones #{{...}}) (S6)")
    return r


def a05(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("WEB-INF/web.xml")
    r.exigir(p.estado == 404, f"estado {p.estado}")
    r.nota(f"GET /proyectoUII/WEB-INF/web.xml → {p.estado}")
    return r


def a06(base):
    r, n = Resultado(), admin(base)
    reg = Registro()
    p, f = catalogo(n)
    n.cookies.clear()  # la sesión deja de existir para el servidor, como al caducar
    boton = [b for b in f["botones"] if b[1] == "Modificar"][0]
    q = n.enviar(p, f, boton=boton)
    r.exigir("ViewExpiredException" in q.texto, "no aparece ViewExpiredException")
    m = re.search(r"<title>([^<]*)</title>", q.cuerpo)
    en_registro = None
    if reg.ruta:
        en_registro = "ViewExpiredException" in reg.nuevo()
        r.exigir(en_registro, "server.log sin ViewExpiredException")
    r.nota(f"postback sin la cookie de sesión → {q.estado}, página de error de Mojarra en Development (título "
           f"\"{m.group(1).strip() if m else '-'}\") con jakarta.faces.application.ViewExpiredException y su detalle"
           + ("; también en server.log" if en_registro else ""))
    return r


# ---------------------------------------------------------------- base caída (--base-caida)

def c05(base):
    r, n = Resultado(), Navegador(base)
    reg = Registro()
    p = n.get("faces/consultarCatalogo.xhtml")
    r.exigir(p.estado == 200 and es_catalogo(p), f"estado {p.estado}")
    r.exigir(p.con_clase("txtClave") == [] and p.mensajes_visibles() == [], "la tabla no está vacía o hay mensajes")
    traza = reg.nuevo()
    trazas = traza.count("PSQLException") if traza is not None else None
    r.nota(f"GET catálogo → {p.estado}, tabla vacía (0 artículos), sin mensaje visible"
           + (f"; PSQLException en server.log: {trazas}" if trazas is not None else ""))
    return r


def l09(base):
    r = login_fallido(base, "admin", "123456", "admin", SIN_NAVEGACION)
    r.nota("login() captura la excepción de conexión y devuelve \"error\", que no tiene vista")
    return r


FLUJOS = {
    "N-01": n01, "N-02": n02, "N-03": n03,
    "C-01": c01, "C-02": c02, "C-03": c03, "C-04": c04,
    "L-01": l01, "L-02": l02, "L-03": l03, "L-04": l04, "L-05": l05, "L-06": l06, "L-07": l07, "L-08": l08,
    "L-10": l10,
    "O-01": o01,
    "E-01": e01, "E-02": e02, "E-03": e03, "E-04": e04, "E-05": e05, "E-06": e06, "E-07": e07, "E-08": e08,
    "E-09": e09, "E-10": e10, "E-11": e11, "E-12": e12, "E-13": e13, "E-14": e14, "E-15": e15, "E-16": e16,
    "A-01": a01, "A-02": a02, "A-03": a03, "A-04": a04, "A-05": a05, "A-06": a06,
}
# ---------------------------------------------------------------- flujos F (filtro y paginación, v2.1)

def estado_catalogo(p):
    """Lo que muestra el catálogo: claves, total, página, enlaces activos y mensaje."""
    m = re.search(r'class="txtTotal">Artículos encontrados: (\d+)\. Página (\d+) de (\d+)\.', html.unescape(p.cuerpo))
    activos = {e["texto"].strip(): sin_sesion(html.unescape(e["href"])) for e in p.enlaces
               if e["texto"].strip() in ("< Anterior", "Siguiente >")}
    return {"claves": p.con_clase("txtClave"), "total": int(m.group(1)) if m else None,
            "pagina": int(m.group(2)) if m else None, "paginas": int(m.group(3)) if m else None,
            "anterior": activos.get("< Anterior"), "siguiente": activos.get("Siguiente >"),
            "sin_resultados": "No hay artículos que coincidan con el filtro." in p.texto,
            "mensajes": p.mensajes_visibles(), "estado": p.estado}


def filtrar(n, p, nombre="", marca="", tipo="", tam="5"):
    """Envía el formulario GET "filtro" como el navegador: sus cuatro campos, sin "pagina"."""
    m = re.search(r'<form id="filtro" method="get" action="([^"]*)"', p.cuerpo)
    datos = urllib.parse.urlencode({"nombre": nombre, "marca": marca, "tipo": tipo, "tam": tam})
    return n.get(sin_sesion(html.unescape(m.group(1))) + "?" + datos)


def catalogo_esperado(r, e, claves, total, pagina, paginas, anterior, siguiente, sin_resultados=False):
    r.exigir(e["estado"] == 200 and e["mensajes"] == [], f"estado {e['estado']}, mensajes {e['mensajes']}")
    r.exigir(e["claves"] == claves, f"claves {e['claves']}")
    r.exigir((e["total"], e["pagina"], e["paginas"]) == (total, pagina, paginas),
             f"total/página {e['total']} {e['pagina']}/{e['paginas']}")
    r.exigir((e["anterior"] is not None, e["siguiente"] is not None) == (anterior, siguiente),
             f"enlaces anterior={e['anterior']} siguiente={e['siguiente']}")
    r.exigir(e["sin_resultados"] == sin_resultados, f"mensaje sin resultados {e['sin_resultados']}")


def describe(e):
    return (f"{e['claves'] or 'ninguno'}; \"Artículos encontrados: {e['total']}. Página {e['pagina']} de "
            f"{e['paginas']}\"; Anterior {'activo' if e['anterior'] else 'desactivado'}, Siguiente "
            f"{'activo' if e['siguiente'] else 'desactivado'}" + ("; \"No hay artículos que coincidan\"" if e["sin_resultados"] else ""))


def f01(base):
    r, n = Resultado(), Navegador(base)
    e = estado_catalogo(n.get("faces/consultarCatalogo.xhtml"))
    catalogo_esperado(r, e, CLAVES_SCRIPT, 4, 1, 1, False, False)
    r.nota("sin filtro, tamaño 5 por omisión → " + describe(e) + "; orden por clave")
    return r


def f02(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("faces/consultarCatalogo.xhtml")
    e = estado_catalogo(filtrar(n, p, nombre="OFFICE"))
    catalogo_esperado(r, e, ["SW00001"], 1, 1, 1, False, False)
    e2 = estado_catalogo(filtrar(n, p, marca="micro"))
    catalogo_esperado(r, e2, ["SW00001", "SW00002"], 2, 1, 1, False, False)
    e3 = estado_catalogo(filtrar(n, p, tipo="desarrollo"))
    catalogo_esperado(r, e3, ["SW00003"], 1, 1, 1, False, False)
    r.nota(f"formulario: nombre \"OFFICE\" → {e['claves']}; marca \"micro\" → {e2['claves']}; categoría "
           f"\"desarrollo\" → {e3['claves']} (contiene, sin distinguir mayúsculas)")
    return r


def f03(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("faces/consultarCatalogo.xhtml")
    e = estado_catalogo(filtrar(n, p, nombre="windows", marca="microsoft"))
    catalogo_esperado(r, e, ["SW00002"], 1, 1, 1, False, False)
    e2 = estado_catalogo(filtrar(n, p, nombre="windows", marca="autodesk"))
    catalogo_esperado(r, e2, [], 0, 1, 1, False, False, sin_resultados=True)
    r.nota(f"nombre \"windows\" + marca \"microsoft\" → {e['claves']}; nombre \"windows\" + marca \"autodesk\" → "
           f"ninguno (los filtros se combinan con AND)")
    return r


def f04(base):
    r, n = Resultado(), Navegador(base)
    e = estado_catalogo(filtrar(n, n.get("faces/consultarCatalogo.xhtml"), nombre="zzz"))
    catalogo_esperado(r, e, [], 0, 1, 1, False, False, sin_resultados=True)
    r.nota("nombre \"zzz\" → " + describe(e))
    return r


def f05(base):
    r, n = Resultado(), Navegador(base)
    e1 = estado_catalogo(filtrar(n, n.get("faces/consultarCatalogo.xhtml"), tam="2"))
    catalogo_esperado(r, e1, ["SW00001", "SW00002"], 4, 1, 2, False, True)
    e2 = estado_catalogo(n.get(e1["siguiente"]))
    catalogo_esperado(r, e2, ["SW00003", "SW00004"], 4, 2, 2, True, False)
    e3 = estado_catalogo(n.get(e2["anterior"]))
    catalogo_esperado(r, e3, ["SW00001", "SW00002"], 4, 1, 2, False, True)
    r.nota(f"tamaño 2: primera página {e1['claves']} (solo Siguiente); Siguiente → última {e2['claves']} (solo "
           f"Anterior); Anterior → {e3['claves']}")
    return r


def f06(base):
    r, n = Resultado(), Navegador(base)
    e1 = estado_catalogo(n.get("faces/consultarCatalogo.xhtml?tam=2&pagina=99"))
    catalogo_esperado(r, e1, ["SW00003", "SW00004"], 4, 2, 2, True, False)
    e2 = estado_catalogo(n.get("faces/consultarCatalogo.xhtml?tam=2&pagina=abc"))
    catalogo_esperado(r, e2, ["SW00001", "SW00002"], 4, 1, 2, False, True)
    e3 = estado_catalogo(n.get("faces/consultarCatalogo.xhtml?tam=3"))
    catalogo_esperado(r, e3, CLAVES_SCRIPT, 4, 1, 1, False, False)
    r.nota(f"?pagina=99 → página {e1['pagina']} (última); ?pagina=abc → página {e2['pagina']}; ?tam=3 (no "
           f"permitido) → tamaño 5; sin errores ni mensajes")
    return r


def f07(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("faces/consultarCatalogo.xhtml?tam=2&pagina=2")
    e = estado_catalogo(filtrar(n, p, marca="micro", tam="2"))
    catalogo_esperado(r, e, ["SW00001", "SW00002"], 2, 1, 1, False, False)
    r.nota("desde la página 2 (tamaño 2), filtrar por marca \"micro\" → página 1 (el formulario no envía \"pagina\")")
    return r


def f08(base):
    r, n = Resultado(), Navegador(base)
    p = n.get("faces/consultarCatalogo.xhtml")
    vistos = {}
    for texto in ("%", "_", "'", "x' or '1'='1", "\\"):
        e = estado_catalogo(filtrar(n, p, nombre=texto))
        catalogo_esperado(r, e, [], 0, 1, 1, False, False, sin_resultados=True)
        vistos[texto] = e["total"]
    e = estado_catalogo(filtrar(n, p, tipo="ofimática"))
    catalogo_esperado(r, e, ["SW00001"], 1, 1, 1, False, False)
    m = re.search(r'name="nombre"[^>]*value="([^"]*)"', filtrar(n, p, nombre='<b>"x').cuerpo)
    r.exigir(m and m.group(1) == "&lt;b&gt;&quot;x", f"campo nombre {m.group(1) if m else None}")
    r.nota(f"nombre % _ ' x' or '1'='1 \\ → 0 resultados cada uno, sin error (se buscan tal cual: ningún nombre "
           f"los contiene); categoría \"ofimática\" → {e['claves']}; <b>\"x vuelve escapado en el campo")
    return r


def f09(base):
    r, n = Resultado(), Navegador(base)
    original = psql("select bajalogica from articulo where clave = 'SW00002'")
    try:
        psql("update articulo set bajalogica = 1 where clave = 'SW00002'")
        e = estado_catalogo(n.get("faces/consultarCatalogo.xhtml?tam=2"))
        catalogo_esperado(r, e, ["SW00001", "SW00003"], 3, 1, 2, False, True)
        e2 = estado_catalogo(filtrar(n, n.get("faces/consultarCatalogo.xhtml"), nombre="windows"))
        catalogo_esperado(r, e2, [], 0, 1, 1, False, False, sin_resultados=True)
    finally:
        psql(f"update articulo set bajalogica = {original} where clave = 'SW00002'")
    r.exigir(psql("select bajalogica from articulo where clave = 'SW00002'") == original, "no restaurado")
    r.nota(f"con SW00002 dado de baja (cambio temporal, restaurado a {original}): total 3, primera página de 2 → "
           f"{e['claves']}; nombre \"windows\" → ninguno")
    return r


def f10(base):
    r = Resultado()
    anonimo = Navegador(base)
    p = anonimo.get("faces/consultarCatalogo.xhtml?nombre=windows")
    r.exigir([b for f in p.formularios if f["id"] == "articulos" for b in f["botones"]] == [], "botones sin sesión")
    n = admin(base)
    q = n.get("faces/consultarCatalogo.xhtml?nombre=windows&marca=micro&tam=2")
    f = next(x for x in q.formularios if x["id"] == "articulos")
    ocultos = {c["nombre"]: c["valor"] for c in f["campos"] if c["tipo"] == "hidden" and c["nombre"] in
               ("nombre", "marca", "tipo", "tam", "pagina")}
    r.exigir(ocultos == {"nombre": "windows", "marca": "micro", "tipo": "", "tam": "2", "pagina": "1"}, f"ocultos {ocultos}")
    abierto = campos(n.enviar(q, f, boton=[b for b in f["botones"] if b[1] == "Modificar"][0]))["txtClave"]["valor"]
    r.exigir(abierto == "SW00002", f"Modificar abre {abierto}")
    r.nota(f"sin sesión, con filtro: sin botones de edición; admin con filtro (nombre windows, marca micro): "
           f"Modificar en la fila 1 abre {abierto} (los campos ocultos llevan el filtro en el postback)")
    return r


FLUJOS.update({"F-01": f01, "F-02": f02, "F-03": f03, "F-04": f04, "F-05": f05, "F-06": f06, "F-07": f07,
               "F-08": f08, "F-09": f09, "F-10": f10})
FLUJOS_BASE_CAIDA = {"C-05": c05, "L-09": l09}


def respaldar_articulos(ruta):
    psql(f"\\copy articulo to '{ruta}'")


def restaurar_articulos(ruta):
    psql("delete from articulo", f"\\copy articulo from '{ruta}'", transaccion=True)


def ejecutar(flujos, base):
    difieren = 0
    for ident, flujo in flujos.items():
        try:
            r = flujo(base)
            estado = getattr(r, "estado", None) or ("Difiere" if r.diferencias else "Coincide")
            texto = "; ".join(r.notas)
            if r.diferencias:
                texto += " — DIFERENCIAS: " + "; ".join(r.diferencias)
        except Exception as e:  # un fallo del propio flujo también es una diferencia
            estado, texto = "Difiere", f"excepción en el script: {e!r}"
        difieren += estado == "Difiere"
        print(f"| {ident} | {estado} | {texto.replace('|', '/')} |", flush=True)
    return difieren


def main():
    import tempfile
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--base", default="http://localhost:8080/proyectoUII")
    a.add_argument("--grupos", default="N,C,L,O,E,A,F", help="letras de los flujos a ejecutar, separadas por comas")
    a.add_argument("--registro", help="server.log de GlassFish, para comprobar las trazas de la aplicación")
    a.add_argument("--base-caida", action="store_true", help="ejecutar solo C-05 y L-09 (PostgreSQL detenido)")
    args = a.parse_args()
    Registro.ruta = args.registro
    print(f"Base: {args.base} | Accept-Language: {ACEPTA_IDIOMA} | fecha: {date.today().isoformat()}\n")
    print("| ID | Estado | Resultado observado |\n|---|---|---|")
    if args.base_caida:
        if psql("select 1", exigir=False) is not None:
            sys.exit("PostgreSQL responde: deténgalo antes de usar --base-caida")
        sys.exit(1 if ejecutar(FLUJOS_BASE_CAIDA, args.base) else 0)
    grupos = {g.strip() for g in args.grupos.split(",")}
    flujos = {k: v for k, v in FLUJOS.items() if k[0] in grupos}
    respaldo = None
    if "E" in grupos:
        inicial = psql("select count(*), sum(bajalogica) from articulo")
        if inicial != "4|0":
            sys.exit(f"La tabla articulo no está en el estado de llenado.sql (artículos|bajas = {inicial})")
        respaldo = tempfile.NamedTemporaryFile(prefix="articulo-", suffix=".copy", delete=False).name
        respaldar_articulos(respaldo)
    # Los flujos E escriben en la base: la tabla se restaura en cuanto terminan, antes de A y F,
    # que necesitan los datos de llenado.sql.
    antes_e = {k: v for k, v in flujos.items() if k[0] in "NCLO"}
    de_e = {k: v for k, v in flujos.items() if k[0] == "E"}
    despues_e = {k: v for k, v in flujos.items() if k[0] in "AF"}
    restauracion = None
    difieren = ejecutar(antes_e, args.base)
    try:
        difieren += ejecutar(de_e, args.base)
    finally:
        if respaldo:
            restaurar_articulos(respaldo)
            comprobacion = respaldo + ".despues"
            respaldar_articulos(comprobacion)
            igual = sorted(open(respaldo, "rb").read().splitlines()) == sorted(open(comprobacion, "rb").read().splitlines())
            os.remove(comprobacion)
            os.remove(respaldo)
            restauracion = "idéntica a la copia previa" if igual else "DISTINTA"
            if not igual:
                difieren += 1
    difieren += ejecutar(despues_e, args.base)
    if restauracion:
        print(f"\nTabla articulo restaurada al terminar los flujos E (antes de A y F): {restauracion}")
    sys.exit(1 if difieren else 0)


if __name__ == "__main__":
    main()
