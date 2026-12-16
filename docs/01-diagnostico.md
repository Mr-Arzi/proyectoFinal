# Diagnóstico de proyectoUII (JSF, 2012)

Proyecto final: migración a Java 17 y Jakarta EE 10. Fase 1, diagnóstico.

> **Cambios posteriores al plan (nota del 2026-12-16).** El resto del informe es el diagnóstico de la fase 1 y no se reescribió. Después de él cambió el alcance:
>
> - **GlassFish 8 y JDK 21 quedan fuera de alcance.** El único entorno es GlassFish 7.1.1 con JDK 17, porque el enunciado fija Java 17 y GlassFish 8 exige JDK 21. Se omitió la tarea 2.13 (`docs/decisiones.md`, D-019).
> - **La fase 2b se redujo** a `PreparedStatement` en las consultas de listar y buscar de `Articulo`, que la fase 3 necesita. Las demás correcciones, incluida la 2b.8 sobre `finalize()`, no se hacen: esos errores del original se documentan en "Problemas conocidos" del `README.md` y del `CHANGELOG.md` (D-020).
> - **La fase 3 se limitó al catálogo** (`ConsultaArticulos` y `consultarCatalogo.xhtml`) (D-020).
>
> Por eso el plan de la sección 11 incluye tareas y horas que no se ejecutaron. El resultado de la verificación está en `docs/02-verificacion.md`.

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
| Servidor | Tomcat 7.0.27 | GlassFish 7.1.1 con JDK 17; verificación en GlassFish 8.0.5 con JDK 21 (esta verificación quedó fuera de alcance, ver `docs/decisiones.md`, D-019) |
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
- Que GlassFish incluya la implementación de JSTL se confirmará en el despliegue (tarea 2.12). Las versiones de GlassFish 8.0.5 se revisarán en la tarea 2.13 (tarea que quedó fuera de alcance, D-019).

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
| `AccesoDatos.java:57` | `finalize()` | Obsoleta desde Java 9; marcada para eliminación desde JDK 18 (JEP 421) | **Decidido (D-009 y D-010):** se mantiene en la fase 2 para no cambiar cuándo se cierra la conexión, y se elimina en 2b.8 con cierre determinista (`AutoCloseable` o `try-with-resources`). Cada operación ya llama a `desconectar()`, así que `finalize()` solo actúa si falla algo entre `conectar()` y `desconectar()` | 2b.8 |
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
| M8 | APIs obsoletas (`finalize`, constructores de envoltorios, `newInstance`) | `AccesoDatos.java:38, 57, 153-170` | Media | 2.8; `finalize` en 2b.8 |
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

## 10. Matriz de flujos

La matriz describe el comportamiento **del original**, incluidos sus errores. Es la referencia del criterio "mismo comportamiento" de la fase 2: la versión migrada debe producir exactamente estos resultados, y se comparará en `docs/02-verificacion.md` (tarea 2.12; la 2.13 quedó fuera de alcance, D-019).

**Origen de cada resultado:** todos son **deducidos del código**. El original no se ejecutó, como permite la decisión 5 de `CLAUDE.md`. Si más adelante se ejecuta algún flujo, se marcará "ejecutado" con su fecha y entorno.

### 10.1 Condiciones de partida

- La base `tiendasw` está cargada con `creacion.sql` y `llenado.sql` sin cambios. Eso deja 4 artículos activos (SW00001 a SW00004) y 2 usuarios: `admin` (`tipo=0`) y `opp026` (`tipo=1`, sin fila en `cliente`).
- La URL base es `http://<servidor>/proyectoUII/` y las vistas se piden bajo `/faces/`.
- La navegación de JSF es por *forward*: después de una acción, la barra de direcciones conserva la URL de la página anterior.
- **No hay `h:messages` en ninguna vista.** Donde la matriz dice "sin mensaje visible", el mensaje existe en el `FacesContext` pero no se dibuja. Si Mojarra en *Development* llega a mostrar algo se comprobará al ejecutar (pendiente P1).
- La fecha del sistema influye en el catálogo (`isPublicado`). Los resultados están calculados para 2026, cuando todas las fechas del script ya pasaron.

