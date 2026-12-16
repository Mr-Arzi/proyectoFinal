# Verificación de la exploración inicial

Tarea 1.1 de la fase 1 (diagnóstico). Base para `docs/01-diagnostico.md`.

## Alcance y método

- **Fuente verificada:** el informe de exploración del 2026-12-15, hecho en una sesión de solo lectura y no versionado, y la tabla "Hechos confirmados" de `CLAUDE.md`.
- **Código revisado:** el del commit `11c97df` (etiqueta `v1.0-original-2012`). Las rutas son relativas a `Proyecto/proyectoUII/` salvo que se indique otra cosa, y los números de línea se contaron con `cat -n`.
- **Lo que se ejecutó:** solo lectura de archivos y comandos de Git de consulta. Además, para comprobar los patrones de fecha, se hizo una prueba aislada de `SimpleDateFormat` en OpenJDK 17.0.21 y Oracle JDK 24.0.1, fuera del proyecto.
- **Lo que no se ejecutó:** la aplicación. No se compiló, no se desplegó y no se conectó a ninguna base de datos.
- **Estados:**
  - **confirmado:** el código dice lo que afirma la exploración.
  - **corregido:** la afirmación tenía un error o se precisó; se indica qué cambia.
  - **no verificable:** requiere ejecutar la aplicación o un dato que no está en el repositorio.

## 1. Las tres verificaciones solicitadas

### 1.1 Exposición del fuente XHTML sin `/faces/` (`web.xml:12-15`)

**Estado: confirmado en el descriptor. La respuesta real del servidor no es verificable sin ejecutar.**

- El `FacesServlet` solo atiende `/faces/*` (`web/WEB-INF/web.xml:12-15`). No hay mapeo `*.xhtml`, ni `<security-constraint>`, ni filtros (`web.xml:1-24` completo).
- Una petición como `/proyectoUII/login.xhtml` no pasa por JSF. La atiende el servlet por omisión del contenedor, que entrega los archivos estáticos de la raíz de la aplicación tal como están. El resultado esperado es el código fuente de la vista, con las expresiones EL, los nombres de beans (`oLogin`, `oEdicion`, `oIdentificado`) y los identificadores de validadores.
- **Qué queda expuesto:** las 7 vistas de `web/` y los JS, CSS e imágenes, que ya son públicos.
- **Qué no queda expuesto:** las plantillas de `WEB-INF/facelets/templates/` (el contenedor nunca sirve `WEB-INF/`), el código Java y las credenciales, que están compiladas en `WEB-INF/classes`.
- Además, `FiltroAcceso` (sin uso) redirige a `"../index.xhtml"` (`src/java/modelo/filtro/FiltroAcceso.java:27`), una ruta sin `/faces/`. Si se activara, enviaría al usuario precisamente a esa URL.
- **Impacto en la migración:** `CLAUDE.md` pide conservar `/faces/*` en la tarea 2.6. Con eso, la exposición se mantiene en la versión migrada. Hay que comprobarla en el despliegue (tarea 2.12) y decidir si se corrige.

### 1.2 `c:if` dentro de `h:dataTable` (`consultarCatalogo.xhtml:48`)

**Estado: corregido (precisado). Deducido del código, no ejecutado.**

La exploración decía que "se evalúa sin la fila; hay que probarlo". El comportamiento exacto es este:

1. JSTL se evalúa cuando se **construye** el árbol de componentes. En ese momento la variable `oArt` del `h:dataTable` (línea 18) aún no existe.
2. `#{!oArt.publicado}` se evalúa así: `oArt` es `null`, entonces `oArt.publicado` es `null`, y `!null` es `true` (EL convierte `null` en `false`). Por eso el `c:if` siempre incluye su contenido.
3. El filtrado real lo hace `rendered="#{!oArt.publicado}"` en el `h:outputText` de la línea 49, que sí se evalúa por fila al **dibujar** la tabla. La leyenda "El producto aún no sale a la venta" solo aparece en los artículos con fecha futura. **El resultado visible es correcto por accidente.**
4. Efecto secundario: el `<br/><p>…</p>` de la línea 49 es marcado estático y se emite en **todas** las filas, vacío cuando el artículo ya está publicado.
5. Ocurre lo mismo con los `id` que llevan EL (`nCantidad#{oArt.clave}`, `hClave…`, `checkbox…`, líneas 59, 61 y 62). Se evalúan al construir el árbol y quedan como `nCantidad`, `hClave` y `checkbox`. JSF agrega el índice de fila, así que no hay ids duplicados. Los atributos `name` de las líneas 61 y 62 no pertenecen a esos componentes y no se emiten en el HTML.
6. Los `c:choose` de las líneas 52 a 85 usan `oIdentificado`, que es de sesión y sí existe al construir el árbol, así que funcionan como se espera. Las ramas del cliente (líneas 55 a 66) no se pueden alcanzar con los datos del script (ver B4).

Hay que confirmarlo en Faces 4 durante la tarea 2.12. La semántica de EL para `null` no cambió.

### 1.3 Comportamiento exacto de `LoginJB.java:33-36`

**Estado: corregido (precisado). Deducido del código, no ejecutado.**

Flujo completo de `login()` (`src/java/modelo/jbs/LoginJB.java:23-55`):

1. Crea un `Cliente` (línea 25) y busca la clave y la contraseña con `tipo=1`, haciendo `natural join` con `cliente` (`Cliente.java:38-42`).
2. Si lo encuentra (líneas 33 a 36):
   - Línea 33: crea un `Identificado` **con `new`, fuera del contenedor**.
   - Línea 34: le asigna el `Cliente`.
   - Línea 35: obtiene la sesión **existente** con `getSession(false)`.
   - Línea 36: la guarda con `session.setAttribute("oIdentificado", …)`.
3. Si no lo encuentra, repite el intento con un `Usuario` y `tipo=0` (administrador) en las líneas 38 a 45, con el mismo mecanismo.
4. Si ninguno coincide, el resultado es `"failure"` (línea 47). Si hay una excepción, el resultado es `"error"` (línea 51). Ninguno de los dos tiene vista (ver F6).

**Por qué funciona en el original:** en JSF 2.1, un bean `@ManagedBean @SessionScoped` se guarda como atributo de sesión con su nombre. Así, `setAttribute("oIdentificado", …)` **reemplaza** la instancia que JSF ya había creado. `menu.xhtml:24` evalúa `oIdentificado.identificado` al construir cada vista, de modo que la sesión y el bean existen antes del login. Las vistas siguientes resuelven `#{oIdentificado}` y obtienen el objeto que se creó a mano. Por la misma razón, `getSession(false)` no devuelve `null` en la práctica. El caso `null` provocaría una `NullPointerException` capturada, con resultado `"error"`.

**Por qué falla con CDI si solo se cambian las anotaciones:** un bean `@Named("oIdentificado") @SessionScoped` de CDI no se guarda en el atributo `oIdentificado`. El *resolver* de EL de CDI encuentra primero la instancia contextual, y el atributo puesto a mano se ignora. Después del login, `#{oIdentificado.identificado}` seguiría siendo `false`. Esto confirma el riesgo señalado por la exploración y justifica el `@Inject` de la tarea 2.4.

Otros efectos:

- El `Identificado` guarda el `Usuario` con su contraseña en claro (`Usuario.java:47`, `Cliente.java:59`).
- El identificador de sesión no cambia al iniciar sesión (líneas 35-36 y 44-45). Servlet 3.0 no tiene `changeSessionId()` y el código tampoco invalida la sesión para crear otra.

## 2. Afirmaciones de la exploración

### Estructura y construcción

