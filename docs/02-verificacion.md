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
| C-05 | Catálogo | Ver con la base caída | Pendiente (2.12c): base caída | | |
| L-01 | Login | Iniciar sesión como administrador | Coincide | POST admin/123456 → 200, se dibuja index con la URL /faces/login.xhtml (forward); menú Inicio, Consultar catálogo, Logout y "Bienvenido admin"; imágenes {200: 8} | 2026-12-15 |
| L-02 | Login | Contraseña incorrecta | Coincide (deducción corregida, P1) | POST 'admin'/'654321' → 200, sigue en login con usuario 'admin', contraseña vacía, lista "Unhandled Messages" de Development: No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml' para la acción {1}' con el resultado '{2}'; sin sesión iniciada | 2026-12-15 |
| L-03 | Login | Iniciar sesión como cliente del script | Coincide (deducción corregida, P1) | POST 'opp026'/'123456' → 200, sigue en login con usuario 'opp026', contraseña vacía, lista "Unhandled Messages" de Development: No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml' para la acción {1}' con el resultado '{2}'; sin sesión iniciada | 2026-12-15 |
| L-04 | Login | Usuario inexistente | Coincide (deducción corregida, P1) | POST 'nadie1'/'123456' → 200, sigue en login con usuario 'nadie1', contraseña vacía, lista "Unhandled Messages" de Development: No se puede encontrar el caso de navegación coincidente del ID de vista '/login.xhtml' para la acción {1}' con el resultado '{2}'; sin sesión iniciada | 2026-12-15 |
| L-05 | Login | Validación: campos vacíos | Coincide (deducción corregida, P1) | POST ''/'' → 200, sigue en login con usuario '', contraseña vacía, lista "Unhandled Messages" de Development: j_idt31:txtCve: Error de validación: se necesita un valor. / j_idt31:txtPwd: Error de validación: se necesita un valor.; sin sesión iniciada | 2026-12-15 |
| L-06 | Login | Validación: usuario corto | Coincide (deducción corregida, P1) | POST 'ad'/'123456' → 200, sigue en login con usuario 'ad', contraseña vacía, lista "Unhandled Messages" de Development: j_idt31:txtCve: Error de validación: el largo es inferior que el mínimo permitido de '3' / nombre incorrecto; sin sesión iniciada | 2026-12-15 |
| L-07 | Login | Validación: caracteres no permitidos | Coincide (deducción corregida, P1) | POST "adm'in"/'123456' → 200, sigue en login con usuario "adm'in", contraseña vacía, lista "Unhandled Messages" de Development: nombre incorrecto; sin sesión iniciada | 2026-12-15 |
| L-08 | Login | Validación: contraseña fuera de rango | Coincide (deducción corregida, P1) | POST 'admin'/'12345' → 200, sigue en login con usuario 'admin', contraseña vacía, lista "Unhandled Messages" de Development: j_idt31:txtPwd: Error de validación: el largo es inferior que el mínimo permitido de '6' / contraseña incorrecta; sin sesión iniciada; POST 'admin'/'1234567890123' → 200, sigue en login con usuario 'admin', contraseña vacía, lista "Unhandled Messages" de Development: j_idt31:txtPwd: Error de validación: el largo es mayor que el máximo permitido de '12' / contraseña incorrecta; sin sesión iniciada | 2026-12-15 |
| L-09 | Login | Base caída | Pendiente (2.12c): base caída | | |
| L-10 | Login | Abrir `login` con sesión iniciada | Coincide | GET login con sesión de admin → "El usuario ya se identificó como admin", sin campos | 2026-12-15 |
| O-01 | Cualquiera | "Logout" en el menú | Coincide (tras corregir D2) | clic en Logout (commandLink) → 200, se dibuja index con menú Inicio, Consultar catálogo, Login; JSESSIONID nuevo; la petición siguiente ya no tiene sesión iniciada (login vuelve a pedir usuario y contraseña) | 2026-12-15 |
| E-01 | Catálogo → Edición | "Agregar" | Pendiente (2.12c) | | |
| E-02 | Edición (alta) | Guardar datos válidos | Pendiente (2.12c) | | |
| E-03 | Edición (alta) | Validación: campo obligatorio vacío | Pendiente (2.12c) | | |
| E-04 | Edición (alta) | Conversión: precio o existencia no numéricos | Pendiente (2.12c) | | |
| E-05 | Edición (alta) | Conversión: fecha con otro formato | Pendiente (2.12c) | | |
| E-06 | Edición (alta) | Precio 0 | Pendiente (2.12c) | | |
| E-07 | Edición (alta) | Clave duplicada | Pendiente (2.12c) | | |
| E-08 | Edición (alta) | Texto con apóstrofo | Pendiente (2.12c) | | |
| E-09 | Catálogo → Edición | "Modificar" en SW00002 | Pendiente (2.12c) | | |
| E-10 | Edición (cambio) | Guardar sin cambios | Pendiente (2.12c) | | |
| E-11 | Edición (cambio) | Guardar con existencia 0 | Pendiente (2.12c) | | |
| E-12 | Catálogo → Edición | "Modificar" en AutoCAD (SW00003) y guardar | Pendiente (2.12c) | | |
| E-13 | Edición (cambio) | Validador de fecha | Pendiente (2.12c) | | |
| E-14 | Catálogo → Edición | "Eliminar" en SW00004 | Pendiente (2.12c) | | |
| E-15 | Edición (baja) | Confirmar "Eliminar" | Pendiente (2.12c) | | |
| E-16 | Edición → Catálogo → Edición | Abandonar un cambio y elegir otro artículo | Pendiente (2.12c) | | |
| A-01 | Edición | Abrir por URL **sin sesión** | Pendiente (2.12c) | | |
| A-02 | Edición | Abrir por URL como administrador, sin operación | Pendiente (2.12c) | | |
| A-03 | Edición | Abrir por URL como administrador tras una edición abandonada | Pendiente (2.12c) | | |
| A-04 | Cualquiera | Pedir la vista **sin `/faces/`** | Pendiente (2.12c) | | |
| A-05 | — | Pedir un recurso protegido | Pendiente (2.12c) | | |
| A-06 | Cualquiera | *Postback* tras 30 minutos de inactividad | Pendiente (2.12c) | | |

