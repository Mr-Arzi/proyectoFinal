# Diagnóstico de proyectoUII (JSF, 2012)

Proyecto final: migración a Java 17 y Jakarta EE 10. Fase 1, diagnóstico.

| Dato | Valor |
|---|---|
| Versión analizada | Commit `11c97df`, etiqueta `v1.0-original-2012` |
| Fecha | 2026-12-15 |
| Evidencia detallada | `docs/00-verificacion-exploracion.md`. Los códigos entre corchetes, como [F1] o [S2], remiten a sus tablas |
| Método | Lectura del código, compilación aislada con JDK 17 y consulta de Maven Central. **La aplicación no se ejecutó**: todo comportamiento descrito es *deducido del código* salvo que se indique otra cosa |

Las rutas de código son relativas a `Proyecto/proyectoUII/`.

## 1. Resumen y estructura

### 1.1 Resumen

proyectoUII es una tienda web de software ("SOFT W-LEARN"), hecha en 2012 con JSF 2.1 (Mojarra 2.1.1), Facelets y JSTL sobre Tomcat 7, con PostgreSQL como base de datos (`tiendasw`). Tiene cuatro funciones:

- Página de inicio.
- Catálogo público de artículos.
- Inicio y cierre de sesión.
- Alta, cambio y baja lógica de artículos, solo para el administrador.

El acceso a datos es JDBC directo con `DriverManager` y SQL concatenado.

Conclusiones principales:

1. **La migración es pequeña en volumen:** 14 clases, 7 vistas, 9 plantillas, 30 imports `javax.*` y 2 referencias en `web.xml`. No hay JPA, EJB, JAXB, reflexión ni bibliotecas de componentes.
2. **El código compila con JDK 17** si se usan las bibliotecas `javax` originales. Solo da 6 avisos de APIs obsoletas, todos en `AccesoDatos` (sección 7). El obstáculo no es Java 17, sino el cambio de `javax` a `jakarta` y la eliminación de `javax.faces.bean` en Faces 4.0.
3. **El riesgo principal es el login.** `LoginJB` crea a mano el bean de sesión `oIdentificado`. Funciona en JSF 2.1, pero con CDI dejaría de funcionar **sin dar error** (sección 4.2).
4. **El original tiene errores funcionales:** fechas mal leídas con `YYYY`, edición que conserva el artículo anterior, existencia 0 rechazada y ningún mensaje de error visible. También tiene problemas de seguridad: SQL concatenado, contraseñas en claro y credenciales en el código. Por decisión del proyecto, en la fase 2 se conservan para demostrar el mismo comportamiento, y se corrigen después de `v2.0-jakarta` (fase 2b).
5. **Con los scripts originales solo puede iniciar sesión `admin`.** El cliente `opp026` no puede [B4].

### 1.2 Estructura

```
ProyectoFinal/
├── Proy U2.pdf                  enunciado del proyecto de 2012
├── docs/                        documentación de la migración
└── Proyecto/
    ├── imagenes/                diagramas exportados (ER, clases, pantallas)
    ├── script/                  creacion.sql, llenado.sql
    ├── VP/                      proyecto de Visual Paradigm
    └── proyectoUII/             aplicación (proyecto Ant de NetBeans 7.2)
        ├── build.xml, nbproject/
        ├── src/conf/            MANIFEST.MF
        ├── src/java/modelo/     modelo, beans (jbs), validadores, filtro
        └── web/                 vistas, WEB-INF (web.xml, plantillas), META-INF
```

`build/`, `dist/`, `nbproject/private/` y `sesiones/` existen en disco, pero se dejaron de versionar en la fase 0.

