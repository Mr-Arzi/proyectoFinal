# Verificación de la migración: despliegue y matriz de flujos

Resultado de desplegar el WAR migrado y recorrer la matriz de 41 flujos del diagnóstico (`docs/01-diagnostico.md`, sección 10). El resultado esperado de cada flujo es el de esa matriz, **deducido del código del original**: el original no se ejecutó (decisión 5 de `CLAUDE.md`). Por eso "sin diferencias" significa aquí "el comportamiento observado coincide con el deducido del código de 2012".

Estados posibles: **Coincide** (ejecutado, igual a lo deducido), **Difiere** (ejecutado, con diferencias, que se explican), **No alcanzable** (no se puede provocar con los datos o el entorno, y se explica por qué) y **Pendiente** (aún no ejecutado).

## 1. Entorno E1: GlassFish 7.1.1 con JDK 17

| Elemento | Valor | Cómo se obtuvo |
|---|---|---|
| Fecha | 2026-12-15 | |
| Sistema operativo | Ubuntu 24.04.5 LTS, núcleo 7.0.0-38-generic, x86_64 | `lsb_release -ds`, `uname -r` |
| Servidor | Eclipse GlassFish 7.1.1 (commit `8e05816b`), dominio `domain1`, instalado en `~/servidores/glassfish-7.1.1/glassfish7`, puertos 8080 (HTTP) y 4848 (administración) | `asadmin version`, `asadmin list-domains` |
| JDK del servidor | OpenJDK 17.0.21.1 (Ubuntu). El autor fijó `AS_JAVA="/usr/lib/jvm/java-17-openjdk-amd64"` en `glassfish/config/asenv.conf:51` y reinició el dominio (antes corría con JDK 24). `-Xmx512m` | `ps`, `/proc/<pid>/exe`, cabecera `X-Powered-By: ... Java/Ubuntu/17`, `asadmin generate-jvm-report --type=summary` |
| Implementaciones | Mojarra 4.0.15 (Faces 4.0), Weld 5.1.6 (Final) (CDI 4.0), Soteria 3.0.4 | `modules/jakarta.faces.jar` (`Implementation-Version`), `server.log` |
| Zona horaria y región de la JVM | `America/Mexico_City` (UTC−6, sin horario de verano), `LANG=es_ES.UTF-8`; sin `-Duser.timezone` | `/etc/timezone`, `timedatectl`, entorno y línea de órdenes del proceso |
| Base de datos | PostgreSQL 16.15 (Ubuntu) en `localhost:5432`. Base `tiendasw` en LATIN1 con `LC_COLLATE`/`LC_CTYPE` `C`, creada por el autor con las órdenes de `docs/03-base-de-datos.md` | `select version()`, `pg_database` |
| Datos al empezar | 4 artículos (`SW00001` con `tipo` `Ofimática`), usuarios `admin` (0) y `opp026` (1), 0 clientes: lo que indica `docs/03`, apartado 3.4 | consultas como `usrtiendasw` |
| Driver JDBC | `postgresql-42.7.15.jar` dentro del WAR (`WEB-INF/lib`) | contenido del WAR |
| WAR | **Vigente:** `target/proyectoUII.war` del commit `719f35b` (con las correcciones D1 y D2), sin cambios locales, SHA-256 `eb7a907668c04852ebee1fa9f2cc36051fdd69faee5d6558dd0889b2d390caf7` (4 208 419 bytes). **Anterior** (2.12a y primera ejecución de la 2.12b): commit `7cb77df`, SHA-256 `62f20a82cbeac16b2db6b45bca32d721dd7a8b18a77a181c8d464405c28d13a2` (4 208 411 bytes) | `mvn -B clean verify` con Maven 3.8.7 y JDK 17.0.21.1: 38 pruebas unitarias y 27 de integración, 0 fallos en los dos |

## 2. Despliegue

```
$ asadmin deploy target/proyectoUII.war
Application deployed with name proyectoUII.
Command deploy executed successfully.
$ asadmin list-applications
proyectoUII  <web>
$ asadmin get applications.application.proyectoUII.context-root
applications.application.proyectoUII.context-root=/proyectoUII
```