### 10.2 Navegación y catálogo (público)

| ID | Pantalla | Acción | Entrada | Resultado esperado | Origen |
|---|---|---|---|---|---|
| N-01 | — | Abrir la aplicación | `GET /proyectoUII/` | Página de bienvenida `faces/index.xhtml` (`web.xml:22`) con `plantillaIndex`. El menú muestra "Inicio", "Consultar catálogo" y "Login" | Deducido |
| N-02 | Menú | "Consultar catálogo" | — | `GET` a `consultarCatalogo.xhtml` (`h:link`, `menu.xhtml:21`) | Deducido |
| N-03 | Menú | "Login" (sin sesión) | — | `GET` a `login.xhtml` (`menu.xhtml:25`) | Deducido |
| C-01 | Catálogo | Ver sin sesión | — | Lista de los artículos con `bajalogica=0`: los 4 del script, **sin orden definido** (la consulta no tiene `ORDER BY`, `Articulo.java:55-57`). Cada fila muestra la imagen `imagenes/<imagen>.jpg`, la clave, el nombre, la marca, la categoría, el precio en moneda con `$`, la existencia, la fecha `aaaa-MM-dd` y los requisitos y la descripción. **Sin botones** | Deducido |
| C-02 | Catálogo | Ver un artículo con fecha futura | Artículo con `fechasalida` posterior a hoy | Leyenda roja "El producto aún no sale a la venta" (`consultarCatalogo.xhtml:49`). Con los datos del script, en 2026 no aparece en ningún artículo | Deducido |
| C-03 | Catálogo | Ver como administrador | Sesión de `admin` | Igual que C-01, más los botones "Modificar" y "Eliminar" en cada fila y el botón "Agregar" al final (`:67-79, 98-100`) | Deducido |
| C-04 | Catálogo | Ver como cliente | Sesión de cliente | Campo "Cantidad", casilla y texto "Agregar al carrito" o "Apartar" en cada fila, y botón "Enviar" sin acción (`:55-66, 96`). **No se puede alcanzar con los datos del script** (ver L-03) | Deducido |
| C-05 | Catálogo | Ver con la base caída | PostgreSQL detenido | `getLista()` captura la excepción y devuelve `null` (`ConsultaArticulos.java:17-21`): tabla vacía, sin mensaje y con la traza en el registro | Deducido |

### 10.3 Inicio y cierre de sesión

| ID | Pantalla | Acción | Entrada | Resultado esperado | Origen |
|---|---|---|---|---|---|
| L-01 | Login | Iniciar sesión como administrador | `admin` / `123456` | Primero falla la búsqueda como cliente y luego encuentra al usuario con `tipo=0`. Se dibuja `index` y el menú muestra "Logout" y "Bienvenido admin" (`menu.xhtml:29-31`) | Deducido |
| L-02 | Login | Contraseña incorrecta | `admin` / `654321` | Resultado `failure` sin vista: se queda en `login` con el usuario escrito y la contraseña vacía, **sin mensaje visible** | Deducido |
| L-03 | Login | Iniciar sesión como cliente del script | `opp026` / `123456` | Igual que L-02: `opp026` no tiene fila en `cliente` y no es `tipo=0` [B4] | Deducido |
| L-04 | Login | Usuario inexistente | `nadie1` / `123456` | Igual que L-02 | Deducido |
| L-05 | Login | Validación: campos vacíos | `""` / `""` | `required="true"` falla: no se invoca `login()` y se queda en `login`, sin mensaje visible | Deducido |
| L-06 | Login | Validación: usuario corto | `ad` / `123456` | Fallan `validateLength` (mínimo 3) y `ValidarUsuarioNombre`: se queda en `login`, sin mensaje visible | Deducido |
| L-07 | Login | Validación: caracteres no permitidos | `adm'in` / `123456` | Falla `ValidarUsuarioNombre` (`[a-zA-Z0-9]{3,20}`). No llega SQL a la base, así que la inyección queda bloqueada | Deducido |
| L-08 | Login | Validación: contraseña fuera de rango | `admin` / `12345`, o 13 caracteres | Fallan `validateLength` (6 a 12) y `ValidarUsuarioPsswd`: se queda en `login`, sin mensaje visible | Deducido |
| L-09 | Login | Base caída | `admin` / `123456` | Excepción, resultado `error` sin vista: se queda en `login`, sin mensaje y con la traza en el registro | Deducido |
| L-10 | Login | Abrir `login` con sesión iniciada | Sesión de `admin` | Texto "El usuario ya se identificó como admin", sin formulario (`login.xhtml:34-36`) | Deducido |
| O-01 | Cualquiera | "Logout" en el menú | Sesión iniciada | `session.invalidate()` y resultado `index`. Se dibuja el inicio con una sesión nueva y el menú vuelve a mostrar "Login" | Deducido |