| Paquete | Clases | Función |
|---|---|---|
| `modelo` | `AccesoDatos`, `Articulo`, `Usuario`, `Cliente`, `Direccion`, `Venta` | Conexión JDBC y entidades con su propio SQL |
| `modelo.jbs` | `ConsultaArticulos`, `EdicionArticulo`, `Identificado`, `LoginJB` | Beans administrados de JSF |
| `modelo.validadores` | `ValidarUsuarioNombre`, `ValidarUsuarioPsswd`, `ValidarFechaSalida` | Validadores `@FacesValidator` |
| `modelo.filtro` | `FiltroAcceso` | Filtro de sesión; **no registrado** |

### 1.3 Plataforma original y destino

| Elemento | Original (2012) | Destino |
|---|---|---|
| Java | 1.6 (`project.properties:48-49`; clases versión 50) | 17 (`release 17`) |
| Plataforma | Java EE 6 Web (`1.6-web`) | Jakarta EE 10 Web Profile |
| Servidor | Tomcat 7.0.27 | GlassFish 7.1.1 con JDK 17; verificación en GlassFish 8.0.5 con JDK 21 |
| Construcción | Ant de NetBeans 7.2, con bibliotecas `libs.*` definidas en el IDE | Maven |
| Pruebas | No hay (`test.src.dir=test`, carpeta inexistente) | JUnit 5 y pruebas de integración |

## 2. Dependencias

El proyecto no declara sus bibliotecas. `project.properties:38-41` remite a bibliotecas del IDE (`libs.jsf20`, `libs.jstl11`, `libs.PostgreSQLDriver`) que solo existían en la máquina original. Los únicos JAR están en `build/web/WEB-INF/lib/`. Las versiones salen de sus manifiestos.

| JAR original | Versión | Reemplazo | Alcance Maven |
|---|---|---|---|
| `jsf-api.jar` | Mojarra 2.1.1-FCS (JSF 2.1) | `jakarta.faces-api` 4.0.1, dentro de `jakarta.jakartaee-web-api` 10.0.0 | `provided` |
| `jsf-impl.jar` | Mojarra 2.1.1-FCS | Mojarra que trae el servidor (GlassFish 7.1.1 declara 4.0.15) | — (no va en el WAR) |
| `jstl.jar` | JSTL 1.1.2 API | `jakarta.servlet.jsp.jstl-api` 3.0.0, dentro de `jakarta.jakartaee-web-api` 10.0.0 | `provided` |
| `standard.jar` | Apache Standard 1.1.2 | Implementación de JSTL del servidor (GlassFish 7.1.1 declara la API 3.0.2) | — (no va en el WAR) |
| `postgresql-9.1-901.jdbc4.jar` | 9.1-901 | `org.postgresql:postgresql` 42.7.x (última en Maven Central: 42.7.15) | `runtime`, dentro del WAR |
| API Servlet, JSP y EL (de Tomcat) | Servlet 3.0, EL 2.2 | `jakarta.servlet-api` 6.0.0 y `jakarta.el-api` 5.0.1, dentro de `jakarta.jakartaee-web-api` 10.0.0 | `provided` |
| — (no existía) | — | CDI 4.0.1 (`jakarta.enterprise.cdi-api`), dentro de `jakarta.jakartaee-web-api` 10.0.0; implementación Weld del servidor (5.1.6 en GlassFish 7.1.1) | `provided` |

Datos consultados en Maven Central el 2026-12-15:

- El POM de `jakarta.jakartaee-web-api` 10.0.0 incluye Servlet 6.0.0, Faces 4.0.1, CDI 4.0.1, EL 5.0.1 y **JSTL API 3.0.0**. Por tanto, no hace falta declarar JSTL aparte.
- El POM `glassfish-parent` 7.1.1 declara Mojarra 4.0.15, `jakarta.faces-api` 4.0.1, `jstl-api` 3.0.2 y Weld 5.1.6.Final.
- Que GlassFish incluya la implementación de JSTL se confirmará en el despliegue (tarea 2.12). Las versiones de GlassFish 8.0.5 se revisarán en la tarea 2.13.

No hay PrimeFaces, RichFaces, ICEfaces ni otras bibliotecas de componentes.