| # | Afirmación | Referencia | Estado | Evidencia |
|---|---|---|---|---|
| E1 | Ant de NetBeans 7.2 | `nbproject/private/private.properties:1,4` | confirmado | Rutas `NetBeans\7.2` |
| E2 | Java 1.6; clases versión 50 | `nbproject/project.properties:48-49, 70` | confirmado | `javac.source/target=1.6`, `platform.active=JDK_1.6`; *major* 50 en `build/.../Articulo.class` y `LoginJB.class` |
| E3 | Plataforma Java EE 6 Web | `project.properties:34` | confirmado | `j2ee.platform=1.6-web` |
| E4 | Tomcat 7.0.27 | `private.properties:2`, `project.properties:36` | confirmado | |
| E5 | Los JAR solo están en `build/` y `dist/` | — | confirmado | `web/` no tiene ningún `.jar`; `lib.dir` apunta a `web/WEB-INF/lib` (`project.properties:67`), que no existe |
| E6 | El WAR de `dist/` está desactualizado | — | confirmado | El WAR es del 2012-10-15 17:05 y hay fuentes modificados hasta las 22:29. El WAR difiere en `articuloEdicion`, `consultarCatalogo` y `login`, trae un `consultaArticulo.xhtml` que ya no existe, y sus clases difieren de las de `build/` |
| E7 | Las vistas de `build/` coinciden con `web/` | — | confirmado | `diff -rq web build/web` sin diferencias (sin contar clases, JAR y MANIFEST) |
| E8 | Bibliotecas `libs.*` de NetBeans sin definición en el proyecto | `project.properties:38-41` | confirmado | Se definen en el IDE de la máquina original |
| E9 | No hay pruebas | — | confirmado | `test.src.dir=test` (`project.properties:81`), pero la carpeta no existe |

### Dependencias

| # | Afirmación | Estado | Evidencia |
|---|---|---|---|
| D1 | `jsf-api` y `jsf-impl`: Mojarra 2.1.1 | confirmado | Manifiesto: `Implementation-Version: 2.1.1-FCS`, compilación 20110408 |
| D2 | `jstl.jar` 1.1.2 (API) y `standard.jar` 1.1.2 (Apache) | confirmado | Manifiestos |
| D3 | Driver PostgreSQL 9.1-901 | confirmado | Nombre del archivo; el manifiesto no trae versión |
| D4 | Sin PrimeFaces, RichFaces ni ICEfaces | confirmado | Solo hay 5 JAR |
| D5 | El servidor aportaba Servlet, JSP y EL | confirmado | `project.properties:35` |

### Código Java y `javax.*`

| # | Afirmación | Referencia | Estado |
|---|---|---|---|
| J1 | 4 beans: `oConsArticulos` (request), `oEdicion` (session), `oIdentificado` (session), `oLogin` (request) | `ConsultaArticulos.java:7-8`, `EdicionArticulo.java:7-8`, `Identificado.java:9-10`, `LoginJB.java:11-12` | confirmado |
| J2 | 3 validadores; nombre de 3 a 20 y contraseña de 6 a 12 caracteres alfanuméricos | `ValidarUsuarioNombre.java:12,20`, `ValidarUsuarioPsswd.java:12,20`, `ValidarFechaSalida.java:12` | confirmado |
| J3 | Sin `faces-config.xml` ni `@ManagedProperty` | — | confirmado |
| J4 | `FiltroAcceso` no está registrado | `web.xml` sin `<filter>`; la clase no tiene `@WebFilter` | confirmado |
| J5 | `Usuario` filtra `tipo=0` y `Cliente` filtra `tipo=1` | `Usuario.java:30`, `Cliente.java:42` | confirmado |
| X1 | 30 imports `javax.*`: 27 de `faces` y 3 de `servlet`, con el reparto por archivo indicado | — | confirmado (`grep`): `LoginJB` 4 (3 + 1), `FiltroAcceso` 2 con comodín, 6 en cada validador y 2 en cada uno de los otros 3 beans |
| X2 | 2 referencias `javax` en `web.xml` | `web.xml:4, 9` | confirmado |
| X3 | Ninguna API `javax` del JDK; tampoco JAXB ni reflexión | — | confirmado |

### Descriptores y vistas