### 10.4 Edición de artículos (administrador)

En todos los casos hay una sesión de `admin` y se parte del catálogo (C-03).

| ID | Pantalla | Acción | Entrada | Resultado esperado | Origen |
|---|---|---|---|---|---|
| E-01 | Catálogo → Edición | "Agregar" | — | Formulario de alta vacío con el título "insertar artículo" y el botón "Agregar". La imagen apunta a `imagenes/.jpg` (rota). `getArticulo()` intenta `buscar()` sin clave y deja una traza en el registro (`EdicionArticulo.java:42-48`) | Deducido |
| E-02 | Edición (alta) | Guardar datos válidos | Clave nueva, fecha `2012-05-20` y el resto de los campos llenos | Se inserta el artículo y se navega al catálogo, donde aparece. **La fecha guardada no es la escrita:** el patrón `YYYY-MM-dd` la convierte en `2012-01-01` (en GMT), y al formatearla con la zona de la JVM puede quedar como `2011-12-31` (ver nota 1). `imagen` vacía toma el valor de la clave | Deducido (patrón ejecutado de forma aislada) |
| E-03 | Edición (alta) | Validación: campo obligatorio vacío | Cualquier campo vacío | Falla `required`: se queda en el formulario, sin mensaje visible | Deducido |
| E-04 | Edición (alta) | Conversión: precio o existencia no numéricos | Precio `abc` | Error de conversión: se queda en el formulario, sin mensaje visible | Deducido |
| E-05 | Edición (alta) | Conversión: fecha con otro formato | `20/05/2012` | Error de conversión: se queda en el formulario, sin mensaje visible | Deducido |
| E-06 | Edición (alta) | Precio 0 | Precio `0` | `insertar()` lanza "faltan datos" (`Articulo.java:160`): resultado `error`, se queda en el formulario con los datos, sin mensaje | Deducido |
| E-07 | Edición (alta) | Clave duplicada | Clave `SW00001` | Violación de la llave primaria y *rollback*: resultado `error`, se queda en el formulario, sin mensaje | Deducido |
| E-08 | Edición (alta) | Texto con apóstrofo | Nombre `O'Reilly` | El SQL concatenado queda mal formado: resultado `error`, sin mensaje (y hay riesgo de inyección, S1) | Deducido |
| E-09 | Catálogo → Edición | "Modificar" en SW00002 | — | Formulario con los datos de SW00002, título "modificar artículo", clave deshabilitada y fecha `2008-03-15` (patrón `yyy-MM-dd`) | Deducido |
| E-10 | Edición (cambio) | Guardar sin cambios | — | `modificar()` suma un día a la fecha y guarda. Se navega al catálogo. La fecha almacenada **depende de la zona de la JVM**: se conserva con UTC−6 y avanza un día por cada guardado con UTC (nota 1) | Deducido |
| E-11 | Edición (cambio) | Guardar con existencia 0 | Existencia `0` en cualquier artículo | `modificar()` lanza una excepción (`Articulo.java:207`): resultado `error`, se queda en el formulario, sin mensaje | Deducido |
| E-12 | Catálogo → Edición | "Modificar" en AutoCAD (SW00003) y guardar | Existencia 0 del script | Igual que E-11: **AutoCAD no se puede modificar** | Deducido |
| E-13 | Edición (cambio) | Validador de fecha | Cualquier fecha que se pueda convertir | `ValidarFechaSalida` nunca rechaza (F7) | Deducido |
| E-14 | Catálogo → Edición | "Eliminar" en SW00004 | — | Formulario de solo lectura con el título "eliminar artículo". La fecha usa el patrón `YYYY-MM-dd`: es correcta salvo en los últimos días de diciembre, que se muestran con el año siguiente | Deducido |
| E-15 | Edición (baja) | Confirmar "Eliminar" | — | `UPDATE … SET bajaLogica = 1`. Se navega al catálogo y el artículo ya no aparece | Deducido |
| E-16 | Edición → Catálogo → Edición | Abandonar un cambio y elegir otro artículo | "Modificar" en SW00001, menú "Consultar catálogo", "Modificar" en SW00002 | **Se muestra SW00001** porque `oEdicion` conserva el artículo (F3). Si se guarda, se modifica SW00001. Con "Eliminar" en el segundo paso, se daría de baja SW00001 | Deducido |