## 3. Paquetes `javax.*` por archivo

Hay 30 imports en 8 archivos: 27 de `javax.faces` y 3 de `javax.servlet`. Ninguno pertenece al JDK (`javax.sql`, `javax.naming`, `javax.crypto`), así que **todos** se migran. El acceso a datos usa `java.sql`, que no cambia.

| Archivo | Imports `javax.*` | N.º | Equivalente Jakarta |
|---|---|---|---|
| `jbs/ConsultaArticulos.java` | `faces.bean.ManagedBean`, `faces.bean.RequestScoped` | 2 | `jakarta.inject.Named`, `jakarta.enterprise.context.RequestScoped` |
| `jbs/EdicionArticulo.java` | `faces.bean.ManagedBean`, `faces.bean.SessionScoped` | 2 | `jakarta.inject.Named`, `jakarta.enterprise.context.SessionScoped` |
| `jbs/Identificado.java` | `faces.bean.ManagedBean`, `faces.bean.SessionScoped` | 2 | `jakarta.inject.Named`, `jakarta.enterprise.context.SessionScoped` |
| `jbs/LoginJB.java` | `faces.bean.ManagedBean`, `faces.bean.RequestScoped`, `faces.context.FacesContext`, `servlet.http.HttpSession` | 4 | `Named` y `RequestScoped` como arriba; `jakarta.faces.context.FacesContext`; `jakarta.servlet.http.HttpSession` |
| `filtro/FiltroAcceso.java` | `servlet.*`, `servlet.http.*` | 2 | `jakarta.servlet.*`, `jakarta.servlet.http.*` |
| `validadores/ValidarFechaSalida.java` | `faces.application.FacesMessage`, `faces.component.UIComponent`, `faces.context.FacesContext`, `faces.validator.FacesValidator`, `faces.validator.Validator`, `faces.validator.ValidatorException` | 6 | El mismo nombre con `jakarta.faces.` |
| `validadores/ValidarUsuarioNombre.java` | Los mismos 6 | 6 | Ídem |
| `validadores/ValidarUsuarioPsswd.java` | Los mismos 6 | 6 | Ídem |
| **Total** | | **30** | |

Fuera de Java hay 2 referencias en `web/WEB-INF/web.xml`:

- Línea 4: `javax.faces.PROJECT_STAGE` pasa a `jakarta.faces.PROJECT_STAGE`.
- Línea 9: `javax.faces.webapp.FacesServlet` pasa a `jakarta.faces.webapp.FacesServlet`.

Los imports de `javax.faces.bean` no tienen equivalente directo en `jakarta.faces`, porque ese paquete se eliminó en Faces 4.0. Se reemplazan por CDI (sección 4).

## 4. Beans: ámbito actual y CDI propuesto

### 4.1 Correspondencia

| Clase | Nombre EL | Ámbito actual (`javax.faces.bean`) | Propuesta CDI | `Serializable` |
|---|---|---|---|---|
| `ConsultaArticulos` | `oConsArticulos` | `@RequestScoped` (`:7-8`) | `@Named("oConsArticulos")` + `jakarta.enterprise.context.RequestScoped` | Ya lo implementa; no es obligatorio |
| `EdicionArticulo` | `oEdicion` | `@SessionScoped` (`:7-8`) | `@Named("oEdicion")` + `jakarta.enterprise.context.SessionScoped` | Ya lo implementa, pero contiene un `Articulo` que no lo es → hacer `Articulo` `Serializable` |
| `Identificado` | `oIdentificado` | `@SessionScoped` (`:9-10`) | `@Named("oIdentificado")` + `jakarta.enterprise.context.SessionScoped` | Ya lo implementa, pero contiene un `Usuario` que no lo es → hacer `Usuario` `Serializable` |
| `LoginJB` | `oLogin` | `@RequestScoped` (`:11-12`) | `@Named("oLogin")` + `jakarta.enterprise.context.RequestScoped` + `@Inject Identificado` | Ya lo implementa |