| # | Afirmación | Referencia | Estado |
|---|---|---|---|
| W1 | `web.xml` Servlet 3.0, `/faces/*`, sesión de 30 min, `PROJECT_STAGE=Development`, sin filtros | `web.xml:2, 12-15, 16-20, 3-6` | confirmado |
| W2 | `context.xml` con `path="/proyectoUII"` | `web/META-INF/context.xml:2` | confirmado |
| W3 | No existen `faces-config.xml`, `persistence.xml`, `beans.xml`, `sun-web.xml` ni `glassfish-web.xml` | — | confirmado |
| V1 | Namespaces `java.sun.com` por vista y plantilla, según la tabla de la exploración | líneas 3-7 de cada archivo | confirmado: coinciden los 16 archivos |
| V2 | La plantilla `login.xhtml` no se usa | `right.xhtml:7` (include comentado) | confirmado |
| V3 | `registrarCliente.xhtml` no tiene enlace y está incompleta | `menu.xhtml:11-19` (comentado); `registrarCliente.xhtml:53-54` | confirmado: `action="clienteRegistrado"` no tiene vista, y `onclick` llama a `validar()` aunque ninguna vista incluye `<script>` |
| V4 | `consultarCatalogo_2` usa `cveArticulo`, que no existe | `consultarCatalogo_2.xhtml:69, 74` | confirmado; además usa `action="usuarioEdicion"` (líneas 67 y 72), que tampoco existe |
| V5 | `consultarCatalogo_1` es una maqueta estática | `consultarCatalogo_1.xhtml:15` | confirmado: `<form action="compraRealizada.html">` sin EL |

### Base de datos

Rutas relativas a `Proyecto/script/`.

| # | Afirmación | Referencia | Estado | Evidencia |
|---|---|---|---|---|
| B1 | URL, usuario y contraseña fijos en el código | `src/java/modelo/AccesoDatos.java:26-28` | confirmado | |
| B2 | Las mismas credenciales en el script | `creacion.sql:1-3, 63` | confirmado | |
| B3 | `admin` y `opp026` con contraseña `123456` | `llenado.sql:89-90` | confirmado | |
| B4 | El cliente `opp` no tiene fila en `usuario`; ningún cliente puede iniciar sesión | `llenado.sql:94`, `creacion.sql:58` | confirmado (deducido) | La FK rechaza el `INSERT`. `opp026` (`tipo=1`) no tiene fila en `cliente`, así que el `natural join` de `Cliente.java:39` no devuelve nada, y `Usuario.java:30` exige `tipo=0`. El resultado es `"failure"` |
| B5 | Sin `CREATE INDEX` | `creacion.sql` | confirmado | Solo los índices de las llaves primarias |
| B6 | `llenado.sql` en ISO-8859-1 | — | confirmado | `creacion.sql` es ASCII |
| B7 | Base `LATIN1` | `creacion.sql:4` | confirmado | Está **dentro de un comentario** (líneas 1-5): el script no crea la base |
| B8 | El diagrama ER no coincide con el script | `Proyecto/imagenes/Diagrama Entidad - Relación1.jpg` | confirmado | `requisitosHW/SW` son `varchar(200)` y `descripcion` es `varchar(255)` en el diagrama, frente a `text`; `correoE` es `varchar(20)` frente a `varchar(60)`. Más diferencias en N3 |
| B9 | `DriverManager`, una conexión por operación | `AccesoDatos.java:38-39`; `Articulo`, `Usuario` y `Cliente` | confirmado | Cada método crea `AccesoDatos`, conecta y desconecta |

### Seguridad

| # | Afirmación | Referencia | Estado |
|---|---|---|---|
| S1 | SQL concatenado en el login; los validadores lo mitigan | `Usuario.java:26-30`, `Cliente.java:38-42`; `login.xhtml:24, 29` | confirmado: solo se aceptan caracteres alfanuméricos |
| S2 | SQL concatenado en artículos | `Articulo.java:113, 168-175, 222-228, 262` | confirmado |
| S3 | SQL concatenado en las altas sin uso | `Usuario.java:63-64`, `Cliente.java:81-89` | confirmado |
| S4 | Contraseñas en texto plano, también en la sesión | `creacion.sql:52`; `Usuario.java:47`, `LoginJB.java:34` | confirmado |
| S5 | Exposición del fuente XHTML | `web.xml:12-15` | ver 1.1 |
| S6 | La sesión no cambia de ID al iniciar sesión | `LoginJB.java:35` | **corregido:** son las líneas 35-36 y 44-45 (ver 1.3) |
| S7 | `PROJECT_STAGE=Development` | `web.xml:3-6` | confirmado |