### 10.5 Acceso directo y casos de sesión

| ID | Pantalla | Acción | Entrada | Resultado esperado | Origen |
|---|---|---|---|---|---|
| A-01 | Edición | Abrir por URL **sin sesión** | `GET /proyectoUII/faces/articuloEdicion.xhtml` | Se cumple el `c:when` de `cliente or !identificado` (`articuloEdicion.xhtml:166-170`): "Sección restringida" con el enlace "Menú principal". El título queda como " artículo", porque `ope` está vacío | Deducido |
| A-02 | Edición | Abrir por URL como administrador, sin operación | `GET …/faces/articuloEdicion.xhtml` en una sesión de `admin` recién iniciada | Ninguna operación coincide y la rama de restricción no aplica: "No existe el artículo" (`:171-173`) | Deducido |
| A-03 | Edición | Abrir por URL como administrador tras una edición abandonada | Sesión con `oEdicion.ope` ya puesto | Se muestra el formulario de la operación anterior con el artículo anterior (como E-16) | Deducido |
| A-04 | Cualquiera | Pedir la vista **sin `/faces/`** | `GET /proyectoUII/articuloEdicion.xhtml` | El contenedor entrega el **fuente XHTML** sin procesar (S6) | Deducido |
| A-05 | — | Pedir un recurso protegido | `GET /proyectoUII/WEB-INF/web.xml` | 404: el contenedor no sirve `WEB-INF/` | Deducido |
| A-06 | Cualquiera | *Postback* tras 30 minutos de inactividad | Enviar un formulario con la sesión expirada | `ViewExpiredException`: página de error del servidor, con detalle por estar en *Development* | Deducido |

### 10.6 Notas

1. **Fechas y zona horaria.** `f:convertDateTime` usa GMT por omisión, mientras que `Articulo` formatea con la zona de la JVM (`SimpleDateFormat`, `Articulo.java:150, 199`).
   - **Alta (E-02):** el patrón `YYYY` convierte la fecha en el primer día del año de semana (`2012-01-01T00:00Z`, comprobado en JDK 17). Con la JVM en UTC−6 eso es el 31 de diciembre a las 18:00, y se guarda `2011-12-31`. Con la JVM en UTC se guarda `2012-01-01`.
   - **Cambio (E-10):** la fecha leída es la medianoche GMT del día escrito. Con UTC−6 es el día anterior a las 18:00; al sumar un día y formatear queda el día escrito. Con UTC queda el día siguiente.
   - La zona del servidor original no se puede determinar. En la verificación (tarea 2.12) se fijará y se registrará la zona del entorno de prueba.