Se conservan los cuatro nombres EL, así que las vistas no cambian. Todas las clases tienen constructor sin argumentos implícito y ninguna es `final`, así que CDI puede crear sus *proxies*. No hay `@ManagedProperty`, `@ViewScoped`, `@ApplicationScoped` ni beans declarados en XML.

**Validadores:** conservan `@FacesValidator("modelo.…")` con el import `jakarta.faces.validator.FacesValidator`. No necesitan inyección, así que no hace falta `managed = true`.

### 4.2 Caso crítico: `LoginJB` e `Identificado`

En el original, `LoginJB.login()` crea el bean con `new Identificado()` y lo guarda con `session.setAttribute("oIdentificado", …)` en las líneas 33-36 y 42-45. En JSF 2.1 eso **reemplaza** la instancia del bean de sesión, porque JSF guarda los beans de sesión como atributos con su nombre.

Con CDI, la instancia contextual de `oIdentificado` no se guarda en ese atributo, y el *resolver* de EL de CDI la encuentra primero. Si solo se cambiaran las anotaciones, el login devolvería `index` pero `#{oIdentificado.identificado}` seguiría en `false`. El menú seguiría ofreciendo "Login" y la edición respondería "Sección restringida". **No habría ningún error en el registro.** Detalle en [1.3] de la verificación.

**Propuesta (tarea 2.4):**

- Inyectar `@Inject private Identificado oIdentificado;` en `LoginJB`.
- Cambiar las líneas 33-36 y 42-45 por `oIdentificado.setUsuario(oUsu);`.
- Conservar el orden de búsqueda (primero `Cliente` con `tipo=1`, después `Usuario` con `tipo=0`) y los resultados `index`, `failure` y `error`.
- `logout()` sigue invalidando la sesión con `HttpSession.invalidate()`. CDI destruye el contexto de sesión junto con ella, así que el comportamiento se mantiene.

**`FiltroAcceso`** (sin uso) también lee el atributo de sesión `"oIdentificado"` (`FiltroAcceso.java:25`). Con CDI ya no lo encontraría. Como no está registrado y la decisión es no activarlo en la fase 2, solo se migran sus imports y se deja anotado.

## 5. Descriptores

| Archivo | Estado actual | Acción en la migración |
|---|---|---|
| `web/WEB-INF/web.xml` | Servlet 3.0 (`:2`); `FacesServlet` en `/faces/*` (`:12-15`); sesión de 30 min (`:16-20`); `PROJECT_STAGE=Development` (`:3-6`); bienvenida `faces/index.xhtml` (`:22`); sin filtros ni restricciones | Pasar a Servlet 6.0 (`https://jakarta.ee/xml/ns/jakartaee`). Cambiar las 2 referencias `javax`. Conservar el mapeo, la sesión, `PROJECT_STAGE` y la página de bienvenida |
| `web/META-INF/context.xml` | Exclusivo de Tomcat: `path="/proyectoUII"`, `antiJARLocking="true"` | Reemplazar por `WEB-INF/glassfish-web.xml` con `context-root` `/proyectoUII`. `antiJARLocking` no tiene equivalente ni hace falta |
| `WEB-INF/beans.xml` | No existe | Crear con `bean-discovery-mode="annotated"` (CDI 4.0). Con ese modo, los beans con ámbito se descubren igual sin el archivo, pero hacerlo explícito documenta la intención |
| `faces-config.xml` | No existe; la navegación es implícita | No hace falta |
| `persistence.xml`, `sun-web.xml`, `glassfish-web.xml` | No existen | Solo se crea `glassfish-web.xml` |
| `src/conf/MANIFEST.MF` | Manifiesto vacío de NetBeans | Pasa a `src/main/resources` con `git mv` (tarea 2.1) |
| `nbproject/*`, `build.xml` | Construcción Ant del IDE | Los reemplaza `pom.xml` |

## 6. Vistas