- **Registro del servidor** (`domains/domain1/logs/server.log`, líneas escritas durante el despliegue): solo hay mensajes `INFO`, sin `WARNING` ni `SEVERE`. Destacan `Loading application [proyectoUII] at [/proyectoUII]`, `WELD-000900: 5.1.6 (Final)`, `Enabling Weld for ApplicationInfo[name=proyectoUII]`, `Initializing Soteria 3.0.4 for context '/proyectoUII'` e `Inicializando Mojarra 4.0.15 para el contexto '/proyectoUII'`.
- **Ruta de contexto:** la fija `WEB-INF/glassfish-web.xml` (`/proyectoUII`), como el `context.xml` de 2012.
- **Primer despliegue de prueba:** se hizo con el nombre `proyectoUII-7cb77df` (el nombre de una copia del WAR) y se retiró con `asadmin undeploy` antes de desplegar `target/proyectoUII.war` con el nombre definitivo. El archivo es el mismo (mismo SHA-256).
- **Nuevo despliegue tras D1 y D2:** `asadmin deploy --force=true target/proyectoUII.war` con el WAR del commit `719f35b` → `Application deployed with name proyectoUII`. Durante la ejecución siguiente, `server.log` solo registra las 2 entradas `SEVERE` conocidas (apartado 5).
- **Comprobación mínima:** `GET http://localhost:8080/proyectoUII/` responde 200 (7 398 bytes) con el menú "Inicio", "Consultar catálogo" y "Login". Los flujos completos se verifican en la tabla siguiente.

## 3. Matriz de flujos

La columna "Flujo" repite la pantalla y la acción del diagnóstico; el resultado esperado detallado está en `docs/01-diagnostico.md`, sección 10. Entorno E1 en todas las filas.