### Errores funcionales

| # | Afirmación | Referencia | Estado y evidencia |
|---|---|---|---|
| F1 | Patrón `YYYY` en el alta y la baja | `articuloEdicion.xhtml:101 y 149` | **corregido:** son las líneas **100** (baja) y **148** (alta). Prueba aislada en JDK 17 y 24, con zona GMT como `f:convertDateTime`: al **leer** con `YYYY-MM-dd`, cualquier fecha de 2012 queda como `2012-01-01` porque se pierden mes y día. Al **mostrar** (baja, línea 100), `2012-12-31` aparece como `2013-12-31`. El cambio (línea 52) y el catálogo (`consultarCatalogo.xhtml:46`) usan `yyy-MM-dd`, que funciona bien. En Java 6, `Y` no era un carácter válido del patrón. Qué hacía el original depende del JDK con que corría Tomcat: **no verificable** |
| F2 | El cambio suma un día; el alta no | `Articulo.java:215-220` | confirmado. Además imprime en consola (líneas 215 y 220). Posible causa: `f:convertDateTime` usa GMT por omisión y `Articulo` formatea con la zona de la JVM. La zona del servidor original **no se puede determinar** |
| F3 | `oEdicion` conserva el artículo anterior | `EdicionArticulo.java:41-50` | confirmado. Solo se reinicia en `almacena()` (líneas 28-30), no cuando salta una excepción. "Agregar" (`consultarCatalogo.xhtml:98-100`) no limpia `claveArticulo` |
| F4 | No se puede modificar un artículo con existencia 0 | `Articulo.java:207` | confirmado: lanza una excepción y `almacena()` devuelve `"error"` (`EdicionArticulo.java:31-32`). AutoCAD tiene existencia 0 (`llenado.sql:52`) |
| F5 | `clave` en lugar de `nombre`; rango con `&&` siempre falso | `Articulo.java:156, 212` | confirmado |
| F6 | `"failure"` y `"error"` sin vista ni mensaje | `EdicionArticulo.java:27, 32`; `LoginJB.java:47, 51` | confirmado que no existen esas vistas ni `faces-config.xml`, y que **ninguna vista tiene `h:messages`**. Qué ve el usuario (Mojarra en *Development* encola un aviso de navegación) es **no verificable** sin ejecutar |
| F7 | El registro de clientes no funciona | `registrarCliente.xhtml:53-54`, `Cliente.java:81-89` | confirmado: `tipo=1` dentro de `VALUES` (línea 83), 8 valores para 7 columnas en `cliente` (líneas 84-88), y `begin;`/`commit;` dentro de una transacción manual |
| F8 | `consultarCatalogo_2` usa `cveArticulo` | líneas 69 y 74 | confirmado |
| F9 | Fechas raras: AutoCAD `1012-03-24`, Office `2015-03-15` | `llenado.sql:49, 8` | confirmado |
| F10 | El validador de fecha nunca rechaza en la práctica | `ValidarFechaSalida.java:18-22` | confirmado: formatea un `Date` ya convertido y solo fallaría con años de 5 dígitos. Solo se usa en el cambio (`articuloEdicion.xhtml:51`), no en el alta |

### Java 17 y Jakarta