No hay JSP. Todas las vistas son Facelets (XHTML) con namespaces `http://java.sun.com/...`, que se cambian así:

| Prefijo | Namespace actual | Namespace Jakarta |
|---|---|---|
| `ui` | `http://java.sun.com/jsf/facelets` | `jakarta.faces.facelets` |
| `h` | `http://java.sun.com/jsf/html` | `jakarta.faces.html` |
| `f` | `http://java.sun.com/jsf/core` | `jakarta.faces.core` |
| `c` | `http://java.sun.com/jsp/jstl/core` | `jakarta.tags.core` |

| Vista (`web/`) | Plantilla | Prefijos | Uso | Observaciones |
|---|---|---|---|---|
| `index.xhtml` | `plantillaIndex` | ui, h | En uso | Texto estático |
| `login.xhtml` | `plantilla` | ui, h, f, c | En uso | Validadores propios y `validateLength`; sin `h:messages` |
| `consultarCatalogo.xhtml` | `plantilla` | ui, h, c, f | En uso | `c:if` dentro de `h:dataTable` (`:48`), que funciona por accidente |
| `articuloEdicion.xhtml` | `plantilla` | ui, h, c, f | En uso | Patrón `YYYY` en `:100` y `:148`; el permiso depende solo de `c:when` |
| `registrarCliente.xhtml` | `plantilla` | ui, h, f | Sin enlace | Incompleta: destino inexistente y JS sin incluir |
| `consultarCatalogo_1.xhtml` | `plantilla` | ui, h | Sin enlace | Maqueta HTML estática |
| `consultarCatalogo_2.xhtml` | `plantilla` | ui, h, c, f | Sin enlace | Versión anterior; `cveArticulo` y `usuarioEdicion` no existen |

| Plantilla (`web/WEB-INF/facelets/templates/`) | Prefijos | Uso |
|---|---|---|
| `plantilla.xhtml` | ui, h | Plantilla general: incluye encabezado, menú, `right`, `bottom` y pie |
| `plantillaIndex.xhtml` | ui, h | Plantilla del inicio: incluye encabezado, menú, `top`, `bottom` y pie |
| `encabezado`, `bottom`, `pie`, `top` | h | Incluidas |
| `right.xhtml` | h, ui | Incluida |
| `menu.xhtml` | h, f, c | Incluida; muestra Login o Logout según `oIdentificado` |
| `login.xhtml` | h, f, c | Sin uso (include comentado en `right.xhtml:7`) |

Observaciones de las vistas que afectan a la migración:

- **JSTL se evalúa al construir la vista** (`c:choose`/`c:when` con `oIdentificado` y `oEdicion`). Con CDI, esos beans de sesión se resuelven igual. Hay que comprobarlo en el despliegue.
- **Ninguna vista tiene `h:messages`.** Los errores de validación, conversión y login no tienen dónde mostrarse [N1]. Lo que ve el usuario se comprobará al ejecutar.
- **La navegación es implícita:** los resultados `index`, `consultarCatalogo`, `articuloEdicion` y `login` corresponden a vistas existentes; `failure`, `error`, `clienteRegistrado` y `usuarioEdicion`, no.
- Las vistas usan rutas relativas (`images/…`, `imagenes/…`) y la hoja de estilos se obtiene con `requestContextPath` (`plantilla.xhtml:8`). Mientras se conserve `/faces/*` y el *context root*, no cambian.

## 7. APIs retiradas u obsoletas de Java

Se compiló el código original con OpenJDK 17.0.21 (`--release 17`), usando los JAR `javax` de 2012 y `javax.servlet-api` 3.0.1, y la opción `-Xlint:deprecation,removal`. **Compila sin errores** (14 clases) y da exactamente estos 6 avisos:

| Archivo:línea | API | Estado en JDK 17 | Reemplazo propuesto | Tarea |
|---|---|---|---|---|
| `AccesoDatos.java:38` | `Class.forName(...).newInstance()` | Obsoleta desde Java 9 | `Class.forName("org.postgresql.Driver")`. Desde JDBC 4 el driver se registra solo, pero se mantiene la carga explícita para no cambiar el comportamiento | 2.8 |
| `AccesoDatos.java:57` | `finalize()` | Obsoleta desde Java 9; marcada para eliminación desde JDK 18 (JEP 421) | **A decidir con el responsable** (cambia cuándo se cierra la conexión). Cada operación ya llama a `desconectar()`, así que `finalize()` solo actúa si falla algo entre `conectar()` y `desconectar()` | 2.8 |
| `AccesoDatos.java:153` | `new Float(float)` | Marcada para eliminación desde JDK 16 | `Float.valueOf(...)` | 2.8 |
| `AccesoDatos.java:161` | `new Long(long)` | Ídem | `Long.valueOf(...)` | 2.8 |
| `AccesoDatos.java:164` | `new Integer(int)` | Ídem | `Integer.valueOf(...)` | 2.8 |
| `AccesoDatos.java:170` | `new Double(double)` | Ídem | `Double.valueOf(...)` | 2.8 |

Además:

- `Vector`, `StringBuffer`, `SimpleDateFormat` y `GregorianCalendar` siguen soportados y no se cambian, porque no es necesario para la migración.
- No hay JAXB, CORBA, `sun.*`, `SecurityManager` ni reflexión sobre clases internas del JDK.
- La eliminación de `javax.faces.bean` (`@ManagedBean` y sus ámbitos) en Faces 4.0 no es una API de Java, pero es el cambio con más impacto (sección 4).

## 8. Base de datos

| Dato | Valor |
|---|---|
| Motor | PostgreSQL. Versión del servidor original: no determinada |
| Base | `tiendasw` con codificación `LATIN1`, pero el `CREATE DATABASE` está **comentado** (`creacion.sql:4`). Hay que crear la base a mano |
| Conexión | `DriverManager` directo, sin JNDI, pool ni JPA. Una conexión por operación (`conectar` y `desconectar` en cada método) |
| URL y credenciales | Fijas en `AccesoDatos.java:26-28`: `jdbc:postgresql://localhost/tiendasw`, usuario y contraseña `usrtiendasw`. También en `creacion.sql:1-3, 63` |
| Tablas | `articulo`, `cliente`, `venta`, `direccion` y `usuario`. Solo las llaves primarias y 4 llaves foráneas (`creacion.sql:56-59`). Sin índices adicionales |
| Datos | 4 artículos, 2 usuarios (`admin` con `tipo=0` y `opp026` con `tipo=1`, ambos con contraseña `123456`, `llenado.sql:89-90`) y 1 cliente que falla (`opp`, `:94`) |
| Codificación de los scripts | `creacion.sql` en ASCII; `llenado.sql` en **ISO-8859-1** (con acentos y ñ). Hay que cargarlo con `client_encoding` LATIN1 |

Correspondencia entre tipos SQL y Java que hoy depende de `AccesoDatos.convierteAVector` (`:151-180`). Hay que conservarla con `pgjdbc` 42:

| Columna | Tipo SQL | `java.sql.Types` | Objeto Java | Uso |
|---|---|---|---|---|
| `precio` | `float4` | `REAL` | `Float` | `Articulo.java:82, 134` |
| `existencia` | `int4` | `INTEGER` | `Long` | `Articulo.java:83, 135` |
| `bajaLogica` | `int2` | `SMALLINT` | `Integer` | `Articulo.java:88, 140` |
| `fechasalida` | `date` | `DATE` | `java.sql.Date` | `Articulo.java:80, 132` |
| textos | `varchar` / `text` | `VARCHAR` | `String` (pasa por `doubleQuote`) | — |

Si una versión del driver devolviera otro `Types` para alguna columna, los *casts* de `Articulo` fallarían con `ClassCastException`. Lo cubrirán las pruebas de integración (tarea 2.11).