2. **Formato del precio.** `f:convertNumber type="currency"` usa el *locale* de la vista. Sin `faces-config.xml` no hay *locales* declarados, y el resultado depende del *locale* del navegador o de la JVM. Se registrará el que se observe.
3. **Pendientes que solo se resuelven ejecutando:**
   - **P1:** qué muestra Mojarra en *Development* ante mensajes sin `h:messages` y ante resultados sin vista.
   - **P2:** la página exacta de A-06.
   - **P3:** el contenido de la respuesta de A-04.

## 11. Plan de migración

### 11.1 Criterios

- **Orden por prioridad:** primero lo que bloquea la compilación y el despliegue, después lo que garantiza el mismo comportamiento y al final las correcciones y la funcionalidad nueva. La regla es "primero migrar, después corregir" (decisión 1 de `CLAUDE.md`).
- **Riesgo:**
  - *Alto:* puede romper un flujo sin dar error, o depende de algo que aún no se ha ejecutado.
  - *Medio:* error visible que se detecta al compilar o al probar.
  - *Bajo:* cambio mecánico y fácil de verificar.
- **Esfuerzo:** horas de una persona, incluida la verificación y el registro en `docs/decisiones.md`. Son estimaciones y no incluyen esperas por revisión.
- **Cada paso es una tarea con su propio commit,** según el protocolo de `CLAUDE.md`.

### 11.2 Entorno disponible (comprobado el 2026-12-15)

| Recurso | Estado |
|---|---|
| JDK | 17.0.21 en `/usr/lib/jvm/java-17-openjdk-amd64` y 21 en `/usr/lib/jvm/java-21-openjdk-amd64`. **El JDK por omisión es Oracle 24.0.1**: hay que fijar `JAVA_HOME` |
| Maven | 3.8.7 (hoy corre con JDK 24) |
| PostgreSQL | Servidor 16, clúster `main` activo en el puerto 5432; cliente `psql` disponible |
| Docker | 29.9.2, demonio activo |
| GlassFish | `glassfish-7.1.1.zip` y `glassfish-8.0.5.zip` en `~/Descargas`. Hay una instalación en `/opt/glassfish/glassfish8`, pero su versión no se pudo leer (sin permiso) |

### 11.3 Pasos