| ID | Pantalla | Acción | Estado | Resultado observado | Fecha |
|---|---|---|---|---|---|
| N-01 | — | Abrir la aplicación | Coincide | GET http://localhost:8080/proyectoUII/ → 200; se dibuja index (plantillaIndex); menú: Inicio, Consultar catálogo, Login; imágenes {200: 8}; también bajo /faces/index.xhtml:; imágenes {200: 8} | 2026-12-15 |
| N-02 | Menú | "Consultar catálogo" | Coincide | enlace GET /proyectoUII/faces/consultarCatalogo.xhtml → 200, catálogo con 4 artículos (en la primera respuesta el enlace lleva ;jsessionid, porque la sesión es nueva) | 2026-12-15 |
| N-03 | Menú | "Login" (sin sesión) | Coincide | enlace GET /proyectoUII/faces/login.xhtml → 200, formulario con usuario y contraseña; imágenes {200: 11} | 2026-12-15 |
| C-01 | Catálogo | Ver sin sesión | Coincide (tras corregir D1) | imágenes {200: 15}; 4 artículos en el orden SW00001, SW00002, SW00003, SW00004; fechas 2015-03-15, 2008-03-15, 1012-03-24, 2010-07-21; precios {'SW00001': '3.000,00 $', 'SW00002': '5.000,00 $', 'SW00003': '7.251,00 $', 'SW00004': '1.500,00 $'} (formato de la región de la JVM; no cambia con Accept-Language); existencias ['4', '13', '0', '10']; sin botones | 2026-12-15 |
| C-02 | Catálogo | Ver un artículo con fecha futura | Coincide | sin leyenda con los datos del script; con SW00004 en 2030-07-21 (cambio temporal en la base, ya restaurado a 2010-07-21) aparece en rojo "* El producto aún no sale a la venta" solo en SW00004 | 2026-12-15 |
| C-03 | Catálogo | Ver como administrador | Coincide (tras corregir D1) | imágenes {200: 15}; sesión de admin: mismos 4 artículos con botones {'Modificar': 4, 'Eliminar': 4, 'Agregar': 1, 'Enviar': 0} | 2026-12-15 |
| C-04 | Catálogo | Ver como cliente | No alcanzable | no alcanzable con los datos del script: ningún cliente puede iniciar sesión (ver L-03 y F8) | 2026-12-15 |
| C-05 | Catálogo | Ver con la base caída | Coincide | GET catálogo → 200, tabla vacía (0 artículos), sin mensaje visible; PSQLException en server.log: 0 | 2026-12-15 |
| L-01 | Login | Iniciar sesión como administrador | Coincide | POST admin/123456 → 200, se dibuja index con la URL /faces/login.xhtml (forward); menú Inicio, Consultar catálogo, Logout y "Bienvenido admin"; imágenes {200: 8} | 2026-12-15 |
| L-02 | Login | Contraseña incorrecta | Coincide (deducción corregida, P1) | POST 'admin'/'654321' → 200, sigue en login con usuario 'admin', contraseña vacía, lista "Unhandled Messages" de Development: No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml' para la acción {1}' con el resultado '{2}'; sin sesión iniciada | 2026-12-15 |
| L-03 | Login | Iniciar sesión como cliente del script | Coincide (deducción corregida, P1) | POST 'opp026'/'123456' → 200, sigue en login con usuario 'opp026', contraseña vacía, lista "Unhandled Messages" de Development: No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml' para la acción {1}' con el resultado '{2}'; sin sesión iniciada | 2026-12-15 |
| L-04 | Login | Usuario inexistente | Coincide (deducción corregida, P1) | POST 'nadie1'/'123456' → 200, sigue en login con usuario 'nadie1', contraseña vacía, lista "Unhandled Messages" de Development: No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml' para la acción {1}' con el resultado '{2}'; sin sesión iniciada | 2026-12-15 |
| L-05 | Login | Validación: campos vacíos | Coincide (deducción corregida, P1) | POST ''/'' → 200, sigue en login con usuario '', contraseña vacía, lista "Unhandled Messages" de Development: j_idt31:txtCve: Error de validación: se necesita un valor. / j_idt31:txtPwd: Error de validación: se necesita un valor.; sin sesión iniciada | 2026-12-15 |
| L-06 | Login | Validación: usuario corto | Coincide (deducción corregida, P1) | POST 'ad'/'123456' → 200, sigue en login con usuario 'ad', contraseña vacía, lista "Unhandled Messages" de Development: j_idt31:txtCve: Error de validación: el largo es inferior que el mínimo permitido de '3' / nombre incorrecto; sin sesión iniciada | 2026-12-15 |
| L-07 | Login | Validación: caracteres no permitidos | Coincide (deducción corregida, P1) | POST "adm'in"/'123456' → 200, sigue en login con usuario "adm'in", contraseña vacía, lista "Unhandled Messages" de Development: nombre incorrecto; sin sesión iniciada | 2026-12-15 |
| L-08 | Login | Validación: contraseña fuera de rango | Coincide (deducción corregida, P1) | POST 'admin'/'12345' → 200, sigue en login con usuario 'admin', contraseña vacía, lista "Unhandled Messages" de Development: j_idt31:txtPwd: Error de validación: el largo es inferior que el mínimo permitido de '6' / contraseña incorrecta; sin sesión iniciada; POST 'admin'/'1234567890123' → 200, sigue en login con usuario 'admin', contraseña vacía, lista "Unhandled Messages" de Development: j_idt31:txtPwd: Error de validación: el largo es mayor que el máximo permitido de '12' / contraseña incorrecta; sin sesión iniciada | 2026-12-15 |
| L-09 | Login | Base caída | Coincide (deducción corregida, P1) | POST 'admin'/'123456' → 200, sigue en login con usuario 'admin', contraseña vacía, lista "Unhandled Messages" de Development: No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml' para la acción {1}' con el resultado '{2}'; sin sesión iniciada; login() captura la excepción de conexión y devuelve "error", que no tiene vista | 2026-12-15 |
| L-10 | Login | Abrir `login` con sesión iniciada | Coincide | GET login con sesión de admin → "El usuario ya se identificó como admin", sin campos | 2026-12-15 |
| O-01 | Cualquiera | "Logout" en el menú | Coincide (tras corregir D2) | clic en Logout (commandLink) → 200, se dibuja index con menú Inicio, Consultar catálogo, Login; JSESSIONID nuevo; la petición siguiente ya no tiene sesión iniciada (login vuelve a pedir usuario y contraseña) | 2026-12-15 |
| E-01 | Catálogo → Edición | "Agregar" | Coincide (deducción precisada) | "insertar artículo", botón Agregar, campos vacíos salvo precio 0.0 y existencia 0 (tipos primitivos); imagen /proyectoUII/imagenes/.jpg → 404 (rota); trazas de buscar() sin clave en server.log: 0 | 2026-12-15 |
| E-02 | Edición (alta) | Guardar datos válidos | Coincide (deducción corregida, región) | fecha escrita 2012-05-20 → guardada 2012-01-01 (patrón YYYY con la semana de es_ES, que empieza en lunes, y JVM en UTC−6; nota 1); el catálogo la muestra como 2012-01-01; imagen = clave; acentos y salto de línea (CRLF) conservados; se navega al catálogo con 5 artículos | 2026-12-15 |
| E-03 | Edición (alta) | Validación: campo obligatorio vacío | Coincide (deducción corregida, P1) | {'txtClave': 'PRU0003', 'txtNombre': ''} → sigue en "insertar artículo" con lo escrito; lista "Unhandled Messages": j_idt35:txtNombre: Error de validación: se necesita un valor.; no se guarda nada | 2026-12-15 |
| E-04 | Edición (alta) | Conversión: precio o existencia no numéricos | Coincide (deducción corregida, P1) | {'txtClave': 'PRU0004', 'txtPrecio': 'abc'} → sigue en "insertar artículo" con lo escrito; lista "Unhandled Messages": j_idt35:txtPrecio: 'abc' debe ser un número formado por uno o varios dígitos.; no se guarda nada | 2026-12-15 |
| E-05 | Edición (alta) | Conversión: fecha con otro formato | Coincide (deducción corregida, P1) | {'txtClave': 'PRU0005', 'txtFecha': '20/05/2012'} → sigue en "insertar artículo" con lo escrito; lista "Unhandled Messages": j_idt35:txtFecha: '20/05/2012' no se ha podido reconocer como fecha.; no se guarda nada | 2026-12-15 |
| E-06 | Edición (alta) | Precio 0 | Coincide (deducción corregida, P1) | {'txtClave': 'PRU0006', 'txtPrecio': '0'} → sigue en "insertar artículo" con lo escrito; lista "Unhandled Messages": No se puede encontrar el caso de navegación coincidente del ID de vista '/articuloEdicion.xhtml' para la acción {1}' con el resultado '{2}'; no se guarda nada | 2026-12-15 |
| E-07 | Edición (alta) | Clave duplicada | Coincide (deducción corregida, P1) | {'txtClave': 'SW00001'} → sigue en "insertar artículo" con lo escrito; lista "Unhandled Messages": No se puede encontrar el caso de navegación coincidente del ID de vista '/articuloEdicion.xhtml' para la acción {1}' con el resultado '{2}'; no se guarda nada | 2026-12-15 |
| E-08 | Edición (alta) | Texto con apóstrofo | Coincide (deducción corregida, P1) | {'txtClave': 'PRU0008', 'txtNombre': "O'Reilly"} → sigue en "insertar artículo" con lo escrito; lista "Unhandled Messages": No se puede encontrar el caso de navegación coincidente del ID de vista '/articuloEdicion.xhtml' para la acción {1}' con el resultado '{2}'; no se guarda nada | 2026-12-15 |
| E-09 | Catálogo → Edición | "Modificar" en SW00002 | Coincide | "modificar artículo" con SW00002, clave deshabilitada, fecha 2008-03-15, precio '5.000', existencia 13, botón Modificar | 2026-12-15 |
| E-10 | Edición (cambio) | Guardar sin cambios | Coincide | guardar sin cambios → catálogo; fecha 2008-03-15 → 2008-03-15 (se conserva con la JVM en UTC−6: modificar() suma un día a la medianoche GMT leída); el resto de la fila, idéntico (md5) | 2026-12-15 |
| E-11 | Edición (cambio) | Guardar con existencia 0 | Coincide (deducción corregida, P1) | SW00001 {'txtExistencia': '0'} → sigue en "modificar artículo"; lista "Unhandled Messages": No se puede encontrar el caso de navegación coincidente del ID de vista '/articuloEdicion.xhtml' para la acción {1}' con el resultado '{2}'; la fila no cambia | 2026-12-15 |
| E-12 | Catálogo → Edición | "Modificar" en AutoCAD (SW00003) y guardar | Coincide (deducción corregida, P1) | SW00003 sin cambios → sigue en "modificar artículo"; lista "Unhandled Messages": No se puede encontrar el caso de navegación coincidente del ID de vista '/articuloEdicion.xhtml' para la acción {1}' con el resultado '{2}'; la fila no cambia | 2026-12-15 |
| E-13 | Edición (cambio) | Validador de fecha | Coincide (deducción precisada) | 1999-01-02 → aceptada y guardada (1999-01-02); 10000-01-01 → aceptada y guardada (10000-01-01), porque en UTC−6 el validador ve 9999-12-31; 10000-01-02 → rechazada por ValidarFechaSalida (fecha incorrecta) | 2026-12-15 |
| E-14 | Catálogo → Edición | "Eliminar" en SW00004 | Coincide | "eliminar artículo" de solo lectura (10 campos deshabilitados) con SW00004, fecha 2010-07-21 (patrón YYYY, correcta fuera de fin de diciembre), botón Eliminar | 2026-12-15 |
| E-15 | Edición (baja) | Confirmar "Eliminar" | Coincide | Eliminar → catálogo sin SW00004 (4 artículos); en la base bajalogica = 1 (baja lógica) | 2026-12-15 |
| E-16 | Edición → Catálogo → Edición | Abandonar un cambio y elegir otro artículo | Coincide | Modificar SW00001, menú Consultar catálogo, Modificar SW00002 → el formulario muestra SW00001 (Office 2010): oEdicion conserva el artículo anterior (F3) | 2026-12-15 |
| A-01 | Edición | Abrir por URL **sin sesión** | Coincide | GET sin sesión → 200, "Sección restringida" con el enlace "Menú principal"; título " artículo" (ope vacío); sin formulario | 2026-12-15 |
| A-02 | Edición | Abrir por URL como administrador, sin operación | Coincide | GET con sesión de admin recién iniciada → 200, "No existe el artículo", sin formulario | 2026-12-15 |
| A-03 | Edición | Abrir por URL como administrador tras una edición abandonada | Coincide | tras abandonar "Modificar" en SW00001, GET por URL → formulario "modificar artículo" con SW00001 | 2026-12-15 |
| A-04 | Cualquiera | Pedir la vista **sin `/faces/`** | Coincide (P3 resuelto) | GET /proyectoUII/articuloEdicion.xhtml → 200, Content-Type application/xhtml+xml; el cuerpo es el fuente XHTML sin procesar (13816 caracteres, con <ui:composition> y las expresiones #{...}) (S6) | 2026-12-15 |
| A-05 | — | Pedir un recurso protegido | Coincide | GET /proyectoUII/WEB-INF/web.xml → 404 | 2026-12-15 |
| A-06 | Cualquiera | *Postback* tras 30 minutos de inactividad | Coincide (P2 resuelto) | postback sin la cookie de sesión → 500, página de error de Mojarra en Development (título "Error - viewId:/consultarCatalogo.xhtml - No se pudo restablecer la vista /consultarCatalogo.xhtml.") con jakarta.faces.application.ViewExpiredException y su detalle; también en server.log | 2026-12-15 |

Ejecuciones de `herramientas/verificar_flujos.py` el 2026-12-15 en el entorno E1:

| Ejecución | WAR | Coinciden | Difieren | No alcanzable | Código de salida |
|---|---|---|---|---|---|
| 1 (tarea 2.12b) | commit `7cb77df` | 14 (7 con la deducción corregida, apartado 5) | 3: C-01 y C-03 (D1), O-01 (D2) | 1 (C-04) | 1 |
| 2 (tarea 2.12b-2, tras D1 y D2) | commit `719f35b` | 16 | 0 | 1 (C-04) | 0 |
| 3 (tarea 2.12c, todos los grupos: N, C, L, O, E y A) | commit `719f35b` | 38 | 0 | 1 (C-04) | 0 |
| 4 (tarea 2.12c, `--base-caida`, PostgreSQL detenido por el autor) | commit `719f35b` | 2 (C-05 y L-09) | 0 | — | 0 |

La tabla muestra la ejecución 3 (y la 4 para C-05 y L-09). Resultado final de la matriz en el entorno E1: **40 coinciden, 0 difieren y 1 no es alcanzable** (C-04, ningún cliente puede iniciar sesión con los datos del script, F8). En la 2.12b-fix-1 el script empezó a comprobar las imágenes también en N-01 (raíz y `/faces/index.xhtml`), N-03 y L-01; antes del arreglo, ese control negativo detectó D1 en esos tres flujos.

## 4. Diferencias con el original (corregidas)

### D1. Las imágenes con ruta relativa no se sirven bajo `/faces/` (afecta a C-01, C-03 y a todas las páginas pedidas bajo `/faces/`)

- **Observado:** las vistas usan rutas relativas para las imágenes: 25 referencias en 9 archivos, como `h:graphicImage url="imagenes/#{oArt.imagen}.jpg"` o `url="images/img51.jpg"`. Si la página se pide como `/proyectoUII/faces/consultarCatalogo.xhtml`, el navegador pide la imagen a `/proyectoUII/faces/imagenes/SW00001.jpg`, que atiende el `FacesServlet` y responde **500**: `ViewHandlingStrategyNotFoundException: Strategy not found for viewId: /imagenes/SW00001.jpg`. En la verificación se rompieron 15 de 15 imágenes en el catálogo, 11 de 11 en `login` y 8 de 8 en `faces/index.xhtml`. Solo funcionan en la raíz `/proyectoUII/` (la página de bienvenida se sirve por *forward*, así que la URL no lleva `/faces/`) o pidiéndolas sin `/faces/` (`/proyectoUII/imagenes/SW00001.jpg` responde 200, `image/jpeg`). Cada imagen fallida deja una entrada `FATAL` en `server.log`: 192 durante esta ejecución.
- **Original (deducido del bytecode de Mojarra 2.1.1, no ejecutado):** `com.sun.faces.application.view.JspViewHandlingStrategy.handlesViewId` devuelve siempre `true`. Una ruta bajo `/faces/` que no es Facelets la atiende la estrategia JSP, que reenvía la petición al recurso real y lo sirve. Faces 4.0 eliminó el soporte de JSP, y con él esa estrategia.
- **Causa:** el cambio de JSF 2.1 a Faces 4.0, no el código de la aplicación.
- **Corrección:** rutas absolutas (`url="/imagenes/..."`) en las 20 etiquetas `h:graphicImage` de las 6 vistas en uso, commit `ce9f8de`, `fix(migracion)`. El detalle y por qué es equivalente están en `docs/decisiones.md`, D-016. **Verificado** en la ejecución 2: todas las imágenes responden 200 (8 en inicio, 11 en login y 15 en el catálogo; 12 en la página de edición) y `server.log` ya no tiene entradas `FATAL`.

### D2. La página que se dibuja después del logout sigue mostrando la sesión (O-01)

- **Observado:** "Logout" invalida la sesión (el `JSESSIONID` cambia) y devuelve `index`, pero la página que se dibuja en esa misma respuesta sigue mostrando "Logout" y "Bienvenido admin". La petición siguiente ya muestra "Login" y `login.xhtml` vuelve a pedir usuario y contraseña.
- **Original (deducido):** con los beans gestionados de JSF 2.1, `oIdentificado` era un atributo de la sesión. Tras `invalidate()`, al evaluar `#{oIdentificado}` se crea una sesión nueva con un `Identificado` vacío, y el menú muestra "Login" (resultado esperado de O-01).
- **Causa:** el cambio a CDI (tarea 2.4). Según la especificación de CDI, el contexto de sesión se destruye "al final de la petición en la que se llamó a `invalidate()`". Mientras se dibuja `index`, `oIdentificado` sigue siendo el bean con el usuario.
- **Corrección:** `oIdentificado.setUsuario(null)` antes de `session.invalidate()` en `LoginJB.logout()`, commit `719f35b`, `fix(migracion)`. El detalle y por qué es equivalente están en `docs/decisiones.md`, D-017. **Verificado** en la ejecución 2: tras el logout, el menú muestra "Login" y el `JSESSIONID` es nuevo. Un nuevo login en el mismo navegador funciona.

## 5. Deducciones del diagnóstico corregidas al ejecutar

| Tema | Lo que decía el diagnóstico | Lo observado | Por qué coincide con el original |
|---|---|---|---|
| P1: mensajes sin `h:messages` (L-02 a L-08) | "sin mensaje visible" | Con `PROJECT_STAGE=Development`, Mojarra añade al final del `body` una lista `<ul id="jakarta_faces_developmentstage_messages" title="Project Stage[Development]: Unhandled Messages">` con los mensajes en rojo: los de validación (L-05 a L-08) y, en los login fallidos (L-02 a L-04), el de navegación sin coincidencia para el resultado `failure` | Mojarra 2.1.1 (`jsf-impl.jar` del original) tiene lo mismo: `RenderKitUtils` con `javax_faces_developmentstage_messages`, "Project Stage[" y "Unhandled Messages", y `NavigationHandlerImpl` llama a `addMessage` si `development` es verdadero |
| Texto del mensaje de navegación | (no previsto) | "No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml' para la acción {1}' con el resultado '{2}'", con `{1}` y `{2}` sin sustituir | El `Messages_es.properties` de Mojarra 2.1.1 tiene la misma cadena con el mismo error de comillas (`'{1}''`) |
| Formato del precio (C-01) | "depende del *locale* del navegador o de la JVM" | `3.000,00 $` (con espacio de no separación), igual con `Accept-Language` `es-MX`, `en-US` o sin la cabecera. Sin `faces-config.xml` no hay *locales* declarados y Faces usa la región de la JVM (`es_ES`) | Mismo mecanismo. El formato del original dependía de la región de su JVM, que no se puede determinar |
| `;jsessionid` en la URL (N-02, N-03, L-01) | (no previsto) | En la primera respuesta de una sesión nueva, los enlaces y la acción de los formularios llevan `;jsessionid=…`, porque el contenedor aún no sabe si el navegador acepta cookies | Es el comportamiento estándar de la reescritura de URL de los contenedores de servlets. Sin ejecutar el original no se puede comparar |
| Avisos en `server.log` | (no previsto) | 2 entradas `SEVERE` al construir `login.xhtml`: `rendered="${!oIdentificado.identificado}" Unhandled by MetaTagHandler for type jakarta.faces.validator.LengthValidator` (`login.xhtml:23` y `:28`, el atributo `rendered` de `f:validateLength`) | La misma comprobación existe en Mojarra 2.1.1 (`MetaRulesetImpl`: "Unhandled by MetaTagHandler for type") |
| P1 en la edición (E-03 a E-08, E-11, E-12) y en L-09 | "sin mensaje visible" | La misma lista "Unhandled Messages": errores de `required` y de conversión (E-03 a E-05) y el mensaje de navegación sin coincidencia para `/articuloEdicion.xhtml` o `/login.xhtml` cuando `almacena()` o `login()` devuelven `error` (E-06 a E-08, E-11, E-12, L-09) | El mismo mecanismo de Mojarra 2.1.1 de la fila P1 |
| Formulario de alta vacío (E-01) | "formulario vacío" | Vacío salvo precio `0.0` y existencia `0` | `precio` y `existencia` son `float` e `int` primitivos en `Articulo`; el valor por omisión se dibuja igual en JSF 2.1 |
| Fecha del alta (E-02, nota 1) | Con UTC−6 se guarda `2011-12-31` | Se guarda `2012-01-01` y el catálogo la muestra así | El patrón `YYYY` lee el primer día de la semana 1 del año de semana **según la región de la vista**. Con `es_ES` (lunes, mínimo 4 días), `2012-05-20` pasa a `2012-01-02T00:00Z` y, en UTC−6, se guarda `2012-01-01`. El diagnóstico usó las reglas de EE. UU. (domingo, mínimo 1 día), que dan `2011-12-31`. Comprobado aparte con `SimpleDateFormat` en JDK 17 (`es_ES` → `2012-01-01`; `es_MX` y `en_US` → `2011-12-31`). Mismo mecanismo que el original: el resultado depende de la región y de la zona horaria del servidor, que en 2012 no se pueden determinar |
| Validador de fecha (E-13, F7) | "nunca rechaza" | Acepta `1999-01-02` y también `10000-01-01`, que guarda como año 10000; rechaza `10000-01-02` con "fecha incorrecta" | `f:convertDateTime` lee la fecha a medianoche GMT y el validador la formatea en la zona de la JVM: en UTC−6, `10000-01-01` se ve como `9999-12-31`. Solo los años de 5 cifras ya en hora local se rechazan (pruebas unitarias de la 2.10, D-012). El código del validador es el mismo del original |
| P2: sesión expirada (A-06) | "página de error del servidor, con detalle" | 500 con la página de error de Mojarra en *Development*: título "Error - viewId:/consultarCatalogo.xhtml - No se pudo restablecer la vista /consultarCatalogo.xhtml.", con `jakarta.faces.application.ViewExpiredException` y su detalle. También queda en `server.log` como `FATAL`. La expiración se simuló borrando la cookie de sesión antes del *postback*: para el servidor, la sesión ya no existe, igual que al caducar | Mismo mecanismo (`ViewExpiredException`); en el original la clase era `javax.faces.application.ViewExpiredException` |
| P3: vista sin `/faces/` (A-04) | "fuente XHTML sin procesar" | 200, `Content-Type: application/xhtml+xml`, con el fuente completo (13 816 caracteres, con `<ui:composition>` y las expresiones `#{...}`) | Lo sirve el servlet por omisión del contenedor, igual que en 2012. Hallazgo S6; no se corrige en la fase 2 |
| Trazas de `printStackTrace()` (E-01, E-07, E-08, C-05, L-09) | "con la traza en el registro" | Las excepciones ocurren (la página muestra su efecto), pero sus trazas no llegan a `server.log`. El proceso del dominio escribe `System.err` en una tubería que no lee ningún proceso, aunque `logging.properties` tiene `redirectStandardStreams=true` | Es cómo se arrancó el servidor, no la aplicación: el código sigue llamando a `e.printStackTrace()` como en 2012. En otro arranque (por ejemplo, `asadmin start-domain --verbose`) las trazas saldrían por la consola |

## 6. Cómo repetir la verificación

```bash
# Todos los flujos salvo la base caída, incluido el grupo F de la v2.1 (la base debe estar como la deja docs/03)
python3 herramientas/verificar_flujos.py --base http://localhost:8080/proyectoUII \
    --registro ~/servidores/glassfish-7.1.1/glassfish7/glassfish/domains/domain1/logs/server.log
# Con PostgreSQL detenido (sudo systemctl stop postgresql): C-05 y L-09
python3 herramientas/verificar_flujos.py --base-caida
```

- El script solo usa la biblioteca estándar de Python 3 y `psql`, y envía `Accept-Language: es-MX`.
- **C-02** cambia de forma temporal la fecha de `SW00004` con `psql` como `usrtiendasw` y la restaura al terminar.
- **Flujos E:** antes de ejecutarlos, el script comprueba que la tabla `articulo` está como la deja `llenado.sql` (4 artículos, ninguno dado de baja) y guarda una copia con `\copy`. Al terminar la restaura y comprueba que queda idéntica (en la ejecución 3: "idéntica a la copia previa"; además, el md5 del volcado en UTF-8 coincide con el tomado antes de empezar la 2.12c).
- **`--base-caida`:** solo ejecuta C-05 y L-09, después de comprobar que PostgreSQL no responde.
- **Fechas esperadas (E-02, E-10, E-13):** están calculadas para el entorno E1 (región `es_ES` y JVM en UTC−6).
- **Código de salida:** 1 si algún flujo difiere.

## 7. Funcionalidad nueva (v2.1): filtro y paginación del catálogo

Rama `feature/filtrado-paginacion` (tareas 3.1 a 3.4). Entorno E1 con el WAR construido desde el contenido del commit `6c9f7ba` (`mvn -B clean verify`: 49 pruebas unitarias y 40 de integración, 0 fallos) y desplegado con `asadmin deploy --force=true`. Los flujos F no vienen del diagnóstico: el resultado esperado es el diseño aprobado por el autor (`docs/decisiones.md`, D-022 a D-024).

| ID | Flujo | Estado | Resultado observado | Fecha |
|---|---|---|---|---|
| F-01 | Catálogo sin filtro | Coincide | sin filtro, tamaño 5 por omisión → ['SW00001', 'SW00002', 'SW00003', 'SW00004']; "Artículos encontrados: 4. Página 1 de 1"; Anterior desactivado, Siguiente desactivado; orden por clave | 2026-12-15 |
| F-02 | Filtrar por nombre, marca o categoría | Coincide | formulario: nombre "OFFICE" → ['SW00001']; marca "micro" → ['SW00001', 'SW00002']; categoría "desarrollo" → ['SW00003'] (contiene, sin distinguir mayúsculas) | 2026-12-15 |
| F-03 | Combinar filtros | Coincide | nombre "windows" + marca "microsoft" → ['SW00002']; nombre "windows" + marca "autodesk" → ninguno (los filtros se combinan con AND) | 2026-12-15 |
| F-04 | Filtro sin resultados | Coincide | nombre "zzz" → ninguno; "Artículos encontrados: 0. Página 1 de 1"; Anterior desactivado, Siguiente desactivado; "No hay artículos que coincidan" | 2026-12-15 |
| F-05 | Recorrer las páginas (tamaño 2) | Coincide | tamaño 2: primera página ['SW00001', 'SW00002'] (solo Siguiente); Siguiente → última ['SW00003', 'SW00004'] (solo Anterior); Anterior → ['SW00001', 'SW00002'] | 2026-12-15 |
| F-06 | Página fuera de rango y tamaño no permitido | Coincide | ?pagina=99 → página 2 (última); ?pagina=abc → página 1; ?tam=3 (no permitido) → tamaño 5; sin errores ni mensajes | 2026-12-15 |
| F-07 | Cambiar el filtro vuelve a la página 1 | Coincide | desde la página 2 (tamaño 2), filtrar por marca "micro" → página 1 (el formulario no envía "pagina") | 2026-12-15 |
| F-08 | Caracteres especiales (%, _, ', \, acentos) y escape | Coincide | nombre % _ ' x' or '1'='1 \ → 0 resultados cada uno, sin error (se buscan tal cual: ningún nombre los contiene); categoría "ofimática" → ['SW00001']; <b>"x vuelve escapado en el campo | 2026-12-15 |
| F-09 | Solo artículos activos (bajalogica = 0) | Coincide | con SW00002 dado de baja (cambio temporal, restaurado a 0): total 3, primera página de 2 → ['SW00001', 'SW00003']; nombre "windows" → ninguno | 2026-12-15 |
| F-10 | Permisos y postback con filtro | Coincide | sin sesión, con filtro: sin botones de edición; admin con filtro (nombre windows, marca micro): Modificar en la fila 1 abre SW00002 (los campos ocultos llevan el filtro en el postback) | 2026-12-15 |

**Ejecución 5** (tarea 3.4, `python3 herramientas/verificar_flujos.py --registro …/server.log`, todos los grupos N, C, L, O, E, A y F): **48 coinciden, 0 difieren, 1 no alcanzable (C-04)**, código de salida 0. En `server.log` solo están las 2 entradas `FATAL` de A-06. Así que la funcionalidad nueva no cambia ningún flujo de la matriz original. La única adaptación del script es que C-01 ("sin botones") mira ahora solo el formulario `articulos`, porque el formulario público de filtro tiene el botón "Filtrar".

**Notas:**
- **Con la base caída** (C-05 y L-09) no se volvió a ejecutar en esta tarea: habría que detener PostgreSQL otra vez. El comportamiento con la base caída está cubierto por la prueba unitaria `conLaBaseCaidaLaListaEsNullYNoSeMuestraElAviso` (lista en `null`, sin aviso ni paginador) y por la condición `rendered="#{oConsArticulos.consultaCorrecta}"` de la vista.
- **Datos:** la tabla `articulo` queda con los mismos datos que al empezar (volcado ordenado con el mismo md5 `b09e1af7…`). El orden físico cambia por el `UPDATE` que restaura F-09; el catálogo ya no depende de él porque ordena por clave.
- **Limitación documentada:** las mayúsculas acentuadas no se igualan (`OFIMÁTICA` no encuentra `Ofimática`), por la configuración regional `C` de la base LATIN1 (D-022, prueba `lasMayusculasAcentuadasNoSeIgualan`).