Problemas del script:

- El cliente `opp` no tiene fila en `usuario`, así que la FK `cliente → usuario` rechaza el `INSERT`. En consecuencia, **`opp026` no puede iniciar sesión** [B4, N4].
- No hay índices aparte de las llaves primarias.
- El diagrama ER no coincide con el script en tipos y nulabilidad [B8, N3].
- Fechas de prueba anómalas: AutoCAD con `1012-03-24` y existencia 0; Office con `2015-03-15`, que en 2012 era futura [F9].

## 9. Hallazgos

Severidad: **alta** si impide la migración, rompe una función o es una vulnerabilidad explotable; **media** si es un error visible con solución alternativa; **baja** si es cosmético o está en código sin uso. La columna "Fase" sigue las decisiones de `CLAUDE.md`.

### 9.1 Migración

| # | Hallazgo | Dónde | Severidad | Fase |
|---|---|---|---|---|
| M1 | `Identificado` se crea a mano; con CDI el login fallaría sin dar error | `LoginJB.java:33-36, 42-45` | Alta | 2.4 |
| M2 | `javax.faces.bean` no existe en Faces 4.0 | los 4 beans | Alta | 2.4 |
| M3 | 30 imports `javax` y 2 referencias en `web.xml` | sección 3 | Alta | 2.3 |
| M4 | Namespaces `java.sun.com` en las 16 vistas y plantillas | sección 6 | Alta | 2.7 |
| M5 | `Usuario` y `Articulo` viven en la sesión sin ser `Serializable` | `Usuario.java:5`, `Articulo.java:7` | Media | 2.5 |
| M6 | Las bibliotecas no están declaradas y dependen del IDE | `project.properties:38-41` | Alta | 2.2 |
| M7 | `context.xml` es exclusivo de Tomcat | `META-INF/context.xml` | Media | 2.6 |
| M8 | APIs obsoletas (`finalize`, constructores de envoltorios, `newInstance`) | `AccesoDatos.java:38, 57, 153-170` | Media | 2.8 |
| M9 | `c:if` dentro de `h:dataTable` funciona por accidente; hay que comprobarlo en Faces 4 | `consultarCatalogo.xhtml:48` | Baja | 2.12 |
| M10 | En esta máquina, `java` y `mvn` usan JDK 24 por omisión; JDK 17 está en `/usr/lib/jvm/java-17-openjdk-amd64` | entorno | Media | 2.2 |

### 9.2 Seguridad (decisión: se corrige el SQL en la fase 2b; lo demás solo se documenta)

| # | Hallazgo | Dónde | Severidad | Fase |
|---|---|---|---|---|
| S1 | SQL concatenado en artículos: un apóstrofo rompe la operación y permite inyección. El texto libre entra por el alta y el cambio (nombre, descripción y demás), solo disponibles para el administrador; la clave de `buscar` la pone el servidor (`setPropertyActionListener`) | `Articulo.java:113, 168-175, 222-228, 262` | Alta | 2b.1 |
| S2 | SQL concatenado en el login. Los validadores alfanuméricos lo mitigan | `Usuario.java:26-30`, `Cliente.java:38-42` | Media | 2b.2 |
| S3 | `almacena()` no verifica el rol: el permiso de edición depende solo de los `c:when` de la vista | `EdicionArticulo.java:15-36` | Media | 2b.3 |
| S4 | Contraseñas en texto plano en la base y en el objeto de sesión | `creacion.sql:52`; `Usuario.java:47` | Media | Solo documentar |
| S5 | Credenciales de la base fijas en el código y en el script | `AccesoDatos.java:26-28`; `creacion.sql:1-3, 63` | Media | Solo documentar |
| S6 | El fuente XHTML de las vistas se puede pedir sin `/faces/`; expone EL y nombres de beans, no código Java ni credenciales | `web.xml:12-15` | Baja | Comprobar en 2.12; decidir después |
| S7 | El ID de sesión no cambia al iniciar sesión (fijación de sesión) | `LoginJB.java:35-36, 44-45` | Baja | Solo documentar |
| S8 | `PROJECT_STAGE=Development` en el descriptor de producción | `web.xml:3-6` | Baja | Se conserva en la fase 2 (lo pide `CLAUDE.md`) |
| S9 | No hay filtro de acceso activo; `FiltroAcceso` no está registrado | `FiltroAcceso.java` | Baja | No se activa en la fase 2 |