| # | Afirmación | Referencia | Estado |
|---|---|---|---|
| K1 | `finalize()` obsoleto y marcado para eliminación | `AccesoDatos.java:56-60` | **corregido:** en JDK 17 solo está obsoleto (desde Java 9). La marca de eliminación llegó en JDK 18 (JEP 421). Se reemplaza igual |
| K2 | `new Float/Long/Integer/Double(...)` | `AccesoDatos.java:153, 161, 164, 170` | confirmado: obsoletos y marcados para eliminación desde JDK 16 |
| K3 | `Class.newInstance()` obsoleto | `AccesoDatos.java:38` | confirmado |
| K4 | `javax.faces.bean` no existe en Faces 4.0 | los 4 beans | confirmado |
| K5 | `Usuario` y `Articulo` no son `Serializable` y viven en la sesión | `Usuario.java:5`, `Articulo.java:7` | confirmado. `Articulo` además tiene el campo `AccesoDatos oAD` (línea 21), que no es `transient` y normalmente vale `null` |
| K6 | `c:if` e `id` con `#{oArt…}` dentro de `h:dataTable` | `consultarCatalogo.xhtml:48, 59-62` | ver 1.2 |

## 3. Correcciones a la tabla "Hechos confirmados" de `CLAUDE.md`

| Dato en `CLAUDE.md` | Corrección |
|---|---|
| `ProyectoFinal/` "aún no es repositorio Git" | Ya es repositorio. Ramas `master` y `develop`; etiqueta `v1.0-original-2012` en `11c97df` |
| "Los fuentes usan CRLF" | Solo en parte. Usan **CRLF**: los `.java`, `MANIFEST.MF`, `creacion.sql`, `llenado.sql`, `plantilla.xhtml` y `plantillaIndex.xhtml`. Usan **LF**: las otras 14 vistas y plantillas, `web.xml` y `context.xml` (`git ls-files --eol`). La regla sigue igual: conservar el final de línea de cada archivo |

El resto de la tabla se confirma: Mojarra 2.1.1, JSTL 1.1.2, `DriverManager` sin JNDI, los 4 beans y sus ámbitos, los descriptores, los 30 imports más 2 referencias, y la ausencia de pruebas.

## 4. Hallazgos nuevos

| # | Hallazgo | Referencia |
|---|---|---|
| N1 | Ninguna vista ni plantilla tiene `h:messages`, así que los errores de validación, conversión y login no tienen dónde mostrarse. El resultado real no es verificable sin ejecutar | todas las vistas |
| N2 | `consultarCatalogo_2` navega a `usuarioEdicion`, que no existe | `consultarCatalogo_2.xhtml:67, 72` |
| N3 | Más diferencias del diagrama ER: `articulo.clave` aparece como `Nullable = true`, y `telefonoC` aparece como `NOT NULL` cuando en el script admite nulos | `creacion.sql:8, 28` |
| N4 | **`opp026` no puede iniciar sesión con los scripts originales** (B4). Afecta a las credenciales de prueba de la fase 4 hasta la tarea 2b.7 | `llenado.sql:90, 94` |
| N5 | Si se activara, `FiltroAcceso` redirigiría a una ruta sin `/faces/` | `FiltroAcceso.java:27` |
| N6 | `CREATE DATABASE` está comentado: hay que crear la base a mano con `LATIN1` (relevante para la tarea 2.9) | `creacion.sql:1-5` |
| N7 | En esta máquina, `java`, `javac` y `mvn` usan por omisión **JDK 24**. El JDK 17 está en `/usr/lib/jvm/java-17-openjdk-amd64` y Maven es la 3.8.7. En la fase 2 hay que fijar `JAVA_HOME` en 17 | entorno |
| N8 | `build/web/WEB-INF/classes/modelo/convertidores/` existe vacía: hubo un paquete de convertidores que ya no está en los fuentes | `build/` (no versionado) |

## 5. Sigue sin determinarse

- Si el original llegó a funcionar completo, y con qué JDK corría Tomcat. Este dato decide el efecto de F1.
- La versión de PostgreSQL y la zona horaria del servidor original (F2).
- La definición exacta de las bibliotecas `libs.*` de NetBeans.
- Si las clases de `build/` corresponden exactamente a los fuentes actuales. Las vistas sí coinciden.
- Qué muestra Mojarra 2.1.1 en *Development* ante una navegación sin vista o mensajes sin `h:messages` (F6, N1).