Ejecuciones de los flujos N, C, L y O (`python3 herramientas/verificar_flujos.py --grupos N,C,L,O`, el 2026-12-15, entorno E1):

| Ejecución | WAR | Coinciden | Difieren | No alcanzable | Código de salida |
|---|---|---|---|---|---|
| 1 (tarea 2.12b) | commit `7cb77df` | 14 (7 con la deducción corregida, apartado 5) | 3: C-01 y C-03 (D1), O-01 (D2) | 1 (C-04) | 1 |
| 2 (tarea 2.12b-2, tras D1 y D2) | commit `719f35b` | 16 | 0 | 1 (C-04) | 0 |

La tabla muestra la ejecución 2. En la 2.12b-fix-1 el script empezó a comprobar las imágenes también en N-01 (raíz y `/faces/index.xhtml`), N-03 y L-01; antes del arreglo, ese control negativo detectó D1 en esos tres flujos. C-05 y L-09 (base caída) se ejecutan en la 2.12c.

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

## 6. Cómo repetir la verificación

```bash
python3 herramientas/verificar_flujos.py --base http://localhost:8080/proyectoUII --grupos N,C,L,O
```

El script solo usa la biblioteca estándar de Python 3 y `psql`. Envía `Accept-Language: es-MX`. C-02 cambia de forma temporal la fecha de `SW00004` con `psql` como `usrtiendasw` y la restaura al terminar. Termina con código 1 si algún flujo difiere.