### 9.3 Errores funcionales (se conservan en la fase 2 y se corrigen en la 2b)

| # | Hallazgo | Dónde | Severidad | Fase |
|---|---|---|---|---|
| F1 | El patrón `YYYY-MM-dd` (año de semana) hace que en el alta toda fecha se guarde como el 1 de enero del año, y que en la baja `2012-12-31` se muestre como `2013-12-31`. Comprobado de forma aislada en JDK 17 | `articuloEdicion.xhtml:100, 148` | Alta | 2b.4 |
| F2 | El cambio suma un día a la fecha y el alta no, quizá para compensar la zona GMT de `f:convertDateTime`; también imprime en consola | `Articulo.java:215-220` | Media | 2b.4 |
| F3 | `oEdicion` conserva el artículo anterior si se abandona el formulario; al elegir otro se muestra el viejo | `EdicionArticulo.java:41-50` | Media | 2b.5 |
| F4 | Un artículo con existencia 0 no se puede modificar (`"error"` sin mensaje) | `Articulo.java:207` | Media | 2b.6 |
| F5 | Condiciones mal escritas: se comprueba `clave` en vez de `nombre`, y un rango con `&&` siempre es falso | `Articulo.java:156, 212` | Baja | 2b.6 |
| F6 | `failure` y `error` no tienen vista, y no hay `h:messages` en ninguna parte | `EdicionArticulo.java:27, 32`; `LoginJB.java:47, 51` | Media | Documentar; fuera de la lista 2b |
| F7 | El validador de fecha nunca rechaza en la práctica y solo se aplica en el cambio | `ValidarFechaSalida.java:18-22`; `articuloEdicion.xhtml:51` | Baja | 2.10 (documentar en pruebas) |
| F8 | Script: `opp` sin fila en `usuario`, de modo que ningún cliente puede iniciar sesión; sin índices | `llenado.sql:90, 94`; `creacion.sql` | Media | 2b.7 |

### 9.4 Código sin uso (decisión: se migran imports y namespaces; no se repara ni se elimina)

| # | Elemento | Estado |
|---|---|---|
| U1 | `registrarCliente.xhtml` y `Cliente.insertar()` | Sin enlace. SQL inválido: `tipo=1` en `VALUES` y 8 valores para 7 columnas (`Cliente.java:81-89`) |
| U2 | `consultarCatalogo_1.xhtml` | Maqueta HTML estática |
| U3 | `consultarCatalogo_2.xhtml` | Propiedad `cveArticulo` y destino `usuarioEdicion` inexistentes |
| U4 | `Venta`, `Direccion` | Clases de datos sin uso |
| U5 | `FiltroAcceso` | No registrado; con CDI no encontraría `oIdentificado` (sección 4.2) |
| U6 | `Usuario.insertar()` | Sin uso; SQL concatenado |
| U7 | `web/images2/`, `web/js/`, `web/resources/css/`, plantilla `login.xhtml` | Recursos sin referencias desde las vistas en uso |

### 9.5 Pendiente de determinar

- Con qué JDK corría el Tomcat original. En Java 6 el patrón `Y` no existía, así que el efecto real de F1 en 2012 no se conoce.
- La versión de PostgreSQL y la zona horaria del servidor original (F2).
- Si las clases de `build/` corresponden exactamente a los fuentes. Las vistas sí coinciden.
- Qué muestra Mojarra en *Development* cuando no hay vista de destino ni `h:messages` (F6).