| ID | Paso | Depende de | Riesgo | Horas |
|---|---|---|---|---|
| **Fase 1: diagnóstico** | | | | |
| 1.5 | Convertir el diagnóstico a PDF y revisar las tablas | 1.4 | Bajo | 1.5 |
| **Fase 2: migración** (rama `develop`) | | | | |
| 2.1 | Estructura Maven con `git mv` | 1.5 | Bajo | 0.5 |
| 2.2 | `pom.xml`: `war`, `release 17`, UTF-8, `jakarta.jakartaee-web-api` 10.0.0 `provided`, `postgresql` 42.7.x `runtime` y `finalName`. Fijar `JAVA_HOME` en 17 | 2.1 | Medio: versiones y JDK por omisión 24 | 2 |
| 2.3 | 30 imports `javax` a `jakarta` y 2 referencias en `web.xml` | 2.2 | Bajo | 1 |
| 2.4 | Beans a CDI (`@Named` + ámbito) y `@Inject Identificado` en `LoginJB` | 2.3 | **Alto**: el login puede fallar sin dar error (M1) | 3 |
| 2.5 | `Serializable` en `Usuario`, `Articulo` y los beans de sesión | 2.4 | Bajo | 0.5 |
| 2.6 | `web.xml` 6.0, `beans.xml` (`annotated`) y `glassfish-web.xml` en lugar de `context.xml` | 2.3 | Medio | 1.5 |
| 2.7 | Namespaces `jakarta.*` en las 16 vistas y plantillas | 2.2 | Bajo (conservar LF o CRLF según el archivo) | 1 |
| 2.8 | APIs obsoletas en `AccesoDatos`; decidir la alternativa a `finalize()` (decidido: se difiere a 2b.8) | 2.2 | Medio: cambia cuándo se cierra la conexión | 1.5 |
| 2.9 | Instrucciones para crear `tiendasw` en LATIN1 y cargar los scripts (`client_encoding`) | — | Medio: codificación; el `INSERT` de `opp` falla de forma esperada | 1.5 |
| 2.10 | JUnit 5 para los 3 validadores, documentando el comportamiento actual de `ValidarFechaSalida` | 2.4 | Bajo | 3 |
| 2.11 | Pruebas de integración de acceso a datos (decidir entre PostgreSQL local y Testcontainers) | 2.8, 2.9 | Medio: correspondencia de tipos de `pgjdbc` 42 | 5 |
| 2.12 | Desplegar en GlassFish 7.1.1 con JDK 17 y verificar los 41 flujos en `docs/02-verificacion.md` | 2.4 a 2.11 | **Alto**: primera ejecución real (fechas, JSTL, mensajes P1 a P3) | 8 |
| 2.13 | Repetir el despliegue en GlassFish 8.0.5 con JDK 21. **Fuera de alcance (D-019): no se ejecuta** | 2.12 | Medio | 3 |
| | *Subtotal de la fase 2. Etiqueta `v2.0-jakarta`* | | | *31.5* |
| **Fase 2b: correcciones** (una tarea y un commit `fix` cada una) | | | | |
| 2b.1 | `PreparedStatement` en `Articulo` (listar, buscar, alta, cambio, baja); requiere métodos parametrizados en `AccesoDatos` | 2.11, `v2.0-jakarta` | Medio: no alterar los tipos devueltos | 4 |
| 2b.2 | `PreparedStatement` en el login (`Usuario` y `Cliente`) | 2b.1 | Bajo | 1.5 |
| 2b.8 | **Obligatoria.** Cierre determinista de conexiones (`AutoCloseable` o `try-with-resources`) en todas las llamadas a `AccesoDatos` y eliminación de `finalize()`. Numerada al final para no cambiar 2b.3 a 2b.7 | 2b.1, 2b.2 | Medio: cambia cuándo se cierra la conexión (también en los caminos de error) | 2 |
| 2b.3 | `almacena()` verifica el rol de administrador | 2.4 | Bajo | 1 |
| 2b.4 | `YYYY` a `yyyy` y fecha del cambio sin el día sumado (unificar la zona horaria) | 2.12 | Medio: depende de la zona horaria | 2 |
| 2b.5 | `oEdicion` no conserva el artículo anterior | 2.12 | Medio: estado de sesión | 1.5 |
| 2b.6 | Existencia 0 y condiciones mal escritas en `Articulo` | 2b.1 | Bajo | 1 |
| 2b.7 | Script: cliente `opp026` válido e índices | 2.9 | Bajo | 1.5 |
| | *Subtotal de la fase 2b* | | | *14.5* |
| **Fase 3: filtrado y paginación** (rama `feature/filtrado-paginacion`) | | | | |
| 3.1 | Diseño: campos de filtro (de `articulo`), consultas, estado de la página y archivos afectados, para tu aprobación | 2b.1 | Medio | 2 |
| 3.2 | Consultas parametrizadas: conteo y página con `LIMIT`/`OFFSET`, orden estable, `bajalogica=0` y escape de `%`, `_` y `'` | 3.1 | Medio | 4 |
| 3.3 | `ConsultaArticulos`: filtro, página, tamaño configurable, vuelta a la página 1 al filtrar y página fuera de rango sin error | 3.2 | Medio: el bean es de petición, así que el estado viaja en la petición | 3 |
| 3.4 | `consultarCatalogo.xhtml`: formulario de filtro, total, paginador y mensaje "sin resultados", con la plantilla y los estilos existentes | 3.3 | Bajo | 3 |
| 3.5 | Pruebas: sin filtro, con filtro, combinación, sin resultados, primera y última página, y caracteres especiales | 3.2 a 3.4 | Medio | 5 |
| 3.6 | Verificación desplegada y unión a `develop` | 3.5 | Bajo | 1.5 |
| | *Subtotal de la fase 3. Etiqueta `v2.1`* | | | *18.5* |
| **Fase 4: documentación** | | | | |
| 4.1 | `README.md`, probando las instrucciones desde cero | 3.6 | Medio: debe funcionar en un entorno limpio | 4 |
| 4.2 | `CHANGELOG.md` (v1.0, v2.0 y v2.1) | 3.6 | Bajo | 1.5 |
| 4.3 | `docs/resumen-presentacion.md` | 4.1, 4.2 | Bajo | 3 |
| | *Subtotal de la fase 4* | | | *8.5* |
| | **Total restante** | | | **74.5** |

### 11.4 Dependencias y estado de compilación

```
1.5 → 2.1 → 2.2 ─┬→ 2.3 ─┬→ 2.4 → 2.5 ─┐
                 │       └→ 2.6 ───────┤
                 ├→ 2.7 ───────────────┤
                 └→ 2.8 ─┐             ├→ 2.10 ─┐
           2.9 ──────────┴→ 2.11 ──────┴────────┴→ 2.12 → 2.13 → [v2.0-jakarta]
[v2.0-jakarta] → 2b.1 → 2b.2 → 2b.8     2b.1 → 2b.6     2b.3, 2b.4, 2b.5, 2b.7 (independientes)
2b.1 → 3.1 → 3.2 → 3.3 → 3.4 → 3.5 → 3.6 → [v2.1] → 4.1, 4.2 → 4.3
```

- **Ruta crítica:** 2.1 → 2.2 → 2.3 → 2.4 → 2.12 → 2b.1 → fase 3.
- **El proyecto deja de compilar** con 2.2, porque el `pom.xml` usa la API Jakarta y el código todavía importa `javax`. Sigue sin compilar en 2.3, porque `javax.faces.bean` no tiene equivalente en `jakarta.faces`, y **vuelve a compilar al terminar 2.4**.
- Desde 2.8 queda 1 aviso de compilación (`finalize()`, `AccesoDatos.java:57`) hasta 2b.8 (D-010).
- Hasta 2.12 no hay ninguna ejecución real. Los riesgos marcados como "alto" solo se cierran allí.
- Las tareas 2.10 y 2.11 aportan la red de seguridad que necesitan 2b.1 y la fase 3.

### 11.5 Riesgos principales y mitigación

| # | Riesgo | Mitigación |
|---|---|---|
| R1 | El login con CDI no conserva al usuario identificado (M1) | `@Inject` en 2.4; verificar L-01, L-10, O-01 y C-03 en 2.12 |
| R2 | Las fechas dependen de la zona horaria (E-02, E-10) | Fijar y registrar la zona de la JVM en 2.12; corregir en 2b.4 |
| R3 | Diferencias entre Mojarra 2.1 y 4.0 con JSTL dentro de tablas y mensajes sin `h:messages` (M9, P1) | Verificar C-01, C-02 y los flujos de error en 2.12 |
| R4 | GlassFish no aporta JSTL, o `jakarta.tags.core` no se resuelve | Comprobarlo en el primer despliegue (2.12); si falta, declarar la implementación con el alcance correcto |
| R5 | `pgjdbc` 42 devuelve otro tipo y los *casts* de `Articulo` fallan | Pruebas de integración en 2.11, antes del despliegue |
| R6 | Codificación LATIN1 y acentos mal cargados | Instrucciones de 2.9 y una prueba con texto acentuado en 2.11 |
| R7 | Maven compila con JDK 24 en lugar de 17 | `JAVA_HOME` explícito y `release 17` en 2.2; registrar `mvn -v` en cada verificación |
| R8 | Los flujos de cliente (C-04) no se pueden probar con los datos originales | Marcarlos como "no alcanzable" en la fase 2; probarlos después de 2b.7 |
| R9 | Diffs contaminados por cambios de final de línea | Editar conservando el final de línea de cada archivo y revisar `git diff --stat` antes de cada commit |
