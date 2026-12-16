# Registro de decisiones

Cada entrada indica qué había, qué se cambió, por qué y qué alternativa se descartó.

## D-001. `.gitignore` en la raíz (tarea 0.2)

- **Qué había:** no existía `.gitignore`. El primer commit (`11c97df`) incluye archivos generados: `Proyecto/proyectoUII/build/` (358 archivos, con `.class` y los JAR de `WEB-INF/lib`), `Proyecto/proyectoUII/dist/proyectoUII.war` y `Proyecto/proyectoUII/nbproject/private/` (rutas locales de Windows del autor original). También incluye los respaldos automáticos de Visual Paradigm `Proyecto/VP/proyecto JSF UII.vpp~3` y `~4`.
- **Qué se cambió:** se creó `.gitignore` con las salidas de construcción (`build/`, `dist/`, `target/`), `**/nbproject/private/` (con `**/` porque un patrón con `/` intermedio queda anclado a la raíz y la carpeta está en `Proyecto/proyectoUII/`), `sesiones/`, archivos de IDE y del sistema operativo, `*.vpp~*`, `.github/modernize/` y `/CLAUDE.md`.
- **Por qué:**
  - Los archivos generados se reconstruyen desde el código y ensucian los diffs de la migración.
  - `.github/modernize/` contiene hooks y telemetría de la extensión de VS Code *GitHub Copilot App Modernization*, ajenos a la aplicación. Hoy la ignoran dos `.gitignore` internos de la extensión, pero se agrega a la raíz para no depender de que la extensión los conserve.
  - Los `.vpp~N` son respaldos del editor, no entregables. El `.vpp` principal sí se conserva.
  - `CLAUDE.md` contiene instrucciones locales del asistente y no forma parte del entregable (decisión del autor).
- **Alternativa descartada:** dejar `.github/modernize/` solo con los `.gitignore` internos de la extensión; se descartó porque la extensión puede regenerarlos o cambiarlos.
- **Nota:** `.gitignore` no afecta a los archivos que ya están versionados. Dejar de versionarlos es la tarea 0.3 (`git rm --cached`). Siguen disponibles en el historial y en la etiqueta `v1.0-original-2012`.

## D-002. Proyecto Maven en la raíz, copiado del original (tareas 1.7 y 2.1)

- **Qué había:** el plan inicial era mover con `git mv` los fuentes de `Proyecto/proyectoUII/` (`src/java`, `src/conf`, `web`) a la estructura de Maven dentro de esa misma carpeta, y poner ahí el `pom.xml`.
- **Qué se cambió:** el proyecto Maven va en la raíz del repositorio. Los fuentes se **copiaron** con `cp -a` a `src/main/java`, `src/main/resources` y `src/main/webapp` (351 archivos, commit `6307609`). `Proyecto/` queda intacto y solo se lee.
- **Por qué:** el original de 2012 queda disponible tal cual en `develop`, sin tener que volver a la etiqueta `v1.0-original-2012`, y sirve de referencia para comparar el comportamiento. Cada diff de la migración muestra el cambio sobre la copia, mientras el original sigue a la vista.
- **Verificación de la copia:** `diff -r` sin diferencias en los tres árboles, el mismo número de archivos con CRLF antes y después (14, 1 y 13), y `git status` sin cambios en `Proyecto/`.
- **Alternativa descartada:** `git mv` dentro de `Proyecto/proyectoUII/`. Conservaba el historial de cada archivo como renombre, pero dejaba el original sin construcción posible (el `nbproject/project.properties` de NetBeans apunta a `src/java` y `web`) y mezclaba en la misma carpeta el proyecto viejo y el nuevo.
- **Consecuencia:** el repositorio guarda dos copias de los fuentes. `git log --follow` sobre `src/main/...` no llega a la historia de `Proyecto/`; para ver el original se usa la ruta `Proyecto/proyectoUII/`.

## D-003. `pom.xml` (tarea 2.2)

- **Qué había:** construcción con Ant de NetBeans 7.2 (`nbproject/build-impl.xml`), con los JAR copiados a mano en el WAR: `jsf-api.jar`, `jsf-impl.jar`, `jstl.jar`, `standard.jar` y `postgresql-9.1-901.jdbc4.jar`. `src/conf/MANIFEST.MF` se usaba como manifiesto del WAR (`build-impl.xml:146` y `:983`).
- **Qué se cambió:** `pom.xml` en la raíz:
  - `packaging` `war`, `finalName` `proyectoUII`, `maven.compiler.release` 17 y codificación UTF-8 (la que declaraba NetBeans en `source.encoding`; los fuentes son ASCII o UTF-8).
  - `jakarta.platform:jakarta.jakartaee-web-api:10.0.0` con alcance `provided`. Sustituye a `jsf-api`, `jsf-impl`, `jstl` y `standard`: Faces 4.0, CDI 4.0, Servlet 6.0 y la API de JSTL 3.0 vienen en ella, y GlassFish 7.1.1 aporta las implementaciones (Mojarra 4.0.15, Weld 5.1.6.Final y JSTL 3.0.2, según el `glassfish-parent` 7.1.1). Por eso ya no van JAR de JSF ni de JSTL en `WEB-INF/lib`.
  - `org.postgresql:postgresql:42.7.15`, alcance `runtime`: el código carga el driver por nombre (`AccesoDatos.java:38`), así que no hace falta para compilar. Arrastra `checker-qual` 3.55.1, que el propio driver declara con alcance `runtime`; se deja.
  - Versiones fijas de los plugins: clean 3.5.0, resources 3.5.0, compiler 3.16.0, surefire 3.6.1 y war 3.5.1. Sin fijarlas, Maven 3.8.7 usa las de su POM base (compiler 3.1, sin el parámetro `release`).
  - `MANIFEST.MF` se excluye de los recursos y se usa como manifiesto del WAR (`maven-war-plugin` → `archive/manifestFile`), igual que en NetBeans. Si no, Maven lo copiaría a `WEB-INF/classes/MANIFEST.MF`.
  - `groupId` `proyectouii` y `version` `2.0-SNAPSHOT`: el original no tenía coordenadas Maven. Son valores elegidos aquí y se pueden cambiar sin afectar a la aplicación.
- **Por qué:** lo pide la tarea 2.2. Las versiones se comprobaron en Maven Central el 2026-12-15. Se eligieron las últimas versiones estables (no las betas 4.0.0) compatibles con el Maven instalado (3.8.7): surefire 3.7.0 exige Maven 3.9.0, por eso se quedó en 3.6.1, que exige 3.6.3.
- **Alternativas descartadas:**
  - `jakarta.jakartaee-web-api` 11.0.0, la más reciente: es Jakarta EE 11, que GlassFish 7.1.1 no implementa.
  - Agregar JSTL por separado: no hace falta, porque `jakarta.jakartaee-web-api` 10.0.0 ya incluye `jakarta.servlet.jsp.jstl-api` 3.0.0.
  - Dejar `MANIFEST.MF` en los recursos sin más: dejaba un archivo suelto en la raíz del classpath y el WAR no usaba el manifiesto del proyecto.
- **Verificación (JDK 17, Maven 3.8.7):**
  - `mvn clean package` falla al compilar, como se esperaba: 89 errores, todos por paquetes `javax.faces.*` y `javax.servlet.*` en 8 archivos (Maven imprime cada uno dos veces). `AccesoDatos.java` solo da los avisos de APIs obsoletas ya listados en el diagnóstico. Se corrige en la tarea 2.3 y el proyecto vuelve a compilar al terminar la 2.4.
  - `mvn clean package -Dmaven.main.skip=true` genera `target/proyectoUII.war`: el mismo contenido que `src/main/webapp`, más `postgresql-42.7.15.jar` y `checker-qual-3.55.1.jar` en `WEB-INF/lib`, sin clases (no se compiló).

## D-004. Paquetes `javax.*` a `jakarta.*` (tarea 2.3)

- **Qué había:** 30 imports `javax.faces.*` y `javax.servlet.*` en 8 archivos `.java`, y 2 referencias en `web.xml`: el parámetro `javax.faces.PROJECT_STAGE` y la clase `javax.faces.webapp.FacesServlet`.
- **Qué se cambió:** solo el prefijo `javax` pasa a ser `jakarta`. En los `.java` se reemplazó únicamente en las líneas que empiezan por `import javax.faces.` o `import javax.servlet.`. En `web.xml` se cambiaron solo esas dos cadenas exactas. No queda ninguna referencia a `javax` en `src/main`. Se respetaron los finales de línea: los `.java` siguen en CRLF y `web.xml` en LF.
- **Por qué:** desde Jakarta EE 9, las APIs de Faces y Servlet están en el espacio de nombres `jakarta`, y Faces 4.0 ya no reconoce los nombres `javax.faces.*` en `web.xml`. Si quedara `javax.faces.PROJECT_STAGE`, el parámetro se ignoraría sin dar error.
- **Estado intermedio:** los 8 imports de `javax.faces.bean` pasan a `jakarta.faces.bean`, el nombre que tuvieron en Faces 3.0 (Jakarta EE 9). Faces 4.0 eliminó ese paquete, así que esos 4 beans no compilan hasta la tarea 2.4, que los reemplaza por CDI (`jakarta.inject.Named` y `jakarta.enterprise.context`).
- **Alternativa descartada:** dejar los 8 imports de `javax.faces.bean` sin tocar hasta la 2.4. Se descartó porque la tarea pide renombrar los 30 imports y comprobar que no queda `javax`. Así, el diff de la 2.4 muestra solo el cambio de modelo (beans de JSF a CDI) y no el cambio de nombre.
- **Verificación (JDK 17, Maven 3.8.7):** `mvn -B clean package` sigue fallando, pero los errores bajan de 89 a 16. Todos son `package jakarta.faces.bean does not exist` y los símbolos `ManagedBean`, `RequestScoped` y `SessionScoped`, en `ConsultaArticulos`, `EdicionArticulo`, `Identificado` y `LoginJB`. Los 3 validadores, `FiltroAcceso` y `AccesoDatos` ya compilan contra la API de Jakarta EE 10.

## D-005. Beans de JSF a CDI y `@Inject Identificado` en `LoginJB` (tarea 2.4)

- **Qué había:** los 4 beans eran beans gestionados de JSF (`@ManagedBean(name="oX")` con el ámbito de `javax.faces.bean`). `LoginJB.login()` creaba el usuario identificado a mano y lo guardaba en la sesión con su nombre EL:

  ```java
  oIdentificado = new Identificado();
  oIdentificado.setUsuario(oUsu);
  HttpSession session = (HttpSession)facesContext.getExternalContext().getSession(false);
  session.setAttribute("oIdentificado", oIdentificado);
  ```

  En JSF 2.1 esto funcionaba porque los beans de sesión de JSF se guardan como atributos de la sesión con su nombre. `#{oIdentificado}` encontraba el objeto nuevo y el menú y el catálogo mostraban al usuario identificado.
- **Qué se cambió:**
  - `@ManagedBean(name="oX")` → `@Named("oX")`, con el ámbito de `jakarta.enterprise.context` (`RequestScoped` o `SessionScoped`), según la tabla de `CLAUDE.md`. Se conservan los 4 nombres EL (`oConsArticulos`, `oEdicion`, `oIdentificado`, `oLogin`), así que las vistas no cambian.
  - `LoginJB` recibe `Identificado` con `@Inject` y en las dos ramas del login hace solo `oIdentificado.setUsuario(oUsu)`. Se eliminaron el `new Identificado()`, el `getSession(false)` y el `setAttribute`, y también la variable `facesContext` de `login()`, que ya no se usaba. `logout()` no cambia: sigue invalidando la sesión y devolviendo `"index"`.
- **Por qué:** `jakarta.faces.bean` no existe en Faces 4.0. Además, CDI guarda sus beans de sesión en su propio almacenamiento, no como atributo con el nombre EL. Si se hubiera dejado el `setAttribute`, el código compilaría, pero `#{oIdentificado}` seguiría resolviendo el bean CDI vacío: el login devolvería `"index"` y el usuario no quedaría identificado, sin ningún error (riesgo M1 del diagnóstico).
- **Mismo resultado:** el valor que devuelve `login()` es el mismo en todos los casos: `"index"` si coincide como cliente o como usuario, `"failure"` si no coincide y `"error"` si hay una excepción. El estado de la sesión también es el mismo: tras un login correcto, `#{oIdentificado.usuario}` es el `Cliente` o el `Usuario` encontrado, y tras un login fallido no cambia. La diferencia es interna: antes se reemplazaba el objeto de la sesión por uno nuevo y ahora se modifica el bean de sesión existente, que solo guarda el usuario.
- **Diferencia en un caso límite:** el original lanzaba `NullPointerException` (y devolvía `"error"`) si `getSession(false)` daba `null`. No ocurre en la práctica: con el guardado de estado en el servidor (el valor por omisión, `web.xml` no lo cambia) la sesión ya existe al enviar el formulario, y si caducó, JSF lanza `ViewExpiredException` antes de llegar a la acción. Con CDI el proxy de sesión la crea si hace falta.
- **Consecuencia en código sin uso:** `FiltroAcceso.java:25` lee `session.getAttribute("oIdentificado")`, que con CDI siempre es `null`. El filtro no está declarado en `web.xml` y, por la decisión 3, se migra pero no se repara. Si algún día se activa, tendrá que inyectar `Identificado`.
- **Alternativas descartadas:**
  - Conservar el `setAttribute` con el nombre `oIdentificado`: no tiene efecto con CDI (ver arriba).
  - Buscar el bean por programa (`CDI.current().select(Identificado.class)`): hace lo mismo que `@Inject` con más código, y `CLAUDE.md` pide `@Inject`.
  - Mover la sesión a un nuevo ID tras el login (`changeSessionId`): corregiría la fijación de sesión, pero cambia el comportamiento. Queda fuera de la fase 2.
- **Verificación:** con JDK 17, `mvn -B clean package` termina con exit 0 y `BUILD SUCCESS`, genera 14 clases con versión de bytecode 61 (Java 17) y empaqueta `target/proyectoUII.war`. Solo quedan los avisos de APIs obsoletas de `AccesoDatos` (tarea 2.8). Ni el despliegue ni el flujo de login se han ejecutado todavía: se verifican en la tarea 2.12 (flujos L de la matriz).

## D-006. `Serializable` en el modelo y en los beans de sesión (tarea 2.5)

- **Qué había:** los 4 beans ya implementaban `Serializable` desde 2012; solo `Identificado` y `LoginJB` declaraban `serialVersionUID`. `Usuario`, `Cliente` (que hereda de `Usuario`) y `Articulo` no eran serializables y guardan un campo `AccesoDatos oAD`, que contiene una `java.sql.Connection` (no serializable). Los beans de sesión guardan estos objetos: `Identificado.oUsu` es un `Usuario` o un `Cliente`, y `EdicionArticulo.oArticulo` es un `Articulo`.
- **Qué se cambió:**
  - `Usuario` y `Articulo` implementan `Serializable` y declaran `serialVersionUID = 1L`. `Cliente` es serializable por herencia y también declara `serialVersionUID = 1L`.
  - El campo `oAD` pasa a ser `transient` en las tres clases (`Cliente` tiene su propio `oAD`, que oculta al de `Usuario`).
  - `EdicionArticulo`, bean de sesión, declara `serialVersionUID = 1L`.
- **Por qué:** CDI exige que los beans con ámbito de sesión se puedan pasivar, y GlassFish serializa la sesión al persistirla o replicarla. Que el bean implemente `Serializable` no basta: todo lo que contiene tiene que serializarse también. `oAD` se marca `transient` porque una conexión no se puede serializar. Normalmente vale `null` entre llamadas, pero si `conectar()` lanza una excepción queda asignado (`oAD = new AccesoDatos()` se ejecuta antes que `conectar()`). En ese caso, sin `transient`, la serialización fallaría.
- **Mismo comportamiento:** mientras la sesión está en memoria no cambia nada; `transient` y `serialVersionUID` solo afectan a la serialización. Tras deserializar, `oAD` vale `null` y el siguiente acceso entra por la rama `if (oAD == null)`, que crea una conexión nueva, que es lo que ya pasa en el flujo normal.
- **Alternativas descartadas:**
  - Hacer `AccesoDatos` serializable: arrastraría la `Connection`, que no lo es.
  - Quitar el campo `oAD` y usar una variable local: cambia el código de acceso a datos, que se rehace en la fase 2b con `PreparedStatement`.
  - Agregar `serialVersionUID` a `ConsultaArticulos`: es de ámbito de petición y nunca se serializa. Queda el aviso `-Xlint:serial` correspondiente.
  - `Venta` y `Direccion` no se tocan: no se usan y no se guardan en la sesión (decisión 3).
- **Verificación (JDK 17):**
  - `mvn -B clean package` termina con exit 0 y `BUILD SUCCESS`.
  - Una prueba temporal, fuera del repositorio, serializa y deserializa `Identificado` con `Usuario`, `Identificado` con `Cliente` y `EdicionArticulo` con `Articulo`, con `oAD` en `null` y con `oAD` asignado. Antes del cambio, los 6 casos fallan con `NotSerializableException` (`modelo.Usuario`, `modelo.Cliente` y `modelo.Articulo`). Después, los 6 pasan y conservan la clave, el tipo de usuario, `isAdministrador`, `isCliente` y los campos del artículo, y `oAD` vale `null` tras deserializar.
  - `javac -Xlint:serial` solo avisa de `ConsultaArticulos`.
  - La pasivación real en GlassFish no se probó; el despliegue es la tarea 2.12.

## D-007. Descriptores: `web.xml` 6.0, `beans.xml` y `glassfish-web.xml` (tarea 2.6)

- **Qué había:**
  - `WEB-INF/web.xml` versión 3.0, con el espacio de nombres `http://java.sun.com/xml/ns/javaee`.
  - `META-INF/context.xml` de Tomcat: `<Context antiJARLocking="true" path="/proyectoUII"/>`.
  - No había `beans.xml`.
- **Qué se cambió:**
  - `web.xml`: solo la cabecera (línea 2), que pasa a `version="6.0"` con el espacio de nombres `https://jakarta.ee/xml/ns/jakartaee` y el esquema `web-app_6_0.xsd`. El contenido se conserva igual: `PROJECT_STAGE` `Development`, `FacesServlet` con `load-on-startup` 1, mapeo `/faces/*`, sesión de 30 minutos y página de bienvenida `faces/index.xhtml`.
  - `WEB-INF/beans.xml` nuevo: CDI 4.0 con `bean-discovery-mode="annotated"`.
  - `WEB-INF/glassfish-web.xml` nuevo: `context-root` `/proyectoUII`, con el DOCTYPE que el propio GlassFish 7.1.1 trae en `lib/dtds/glassfish-web-app_3_0-1.dtd`.
  - Se eliminó `META-INF/context.xml` (y la carpeta `META-INF/` de `src/main/webapp`, que quedó vacía). El original en `Proyecto/` lo conserva.
- **Por qué:**
  - Servlet 6.0 es la versión de Jakarta EE 10.
  - `beans.xml` con `annotated` deja explícito qué clases son beans: solo las que llevan una anotación de ámbito, como los 4 beans de `modelo.jbs`. Es el modo por omisión de CDI 4.0; el archivo documenta la decisión y evita que alguien lo cambie a `all` sin darse cuenta.
  - `context.xml` solo lo lee Tomcat. GlassFish lo ignora, y `antiJARLocking` ni siquiera existe desde Tomcat 8. En GlassFish, la ruta de contexto se fija en `glassfish-web.xml`. Ahí se mantiene `/proyectoUII`, que coincide con el `path` de 2012, con el nombre del WAR (`finalName`) y con las URL de la matriz de flujos.
- **Comportamiento conservado a propósito:** con el `FacesServlet` declarado en `web.xml`, Faces 4.0 no agrega mapeos automáticos, así que se sigue usando solo `/faces/*`. Pedir `/proyectoUII/index.xhtml` sin `/faces/` seguirá devolviendo el código fuente de la vista, como en el original (hallazgo de `web.xml:12-15` en el diagnóstico). Se comprueba en la tarea 2.12 y no se corrige en la fase 2.
- **Alternativas descartadas:**
  - Mantener `context.xml` junto a `glassfish-web.xml`: sería configuración muerta en GlassFish. Si algún día se despliega en Tomcat, el original está en `Proyecto/`.
  - `bean-discovery-mode="all"`: convertiría en beans también `Articulo`, `Usuario`, `Cliente`, etc., que no lo son en el original.
  - Agregar `parameter-encoding` u otras opciones de GlassFish: no estaban en el original. Se evaluarán solo si la verificación de la tarea 2.12 muestra diferencias con los acentos.
- **Verificación:**
  - `xmllint --nonet` con los esquemas y el DTD que trae GlassFish 7.1.1: `web.xml` (contra `web-app_6_0.xsd`), `beans.xml` (contra `beans_4_0.xsd`) y `glassfish-web.xml` (contra su DTD) validan. Como control negativo, un `web.xml` con un elemento mal escrito no valida.
  - Con JDK 17, `mvn -B clean package` termina con `BUILD SUCCESS`. El WAR contiene `WEB-INF/web.xml`, `WEB-INF/beans.xml` y `WEB-INF/glassfish-web.xml`, y ya no `META-INF/context.xml`.
  - Todavía no se ha desplegado (tarea 2.12).

## D-008. Espacios de nombres Jakarta en las vistas (tarea 2.7)

- **Qué había:** las 16 vistas y plantillas `.xhtml` (7 en `src/main/webapp/` y 9 en `WEB-INF/facelets/templates/`, incluidas las que no se usan: `consultarCatalogo_1`, `consultarCatalogo_2` y `registrarCliente`) declaraban 39 espacios de nombres con URI de Sun: `http://java.sun.com/jsf/html` (16), `http://java.sun.com/jsf/facelets` (10), `http://java.sun.com/jsf/core` (7) y `http://java.sun.com/jsp/jstl/core` (6).
- **Qué se cambió:** solo esas 39 URI, por las de Faces 4.0: `jakarta.faces.html`, `jakarta.faces.facelets`, `jakarta.faces.core` y `jakarta.tags.core`. Los prefijos (`h`, `ui`, `f`, `c`), el contenido y los finales de línea quedan igual: `plantilla.xhtml` y `plantillaIndex.xhtml` siguen en CRLF y las otras 14 en LF. No queda ninguna referencia a `java.sun.com` en `src/main/webapp`.
- **Por qué:** Faces 4.0 introduce los URN `jakarta.*` como nombres oficiales de las bibliotecas de etiquetas. Las URI antiguas siguen aceptándose por compatibilidad, pero están obsoletas y se pueden retirar en versiones futuras. `jakarta.tags.core` es la URI de JSTL 3.0. Las etiquetas `c:` de las vistas las procesa el propio Facelets de Mojarra, así que no hace falta ninguna biblioteca más en el WAR.
- **Alternativa descartada:** las URI `http://xmlns.jcp.org/jsf/*` de JSF 2.2 a 3.0: también están obsoletas en Faces 4.0.
- **Verificación:**
  - Después del reemplazo, `grep java.sun.com` en `src/main/webapp` no encuentra nada, y hay 39 declaraciones `jakarta.*` (16/10/7/6).
  - El `git diff` tiene 39 líneas cambiadas en 16 archivos, y cada una solo difiere en la URI.
  - El número de retornos de carro de cada archivo no cambió.
  - Las 16 vistas son XML bien formado, igual que las originales: `xmllint --nonet --loaddtd` da 0 errores en las nuevas y en las de `Proyecto/`. Se resolvió el DTD de XHTML con `com/sun/faces/xhtml/default.dtd`, el que usa Facelets dentro del `jakarta.faces.jar` de GlassFish 7.1.1. Sin ese DTD salen 82 errores, que son solo entidades HTML como `&aacute;` o `&nbsp;`.
  - Con JDK 17, `mvn -B clean package` termina con exit 0.
  - El renderizado de las vistas no se ha comprobado; se verifica al desplegar (tarea 2.12).

## D-009. APIs obsoletas de Java en `AccesoDatos` (tarea 2.8)

- **Qué había:** con JDK 17, `AccesoDatos` daba 6 avisos de compilación:
  - Línea 38: `Class.forName("org.postgresql.Driver").newInstance()`, obsoleto desde JDK 9.
  - Líneas 153, 161, 164 y 170: `new Float(...)`, `new Long(...)`, `new Integer(...)` y `new Double(...)`, obsoletos y marcados para eliminación.
  - Líneas 56-60: `finalize()`, obsoleto desde JDK 9 y marcado para eliminación desde JDK 18.
- **Qué se cambió:**
  - Línea 38: `.newInstance()` → `.getDeclaredConstructor().newInstance()`.
  - Líneas 153-170: `new X(valor)` → `X.valueOf(valor)`, con el mismo tipo en cada caso.
  - `finalize()` **no se cambió**: decisión del autor, que lo deja para la fase 2b.
- **Por qué:**
  - `getDeclaredConstructor().newInstance()` es el reemplazo que indica la documentación de `Class.newInstance()`. Crea la misma instancia del driver. La única diferencia es que, si el constructor lanzara una excepción, llegaría envuelta en `InvocationTargetException`, pero todos los métodos que llaman a `conectar()` capturan `Exception`, así que el resultado no cambia.
  - `valueOf` devuelve un objeto del mismo tipo y valor; puede reutilizar instancias de una caché, pero el código nunca compara estos objetos con `==`. `Articulo` y `Usuario` los leen con un cast y `floatValue()`, `intValue()` o `shortValue()`.
  - `finalize()` cierra la conexión cuando el recolector de basura destruye el objeto. En el flujo normal la conexión ya está cerrada (`desconectar()`), pero cuando hay una excepción entre `conectar()` y `desconectar()` es lo único que la cierra, porque `Usuario`, `Cliente` y `Articulo` no usan `finally`. Sigue funcionando en JDK 17 y 21. Cualquier sustituto cambia cuándo o cómo se cierra la conexión, así que se preguntó al autor.
- **Alternativas propuestas para `finalize()` (el autor eligió dejarlo hasta la 2b):**
  - `java.lang.ref.Cleaner` registrado en `conectar()`: mantiene el mismo momento de cierre sin API obsoleta.
  - Quitarlo sin reemplazo y confiar en el limpiador interno del driver 42.7.15 (`PgConnection` tiene los campos `leakHandle`, `finalizeAction` y `cleanable`; deducido del bytecode, no ejecutado).
  - `AutoCloseable` con `try-with-resources` en las clases del modelo: cierra siempre la conexión, pero cambia el comportamiento (corrige la fuga). Encaja con la fase 2b, que rehace esas consultas con `PreparedStatement`.
- **Alternativa descartada para `Class.forName(...).newInstance()`:** dejar solo `Class.forName(...)`, o quitarlo por completo (JDBC 4 carga el driver solo). Equivale en la práctica, pero se eligió el reemplazo literal para no cambiar lo que el código hace.
- **Verificación:**
  - `javac --release 17 -Xlint:deprecation,removal` solo avisa de `finalize()` en la línea 57; antes eran 6 avisos.
  - Una prueba temporal, fuera del repositorio, llama a `convierteAVector` con un `ResultSet` simulado (columnas `REAL`, `VARCHAR` con comillas, `INTEGER`, `SMALLINT`, `DOUBLE`, `NUMERIC` y `DATE`). Se ejecutó con la clase compilada en 2012 (`Proyecto/proyectoUII/build/.../AccesoDatos.class`) y con la nueva: la salida es idéntica (mismos tipos y valores) con JDK 17 y con JDK 21. La prueba también carga el driver con `getDeclaredConstructor().newInstance()` y comprueba que `DriverManager` lo encuentra.
  - Con JDK 17, `mvn -B clean package` termina con `BUILD SUCCESS`.
  - Las consultas contra la base real se verifican en las tareas 2.11 y 2.12.

## D-010. Aviso de compilación pendiente: `finalize()` (tarea 2.8b)

- **Aviso:** `src/main/java/modelo/AccesoDatos.java:57`, en el método `public void finalize() throws Exception`. Con `javac --release 17 -Xlint:deprecation,removal`, tanto con JDK 17 como con JDK 21, el texto es: `warning: [deprecation] finalize() in Object has been deprecated`. Maven no lo muestra por defecto: imprime la nota `AccesoDatos.java uses or overrides a deprecated API`. Es el único aviso de obsolescencia que queda en el proyecto desde la tarea 2.8; antes eran 6.
- **Por qué se difiere:** `finalize()` es lo único que cierra la conexión cuando una excepción ocurre entre `conectar()` y `desconectar()`, porque `Usuario`, `Cliente` y `Articulo` no usan `finally`. Cualquier sustituto cambia cuándo o cómo se cierra la conexión, y la fase 2 tiene que conservar el comportamiento para poder compararlo con el original. Sigue funcionando en JDK 17 y en JDK 21: la finalización está activada por omisión, aunque `finalize()` está marcado para eliminación desde JDK 18 (JEP 421). El autor eligió dejarlo como está (D-009).
- **Cuándo se resuelve:** en la nueva tarea **2b.8**, obligatoria: cierre determinista de conexiones (`AutoCloseable` o `try-with-resources`) en todas las llamadas a `AccesoDatos`, y eliminación de `finalize()`. Va junto con el `PreparedStatement`: depende de 2b.1 y 2b.2, que rehacen esas mismas llamadas. Lleva el número 8 para no cambiar los números de 2b.3 a 2b.7, que el diagnóstico cita en los hallazgos y los riesgos.
- **Documentos actualizados:** `CLAUDE.md` (lista de la fase 2b) y `docs/01-diagnostico.md`:
  - Fila de `finalize()` en la sección 7.
  - Hallazgo M8.
  - Fila 2.8 y nueva fila 2b.8 del plan.
  - Subtotal de la fase 2b, que pasa de 12,5 h a 14,5 h, y total, que pasa de 72,5 h a 74,5 h.
  - Grafo de dependencias.
  - `docs/01-diagnostico.pdf` regenerado.
- **Riesgo hasta la 2b.8:** si un JDK futuro desactiva la finalización (`--finalization=disabled` ya existe como opción desde JDK 18), una conexión que se pierda por una excepción no la cerraría este método. Podría cerrarla el limpiador interno del driver 42.7.15 (deducido del bytecode, no ejecutado); si no, quedaría abierta hasta que el servidor PostgreSQL la cierre. En JDK 17 y 21 con la configuración por omisión no ocurre.

## D-011. Creación de `tiendasw` y carga de los scripts en LATIN1 (tarea 2.9)

- **Qué había:** `creacion.sql` (ASCII, CRLF) no crea la base: la orden `CREATE DATABASE tiendasw ENCODING = 'LATIN1';` está dentro de un comentario, junto con el usuario y la contraseña. `llenado.sql` (CRLF) está codificado en ISO-8859-1: tiene 35 bytes acentuados (á, é, í, ñ, ó, ú) y no es UTF-8 válido. No había instrucciones de carga.
- **Qué se hizo:** `docs/03-base-de-datos.md` con los pasos, sin modificar los scripts, que siguen en `Proyecto/script/`:
  1. `CREATE DATABASE tiendasw ENCODING 'LATIN1' LC_COLLATE 'C' LC_CTYPE 'C' TEMPLATE template0`.
  2. `creacion.sql` como `postgres`, con `ON_ERROR_STOP`.
  3. `llenado.sql` como `usrtiendasw` por TCP, con `PGCLIENTENCODING=LATIN1`.
  4. Comprobación con `PGCLIENTENCODING=UTF8`.
  5. Cómo rehacer la base y tabla de solución de problemas.
- **Por qué:**
  - Codificación de la base LATIN1: es la que indica el script de 2012. El driver JDBC conversa siempre en UTF-8 y el servidor convierte, así que la aplicación lee y escribe igual que con el original. Un carácter fuera de Latin-1 se rechazará, como en 2012.
  - `TEMPLATE template0` y `LC_COLLATE`/`LC_CTYPE` `'C'`: sin ellos, la orden del comentario original falla en un clúster con configuración regional UTF-8, que es lo normal en Ubuntu y en la imagen de Docker. La configuración regional `C` no cambia el comportamiento, porque la aplicación no ordena ni compara texto en SQL (no hay `ORDER BY`, `LIKE`, `lower` ni `upper` en `src/main/java`).
  - `PGCLIENTENCODING=LATIN1`: declara la codificación real del archivo para que el servidor la interprete bien, sin convertir ni editar el script.
  - `llenado.sql` se carga con `usrtiendasw` por TCP: así se comprueba al mismo tiempo la contraseña, `pg_hba.conf` y los permisos que usará la aplicación. `creacion.sql` necesita `postgres`, porque crea el rol.
  - Los archivos se pasan con `<` y no con `-f`: `postgres` no puede leer dentro de `/home/roberto` (permisos `drwxr-x---`).
- **Lo que se conserva del original (fase 2):** el `INSERT` del cliente `opp` falla por clave foránea, porque el usuario se llama `opp026` (F8, se corrige en 2b.7). Los textos de varias líneas se guardan con `\r\n`, porque los saltos de línea CRLF quedan dentro de las cadenas. Cómo quedaban en 2012: no determinado.
- **Alternativas descartadas:**
  - Base en UTF-8 y carga con `PGCLIENTENCODING=LATIN1`: funcionaría, pero aceptaría caracteres que la base de 2012 rechazaba, así que cambia el comportamiento.
  - Convertir `llenado.sql` a UTF-8 con `iconv`: la fase 2 no modifica los scripts y `Proyecto/` es de solo lectura.
  - Configuración regional `es_ES.ISO-8859-1` o `es_MX.ISO-8859-1`: hay que generarla en el sistema operativo, no es portable y la aplicación no la necesita.
  - Crear la base dentro de `creacion.sql`: obligaría a modificar el script.
- **Verificación (2026-12-15):** en un contenedor desechable `postgres:16` (PostgreSQL 16.13, configuración regional `en_US.utf8`, publicado en `127.0.0.1:55432`), con el `psql` 16.15 de Ubuntu y las órdenes del documento. El clúster local no se tocó: no hay rol para `roberto` y `sudo` pide contraseña.
  - 3.1 → `CREATE DATABASE`. Controles negativos: la orden del comentario de 2012 da `encoding "LATIN1" does not match locale "en_US.utf8"`, y sin `template0` da `new encoding (LATIN1) is incompatible with the encoding of the template database (UTF8)`.
  - 3.2 → exit 0: 5 `CREATE TABLE`, 4 `ALTER TABLE`, 1 `CREATE ROLE` y 5 `GRANT`.
  - 3.3 → 6 `INSERT 0 1` y el error esperado `violates foreign key constraint "fkcliente229643"`, `Key (clave)=(opp)`. Control negativo: con el cliente en UTF-8 fallan los 4 artículos (`invalid byte sequence for encoding "UTF8": 0xe1 ...`) y solo entran los 2 usuarios.
  - 3.4 → `server_encoding` `LATIN1`; 4 artículos (`SW00001` `Ofimática`, existencia 4, 13, 0 y 10, todos con `bajalogica` 0), usuarios `admin` (0) y `opp026` (1), y 0 clientes. Los 35 caracteres acentuados del archivo están en la base, `tipo = 'Ofimática'` es verdadero y los 4 artículos tienen `\r\n` en `requisitoshw`.
  - Al consultar con la salida redirigida, `psql` mostró `Ofim�tica`. La causa: si la salida no va a una terminal, `psql` usa la codificación del servidor. Los bytes guardados eran correctos (`4f66696de174696361`). Por eso el apartado 3.4 fija `PGCLIENTENCODING=UTF8`.
  - JDBC con `postgresql-42.7.15` y JDK 17, como `usrtiendasw`: `client_encoding` `UTF8`, `tipo` de `SW00001` igual a `"Ofimática"` y 4 filas con `bajalogica = 0`. Tipos de columna: `precio` → `REAL`, `existencia` → `INTEGER`, `bajalogica` → `SMALLINT`, `fechasalida` → `DATE` y los textos → `VARCHAR`. Coinciden con los casos que `AccesoDatos.convierteAVector` convierte a `Float`, `Long`, `Integer` y `Date`, que son los que esperan los casts de `Articulo` (riesgo R5). Se prueba a fondo en la tarea 2.11.
  - El contenedor se detuvo y se eliminó (`--rm`), y la contraseña temporal de `postgres` se borró.

## D-012. Pruebas unitarias de los validadores con JUnit 5 (tarea 2.10)

- **Qué había:** ninguna prueba. Hay 3 validadores de Faces (`modelo.validadores`) con identificadores `modelo.ValidarUsuarioNombre`, `modelo.ValidarUsuarioPsswd` y `modelo.ValidarFechaSalida`.
- **Qué se hizo:**
  - `org.junit.jupiter:junit-jupiter:5.14.5` en el `pom.xml` con alcance `test`. Es la última 5.x en Maven Central el 2026-12-15 y funciona con Java 8 o superior. Surefire 3.6.1, ya fijado en D-003, detecta la plataforma JUnit sin configuración.
  - 3 clases en `src/test/java/modelo/validadores/`, en CRLF como el resto de los `.java`, con 38 casos:
    - **`ValidarUsuarioNombreTest` (18 casos).** Acepta de 3 a 20 letras ASCII o dígitos (`admin`, `opp026`, `abc` y 20 caracteres). Rechaza la cadena vacía, 2 y 21 caracteres, espacios, acentos y `ñ`, `_`, `'`, `;`, `%` y `<`, con el mensaje exacto (`nombre incorrecto` / `Formato de nombre incorrecto y sólo se permiten números y letras`, `SEVERITY_ERROR`). Con `null` lanza `NullPointerException`.
    - **`ValidarUsuarioPsswdTest` (14 casos).** Lo mismo con el rango de 6 a 12 caracteres y el mensaje `contraseña incorrecta`.
    - **`ValidarFechaSalidaTest` (6 casos).** Documenta el comportamiento **actual, aunque sea incorrecto**. Acepta cualquier fecha (2012-05-20, 1012-03-24, 0001-01-01 y 9999-12-31) y **solo rechaza años de 5 dígitos** (10000-01-01), con `fecha incorrecta` / `La fecha no es correcta`. Con `null` lanza `NullPointerException`, y con un valor que no es `Date`, `ClassCastException`.
    - Cada clase comprueba además que el identificador de `@FacesValidator` es el que usan las vistas.
- **Por qué así:**
  - Los validadores no usan el `FacesContext` ni el componente, así que se llaman directamente con `null`, sin servidor ni simulaciones (no hace falta Mockito). La API de `jakarta.jakartaee-web-api` 10.0.0 (alcance `provided`, que está en el classpath de pruebas) tiene código real: `FacesMessage` y `ValidatorException` funcionan fuera del contenedor.
  - Los casos con `null` y con un tipo incorrecto documentan lo que pasa, pero desde las vistas no ocurren: todos los campos con validador tienen `required="true"` y la fecha pasa antes por `f:convertDateTime`. Tampoco cambia nada con Faces 4.0: `VALIDATE_EMPTY_FIELDS` está activado en GlassFish porque hay Bean Validation, pero un campo vacío y obligatorio falla antes en `required`.
  - Las fechas se construyen con la zona horaria por omisión, la misma que usa el validador al formatear.
- **Dato corregido durante la tarea:** `ValidarFechaSalida` solo se usa en el formulario de **cambio** (`articuloEdicion.xhtml:50-53`, `ope=='modificar'`), cuyo convertidor tiene el patrón `yyy-MM-dd`. El patrón `YYYY` del hallazgo F1 está en la baja (línea 100) y en el alta (línea 148), que no tienen validador.
- **Alternativas descartadas:**
  - JUnit 6.x (la versión `release` de Maven Central es 6.2.0-M1): `CLAUDE.md` pide JUnit 5.
  - Simular el `FacesContext` con Mockito: no hace falta, y sería una dependencia más.
  - Corregir `ValidarFechaSalida` para que valide algo útil: queda fuera de la fase 2 (decisión 1).
- **Verificación:**
  - JDK 17: `mvn -B clean verify` termina con exit 0, `Tests run: 38, Failures: 0, Errors: 0, Skipped: 0` y `BUILD SUCCESS`, y el WAR no contiene clases de JUnit ni de prueba.
  - Las mismas 38 pruebas pasan con `-Duser.timezone=Pacific/Kiritimati` (UTC+14) y con `Pacific/Pago_Pago` (UTC−11), y con JDK 21 (`mvn clean verify`, exit 0).
  - Control negativo: en una copia temporal con los validadores alterados (`{3,21}`, `{5,12}` y `[0-9]{4,5}`), fallan 3 de 38 pruebas, una por validador. La copia se borró.

## D-013. Pruebas de integración de acceso a datos con Testcontainers (tarea 2.11)

- **Qué había:** ninguna prueba de acceso a datos. `AccesoDatos` tiene fijos en su constructor la URL `jdbc:postgresql://localhost/tiendasw`, el usuario y la contraseña, y `Articulo`, `Usuario` y `Cliente` crean un `AccesoDatos` nuevo en cada operación.
- **Decisión del autor:** Testcontainers, frente a usar el PostgreSQL local o cambiar `AccesoDatos` para leer la URL de una propiedad.
- **Qué se hizo:**
  - `pom.xml`: `org.testcontainers:testcontainers-postgresql:2.0.5` con alcance `test`; trae el núcleo de Testcontainers y `docker-java` 3.7.1, y deja JUnit en 5.14.5. También `maven-failsafe-plugin` 3.6.1 (`integration-test` y `verify`), que ejecuta las clases `*IT` en `mvn verify`, después de empaquetar el WAR. Se probó también `testcontainers-junit-jupiter`, pero se quitó porque no se usa.
  - `src/test/java/modelo/BaseDatosPrueba.java`: arranca un solo contenedor `postgres:16` por ejecución y carga los scripts de `Proyecto/script/`, sin modificarlos, **con las mismas órdenes de `docs/03-base-de-datos.md`**: base LATIN1 con `template0` y configuración regional `C`, `creacion.sql` con `ON_ERROR_STOP`, y `llenado.sql` como `usrtiendasw` con `PGCLIENTENCODING=LATIN1`. Exige el resultado documentado: 6 `INSERT` y el error de `fkcliente229643`. Antes de cada prueba vacía las tablas y recarga `llenado.sql`.
  - **Redirección de la URL fija, solo en las pruebas:** se retira del `DriverManager` el driver de PostgreSQL y se registra `DriverRedireccion`, que solo acepta `jdbc:postgresql://localhost/tiendasw` y la abre contra el contenedor, delegando en `org.postgresql.Driver`. `AccesoDatos` no cambia. Funciona porque `Class.forName("org.postgresql.Driver")` no vuelve a registrar el driver si la clase ya está cargada. Un contador comprueba que las conexiones pasan por ahí.
  - Si no hay Docker, `assumeTrue` omite las pruebas de integración y la construcción sigue.
  - 27 pruebas en 3 clases, en CRLF. Documentan el comportamiento **actual**:
    - **`AccesoDatosIT` (6):** la base es `tiendasw` en LATIN1. Tipos: `varchar`/`text` → `String`, `date` → `java.sql.Date`, `float4` → `Float`, `int4` → `Long` e `int2` → `Integer` (cierra el riesgo R5). Se conservan `Ofimática` y los `\r\n` del script. `doubleQuote` convierte `"` en `&quot;` y un texto `NULL` en `""`. `ejecutarComando` suma las filas afectadas y hace *rollback* de todo el lote si una sentencia falla.
    - **`ArticuloIT` (15):**
      - Listar: los 4 artículos con sus datos.
      - Buscar: incluida la fecha del año 1012. Devuelve `false` si no existe o está dado de baja, y sin clave lanza una excepción.
      - Alta: acentos, la clave como imagen por omisión, el precio 0 rechazado y la clave duplicada da `SQLState` `23505`.
      - Cambio: suma un día a la fecha (F2), rechaza la existencia 0 con el mensaje erróneo "Articulo.insertar…" (F4) y acepta `bajaLogica` 2 (F5).
      - Baja lógica.
      - También fija F5 en el alta (acepta un nombre vacío) y S1: un apóstrofo en el alta o en la búsqueda da `SQLState` `42601`.
    - **`UsuarioIT` (6):**
      - `admin` entra y una contraseña incorrecta no.
      - `opp026` no puede entrar con los datos del script (F8).
      - Un cliente con datos coherentes, creados solo en la prueba, entra y carga sus datos.
      - Sin clave lanza una excepción.
      - S2: en el modelo, la clave `admin'--` entra sin contraseña. En la vista no se puede escribir, porque `ValidarUsuarioNombre` solo admite letras y dígitos.
- **Por qué:** el autor eligió la opción aislada y reproducible, que no toca la base de desarrollo ni el código de la aplicación. Cargar los scripts con las órdenes de `docs/03` prueba además esas instrucciones en cada ejecución. Las pruebas que fijan errores (F2, F4, F5, F8, S1 y S2) tendrán que cambiar en la fase 2b junto con su corrección; así quedará constancia del cambio de comportamiento.
- **Alternativas descartadas** (propuestas al autor):
  - El PostgreSQL local: exige crear la base con `sudo`, que el asistente no tiene, y las pruebas de alta, cambio y baja escribirían en la base de desarrollo.
  - La URL configurable en `AccesoDatos`: más simple, pero cambia el código de la aplicación en la fase 2.
- **Efectos fuera del repositorio:**
  - Testcontainers creó `~/.testcontainers.properties` (con `docker.client.strategy=...UnixSocketClientProviderStrategy`).
  - Se descargó la imagen `testcontainers/ryuk:0.14.0` (2,4 MB), que elimina los contenedores al terminar.
  - `postgres:16` ya estaba en la máquina.
  - Tras cada ejecución no queda ningún contenedor de las pruebas.
- **Verificación:**
  - JDK 17: `mvn -B clean verify` termina con exit 0, 38 pruebas unitarias y 27 de integración, 0 fallos y `BUILD SUCCESS`, en unos 25 s.
  - JDK 21: igual, 38 + 27, 0 fallos y exit 0.
  - El WAR solo lleva `postgresql-42.7.15.jar` y `checker-qual-3.55.1.jar` en `WEB-INF/lib`, sin Testcontainers, JUnit ni clases de prueba.
  - Sin Docker, simulado en una copia donde `hayDocker()` devuelve `false`: las 27 se omiten y la construcción termina con `BUILD SUCCESS`. Con variables de entorno no se pudo simular, porque Testcontainers encuentra el socket local.
  - Controles negativos en copias temporales:
    - Con `int4` convertido a `Integer` en lugar de `Long` fallan 8 pruebas: 1 aserción de tipo y 7 `ClassCastException` en los *casts* de `Articulo`, que es justo el riesgo R5.
    - Sin el día sumado en `modificar()` falla la prueba de F2.
  - Las copias se borraron.

## D-014. Entorno de verificación y despliegue en GlassFish 7.1.1 (tarea 2.12a)

- **Qué había:** en la máquina ya corría un GlassFish 7.1.1 del autor (`~/servidores/glassfish-7.1.1`, puertos 8080 y 4848), sin aplicaciones desplegadas, pero con **JDK 24**. El clúster PostgreSQL local no tenía la base `tiendasw` y el asistente no tiene `sudo`.
- **Decisión del autor:** usar su servidor con JDK 17, en lugar de una segunda instalación en otros puertos o de hacerlo todo en Docker. El autor fijó `AS_JAVA="/usr/lib/jvm/java-17-openjdk-amd64"` en `glassfish/config/asenv.conf:51`, reinició el dominio y creó `tiendasw` con las órdenes de `docs/03-base-de-datos.md`. La verificación se divide en 2.12a (entorno y despliegue), 2.12b (flujos N, C, L y O) y 2.12c (flujos E y A), y los flujos se recorren con un script versionado en `herramientas/verificar_flujos.py`, que se reutilizará en la 2.13.
- **Qué se hizo:**
  - Se comprobó que el proceso del dominio corre con `/usr/lib/jvm/java-17-openjdk-amd64/bin/java`, y la cabecera `X-Powered-By` dice `Java/Ubuntu/17`.
  - Se comprobó que la base coincide con lo que indica `docs/03`, apartado 3.4: LATIN1 con configuración regional `C`, 4 artículos con `Ofimática` correcto, los usuarios `admin` y `opp026`, y 0 clientes. Las instrucciones quedan probadas también en un Ubuntu real, no solo en Docker.
  - Se construyó el WAR desde el commit `7cb77df` (`mvn -B clean verify`, JDK 17, 65 pruebas en verde) y se desplegó con `asadmin deploy target/proyectoUII.war`, con el nombre `proyectoUII` y la ruta `/proyectoUII`.
  - El entorno, los comandos y la evidencia están en `docs/02-verificacion.md`, apartados 1 y 2. La matriz de 41 flujos queda en "Pendiente" para 2.12b y 2.12c.
- **Por qué:** es la opción más parecida al entorno de la empresa (un GlassFish instalado, con JDK 17 y PostgreSQL nativo), y la aplicación usa `localhost:5432` sin cambiar el código.
- **Alternativas descartadas** (propuestas al autor):
  - Una segunda copia de GlassFish 7.1.1 en otros puertos: duplica la instalación.
  - PostgreSQL y GlassFish en contenedores Docker: no se parece a una instalación normal y exige descargar la imagen `eclipse-temurin:17`.
- **Efectos en el servidor del autor:**
  - Queda desplegada la aplicación `proyectoUII`.
  - Hubo un despliegue intermedio con el nombre `proyectoUII-7cb77df` (el de una copia del mismo WAR), que se retiró con `asadmin undeploy`.
  - El cambio de `AS_JAVA` lo hizo el autor y no forma parte del repositorio.
- **Zona horaria:** la JVM del servidor usa `America/Mexico_City` (UTC−6, sin horario de verano), sin `-Duser.timezone`. Afecta a los flujos con fechas (E-02, E-10 y E-14; riesgo R2), y así se registrará en la 2.12c.

## D-015. Verificación de los flujos N, C, L y O, y diferencias D1 y D2 (tarea 2.12b)

- **Qué se hizo:**
  - `herramientas/verificar_flujos.py`: script en Python 3, solo con la biblioteca estándar (`urllib`, `html.parser`) y `psql`. Recorre los flujos como un navegador: pide la página, lee el formulario de Faces (campos, `jakarta.faces.ViewState` y botón, o el `mojarra.cljs` de un `h:commandLink`) y lo envía con las cookies de su propia sesión. Compara lo observado con el resultado esperado y escribe una tabla Markdown.
  - Se ejecutó contra el entorno E1 y los resultados están en `docs/02-verificacion.md` (apartados 3 a 6).
- **Por qué un script y no a mano:** la verificación se puede repetir igual en la 2.13 (GlassFish 8.0.5 con JDK 21) y después de cada corrección. Al no tener dependencias, funciona en cualquier máquina con Python 3. Se envía `Accept-Language: es-MX`, como un navegador en México.
- **Cambio temporal en la base del autor:** C-02 necesita un artículo con fecha futura. El script cambia `SW00004` a una fecha futura con `psql` como `usrtiendasw`, comprueba la leyenda y restaura la fecha original en un `finally`. Se comprobó después que `SW00004` volvió a `2010-07-21`.
- **Resultados:** 14 coinciden, 3 difieren, 1 no es alcanzable (C-04, ningún cliente puede iniciar sesión con los datos del script, F8) y 2 quedan para la 2.12c (C-05 y L-09, base caída).
- **Deducciones corregidas (P1 y otras):**
  - Los mensajes sin `h:messages` sí se ven en *Development*: Mojarra añade la lista "Unhandled Messages".
  - Un login fallido muestra el mensaje de navegación sin coincidencia, con `{1}` y `{2}` sin sustituir.
  - El precio sale con la región de la JVM (`es_ES`) y no depende del navegador.
  - En la primera respuesta, las URL llevan `;jsessionid`.
  - `rendered` en `f:validateLength` deja 2 entradas `SEVERE` en `server.log`.
  - Se comprobó en el `jsf-impl.jar` de Mojarra 2.1.1 del original que esos mecanismos ya existían (`RenderKitUtils`, `NavigationHandlerImpl`, `Messages_es.properties` y `MetaRulesetImpl`), así que coinciden con el original y lo que se corrige es la deducción del diagnóstico.
- **Diferencias reales causadas por la migración:**
  - **D1:** las imágenes con ruta relativa (25 referencias en 9 vistas y plantillas) responden 500 cuando la página se pide bajo `/faces/`, porque Faces 4.0 ya no tiene la estrategia JSP de Mojarra 2.1, que reenviaba esas rutas al recurso real (`JspViewHandlingStrategy.handlesViewId` devuelve siempre `true` en 2.1.1). Afecta a C-01, C-03 y a todas las páginas bajo `/faces/`.
  - **D2:** tras el logout, la página de esa misma respuesta sigue mostrando "Logout" y "Bienvenido admin", porque el contexto de sesión de CDI no se destruye hasta el final de la petición (consecuencia de la tarea 2.4). La petición siguiente ya está bien.
  - Se proponen como tareas de corrección de la fase 2, pendientes de la decisión del autor.
- **Ajustes del script durante la tarea**, que no cambian el resultado esperado: quitar el `;jsessionid` al comparar URL, aceptar `mojarra.cljs` (Faces 4) además de `jsfcljs`, resolver las imágenes relativas a la URL de la página y comprobar que se sirven, y leer la lista de mensajes de *Development* en lugar de buscar textos sueltos.

## D-016. D1: rutas absolutas en las imágenes de las vistas en uso (tarea 2.12b-fix-1)

Diferencia causada por **Faces 4.0**, no un error del original. En el `CHANGELOG.md` (fase 4) va en la versión v2.0, bajo **"Cambiado"**, no bajo "Corregido" (decisión del autor).

- **Qué hacía Mojarra 2.1.1 (original):** las vistas piden sus imágenes con rutas relativas (`h:graphicImage url="imagenes/#{oArt.imagen}.jpg"`, `url="images/img51.jpg"`). Bajo `/faces/consultarCatalogo.xhtml`, el navegador las pide a `/proyectoUII/faces/imagenes/SW00001.jpg`, y esa petición llega al `FacesServlet`. En Mojarra 2.1.1, `JspViewHandlingStrategy.handlesViewId` devuelve siempre `true`: toda vista que no es Facelets la atiende la estrategia JSP, que reenvía la petición a `/imagenes/SW00001.jpg` y el contenedor sirve el archivo. Deducido del bytecode del `jsf-impl.jar` de 2012, no ejecutado.
- **Qué hace Faces 4.0 (Mojarra 4.0.15):** el soporte de JSP como lenguaje de vistas se eliminó, y con él esa estrategia. La misma petición termina en `ViewHandlingStrategyNotFoundException: Strategy not found for viewId: /imagenes/SW00001.jpg`, con un 500 y una entrada `FATAL` en `server.log` por cada imagen. En la verificación 2.12b fallaron todas las imágenes de las páginas pedidas bajo `/faces/` (8 en inicio, 11 en login y 15 en el catálogo).
- **Qué se cambió:** se añadió la barra inicial a `url` en las 20 etiquetas `h:graphicImage` de las 6 vistas en uso: `consultarCatalogo.xhtml` (2), `login.xhtml` (1), `articuloEdicion.xhtml` (4) y las plantillas `top.xhtml` (3), `right.xhtml` (4) y `bottom.xhtml` (6). Por ejemplo, `url="imagenes/#{oArt.imagen}.jpg"` pasa a `url="/imagenes/#{oArt.imagen}.jpg"`. Las 3 vistas sin uso (`consultarCatalogo_1`, `consultarCatalogo_2` y `registrarCliente`, 5 referencias) no se tocan, por la decisión 3 y por indicación del autor. Las 6 vistas siguen en LF y el diff solo añade la barra.
- **Por qué es equivalente:** si `url` empieza con `/`, `h:graphicImage` le añade la ruta de la aplicación, porque así lo define `ViewHandler.getResourceURL`: el HTML lleva `src="/proyectoUII/imagenes/SW00001.jpg"`. El navegador recibe el mismo archivo que en 2012, solo que directamente, sin pasar por el `FacesServlet` ni por el reenvío. Lo que ve el usuario es igual: la misma imagen en el mismo sitio. Además funciona igual en la raíz `/proyectoUII/` que bajo `/faces/`.
- **Alternativas descartadas:**
  - Un filtro que reenvíe al recurso real lo que se pida bajo `/faces/` y no sea `.xhtml`, como hacía Mojarra 2.1: reproduce también el camino interno, pero añade código propio para conservar una rareza.
  - `#{request.contextPath}` en las rutas: no hace falta, porque `h:graphicImage` ya añade la ruta de la aplicación.
- **Ajuste del script de verificación (`herramientas/verificar_flujos.py`):**
  - Ahora compara la ruta de la imagen que pide el navegador (resuelta contra la URL de la página, acaba en `imagenes/<clave>.jpg` en las dos versiones), no el texto del atributo.
  - Comprueba que se sirvan todas las imágenes también en N-01 (en la raíz y bajo `/faces/index.xhtml`), N-03 y L-01, además de C-01 y C-03.
- **Verificación (GlassFish 7.1.1 + JDK 17, entorno E1):**
  - Control negativo: con el despliegue anterior, el script ajustado detecta D1 en N-01, N-03, C-01, C-03 y L-01 (500 en todas las imágenes).
  - `mvn -B clean verify` termina con 38 + 27 pruebas y 0 fallos, y `asadmin deploy --force=true target/proyectoUII.war`.
  - El script da todas las imágenes con 200 (8, 11 y 15 según la página) y los flujos N, C y L coinciden; solo difiere O-01, que es D2 (tarea siguiente).
  - La página de edición (Modificar y Eliminar de `SW00001`, sin guardar) sirve sus 12 imágenes con 200.
  - En `server.log` ya no hay entradas `FATAL`; solo las 2 `SEVERE` conocidas de `f:validateLength` en `login.xhtml`.

## D-017. D2: vaciar el usuario identificado antes de invalidar la sesión (tarea 2.12b-fix-2)

Diferencia causada por **CDI** (el cambio de la tarea 2.4), no un error del original. En el `CHANGELOG.md` (fase 4) va en la versión v2.0, bajo **"Cambiado"**, no bajo "Corregido" (decisión del autor).

- **Qué hacía el original (JSF 2.1, beans gestionados):** `oIdentificado` era un atributo de la sesión HTTP. `LoginJB.logout()` llama a `session.invalidate()` y devuelve `index`, que se dibuja en la misma petición (*forward*). Al invalidar la sesión desaparecen sus atributos. Al evaluar `#{oIdentificado.identificado}` en el menú, JSF ya no lo encuentra y crea una sesión nueva con un `Identificado` vacío, así que la página muestra "Login". Es el resultado esperado de O-01, deducido del código.
- **Qué hace CDI 4.0 (Weld 5.1.6):** la especificación de CDI dice que el contexto de sesión se destruye "al final de la petición en la que se llamó a `invalidate()`". Mientras se dibuja `index`, `#{oIdentificado}` sigue resolviendo el mismo bean, con el usuario, así que la página tras el logout mostraba "Logout" y "Bienvenido admin" (verificación 2.12b). La petición siguiente ya estaba bien, porque la sesión sí se invalidaba.
- **Qué se cambió:** en `LoginJB.logout()`, dentro de `if (session != null)` y justo antes de `session.invalidate()`, se añadió `oIdentificado.setUsuario(null);` con un comentario. Va dentro del `if` para que un logout sin sesión siga sin crear ninguna, porque llamar al proxy de un bean de sesión la crearía. El archivo sigue en CRLF.
- **Por qué es equivalente:** con el usuario a `null`, `isIdentificado()` devuelve `false` durante el resto de la petición, que es lo mismo que veía el original con el `Identificado` nuevo y vacío. La sesión se invalida igual y la petición siguiente empieza otra sesión con otro bean, como antes. No cambia la navegación: sigue siendo `index` por *forward*.
- **Alternativas descartadas:**
  - Redirigir tras el logout (`index?faces-redirect=true`): cambia la navegación de *forward* a *redirect* y la URL que ve el usuario.
  - `Identificado` con ámbito de petición o de conversación: cambiaría todo el modelo de sesión.
- **Verificación (GlassFish 7.1.1 + JDK 17, entorno E1):**
  - `mvn -B clean verify` termina con 38 + 27 pruebas y 0 fallos, y `asadmin deploy --force=true`.
  - `herramientas/verificar_flujos.py` termina con código 0: O-01 coincide (tras el logout, el menú dice "Login", sin "Bienvenido admin"; el `JSESSIONID` es nuevo).
  - Prueba adicional: login, logout y un nuevo login en el mismo navegador muestran "Logout" y "Bienvenido admin", y `login.xhtml` dice "El usuario ya se identificó como admin".
  - En `server.log` solo están las 2 `SEVERE` conocidas de `f:validateLength`.

## D-018. Verificación de los flujos E y A, y de la base caída (tarea 2.12c)

- **Qué se hizo:** se amplió `herramientas/verificar_flujos.py` con los 16 flujos de edición (E), los 6 de acceso (A), y C-05 y L-09 detrás de `--base-caida`. También se añadió:
  - La lectura de `textarea`, que se envían con CRLF como un navegador.
  - El tipo de contenido de las respuestas.
  - La opción `--registro` para contar las trazas de `server.log`.
  - El respaldo y la restauración de la tabla `articulo` alrededor de los flujos E.
  Resultado final en el entorno E1: **40 coinciden, 0 difieren y 1 no es alcanzable** (C-04). Detalle en `docs/02-verificacion.md`.
- **Decisiones del autor:**
  - **Base caída:** el autor detuvo PostgreSQL (`sudo systemctl stop postgresql`), en lugar de simularlo cambiando la contraseña de `usrtiendasw` o de dejar C-05 y L-09 sin ejecutar. El script comprueba antes que la base no responde: el puerto 5432 estaba cerrado.
  - **Escrituras en la base:** los flujos E escriben en la base de desarrollo del autor, por la aplicación (alta `PRU0001`, cambios de `SW00002`, baja de `SW00004`), así que se protegen con una copia `\copy` de `articulo` que se restaura en un `finally`.
- **Sesión expirada (A-06):** se simuló borrando la cookie de sesión antes del *postback*, en lugar de esperar los 30 minutos de `session-timeout`. Para el servidor es equivalente: la sesión ya no existe y la vista no se puede restaurar.
- **Deducciones corregidas o precisadas** (`docs/02`, apartado 5): las fechas dependen de la región de la vista además de la zona horaria (E-02), el validador de fecha también se ve afectado por la zona (E-13), el alta muestra `0.0` y `0` (E-01), y se resuelven P1 (en la edición y en L-09), P2 (A-06) y P3 (A-04). En todas, el mecanismo es el mismo que en el original.
- **Observación del entorno:** las trazas de `e.printStackTrace()` no llegan a `server.log`, porque el proceso del dominio escribe `System.err` en una tubería que nadie lee. No es un cambio de la aplicación, así que el script las cuenta como dato y no como requisito.
- **Incidente durante la tarea:**
  - Para diagnosticar E-13 se ejecutó un cambio de `SW00002` fuera del script, sin su respaldo automático, y quedó guardada la fecha `10000-01-01`.
  - Se detectó al momento y se restauró la tabla desde la copia `\copy` tomada antes de empezar la 2.12c. El md5 del volcado en UTF-8 (`b09e1af7…`) quedó idéntico al inicial.
  - Al terminar la ejecución completa se volvió a comprobar el mismo md5.
- **Ajustes del script durante la tarea**, que no cambian los resultados de los flujos ya verificados:
  - El título de la edición se lee del `<p>` exacto.
  - En E-14 solo cuentan los campos `txt*` (el `ViewState` no es un campo del formulario).
  - Las fechas esperadas de E-02 y E-13 se calcularon para `es_ES` y UTC−6 tras comprobarlo con `SimpleDateFormat`.

## D-019. GlassFish 7.1.1 con JDK 17 es el único entorno; se omite la tarea 2.13

- **Qué había:** el plan preveía una verificación adicional del mismo WAR en GlassFish 8.0.5 con JDK 21 (tarea 2.13), además del servidor principal, GlassFish 7.1.1 con JDK 17.
- **Decisión del autor:** el único entorno es GlassFish 7.1.1 con JDK 17. Se omiten la tarea 2.13 y toda verificación en GlassFish 8 o JDK 21.
- **Por qué:** el enunciado fija Java 17. GlassFish 8 exige JDK 21 como mínimo, así que no puede ser el servidor de un proyecto en Java 17. Se eligió GlassFish 7.1.1 porque implementa Jakarta EE 10 (Faces 4.0, CDI 4.0, Servlet 6.0), que es la API del `pom.xml` (D-003), y corre sobre Java 17. Verificar además en GlassFish 8 con JDK 21 probaría un entorno que el proyecto no va a usar.
- **Qué se cambió:**
  - `CLAUDE.md`: se quitaron la fila "Verificación adicional" de las versiones objetivo y la tarea 2.13, y el criterio de término de la fase 2 dice que GlassFish 7.1.1 con JDK 17 es el único entorno de verificación.
  - `docs/01-diagnostico.md`: se aclaró que esa verificación quedó fuera de alcance donde aparecía como prevista (tabla de dependencias, nota sobre JSTL, introducción de la matriz y fila 2.13 del plan). El resto del informe no se reescribió.
- **Lo que no cambia:** `release 17`, la API de Jakarta EE 10 y la prohibición de usar APIs de Jakarta EE 11 siguen en `CLAUDE.md`. Las menciones a la 2.13 en entradas anteriores de este registro (D-014, D-015) y en `docs/02-verificacion.md` describen el plan que había cuando se escribieron y se dejan como están.

## D-020. Recorte de alcance de las fases 2b, 3 y 4

- **Qué había:**
  - Fase 2b: ocho correcciones del original (2b.1 a 2b.8): `PreparedStatement` en `Articulo` y en el login, verificación del rol en `almacena()`, fechas con `YYYY`, `oEdicion` que conserva el artículo anterior, existencia 0 y condiciones mal escritas, cliente `opp` e índices, y cierre determinista de conexiones con eliminación de `finalize()` (D-010).
  - Fase 3: el catálogo y la lista de administración, si existía.
  - Fase 4: `README.md`, `CHANGELOG.md` y `docs/resumen-presentacion.md`.
- **Decisión del autor:**
  - **Fase 2b:** queda solo `PreparedStatement` en las consultas de listar y buscar de `Articulo`, porque la usa la fase 3. Se eliminan las demás tareas, incluidos el cierre determinista y la eliminación de `finalize()`.
  - **Fase 3:** solo el catálogo (`ConsultaArticulos` y `consultarCatalogo.xhtml`).
  - **Fase 4:** se quita `docs/resumen-presentacion.md`. `README.md` y `CHANGELOG.md` tendrán una sección "Problemas conocidos" con los errores del original que no se corrigen y su ubicación en el código: fechas con `YYYY`, `oEdicion` que conserva el artículo anterior, existencia 0, cliente `opp` sin usuario, SQL concatenado en alta, cambio y baja, contraseñas en texto plano y `finalize()`.
- **Por qué:** el enunciado exige que la aplicación migrada tenga el mismo comportamiento que la original y no pide corregir sus errores. Corregirlos cambiaría ese comportamiento sin que nadie lo haya pedido. La única corrección que se mantiene es la que necesita la funcionalidad nueva: el filtrado de la fase 3 tiene que pasar texto del usuario a la consulta, y eso exige parámetros en lugar de SQL concatenado. Los errores no corregidos quedan documentados para quien mantenga la aplicación.
- **Consecuencias:**
  - El aviso de `finalize()` (`AccesoDatos.java:57`, D-010) queda permanente y pasa a "Problemas conocidos".
  - Las pruebas que fijan errores del original (F2, F4, F5, F8, S1 y S2, D-013) no cambian, salvo las de listar y buscar con apóstrofo que toque la 2b.1.
  - Las correcciones D1 y D2 (D-016 y D-017) se mantienen: eran diferencias introducidas por Faces 4 y CDI, no errores del original.
- **Qué se cambió:** `CLAUDE.md`, en las fases 2b, 3 y 4. El plan de `docs/01-diagnostico.md` (sección 11) conserva la lista de 2b anterior como estimación original y no se reescribió.

## D-021. `PreparedStatement` en listar y buscar de `Articulo` (tarea 2b.1)

Corrección de un error del original (hallazgo S1, en la parte que usa la fase 3). En el `CHANGELOG.md` (fase 4) va en la versión v2.1, bajo **"Corregido"**.

- **Qué había:** `Articulo.buscar()` armaba la consulta concatenando la clave (`" where clave='" + this.clave + "' and bajalogica = 0;"`) y la ejecutaba con `AccesoDatos.ejecutarConsulta(String)`, que usa `Statement`. Una clave con apóstrofo rompía la consulta (`SQLState` 42601) y una clave como `x' or clave='SW00001` devolvía otro artículo (inyección SQL). `buscarTodos()` no recibe datos del usuario, pero usaba la misma vía.
- **Qué se cambió:**
  - `AccesoDatos.ejecutarConsultaPreparada(String psQuery, Object... pParametros)`: método nuevo con `PreparedStatement`. Pone cada parámetro con `setObject` en el orden de los `?`, convierte el resultado con el mismo `convierteAVector` (mismos tipos y el mismo cambio de `"` por `&quot;`) y cierra `ResultSet` y `PreparedStatement` en el `finally`.
  - `Articulo.buscarTodos()` usa el método nuevo sin parámetros, y `Articulo.buscar()` lo usa con `where clave = ? and bajalogica = 0` y la clave como parámetro.
  - Los dos archivos siguen en CRLF.
- **Lo que no cambia:** `ejecutarConsulta(String)` se conserva porque la siguen usando `Usuario` y `Cliente` (login). El alta, el cambio, la baja y el login mantienen el SQL concatenado: quedan fuera del alcance (D-020) y se documentarán en "Problemas conocidos". El método nuevo tiene otro nombre para que `ejecutarConsulta(sQuery)` no se vuelva ambiguo.
- **Por qué:** la fase 3 va a pasar texto escrito por el usuario (el filtro) a las consultas del catálogo, y eso solo es seguro con parámetros (`CLAUDE.md`, fase 3). Desde la aplicación, `buscar()` recibe la clave del servidor (`setPropertyActionListener`), así que el comportamiento visible no cambia: lo confirma la matriz de flujos.
- **Alternativas descartadas:**
  - Escapar las comillas en la clave: es frágil y sigue siendo SQL concatenado.
  - Cambiar `ejecutarConsulta(String)` para que acepte parámetros: obligaría a tocar `Usuario` y `Cliente`, fuera de alcance.
- **Verificación (JDK 17):**
  - `mvn -B clean verify` → 38 pruebas unitarias y 30 de integración, 0 fallos.
  - **`ArticuloIT`:** la antigua `buscarConApostrofoRompeElSqlConcatenado` (que fijaba el 42601) pasa a `buscarConApostrofoNoRompeLaConsulta`, que devuelve `false` sin excepción. Se añadieron:
    - `buscarNoPermiteInyeccionSql` (`x' or clave='SW00001` → `false`).
    - `buscarEncuentraUnaClaveConApostrofo` (`SW'0001` se encuentra).
  - **`AccesoDatosIT`:** se añadió `laConsultaPreparadaDevuelveLoMismoQueLaConcatenada`, que compara los valores y las clases columna a columna y comprueba que la inyección devuelve 0 filas.
  - **Control negativo:** en una copia con el `Articulo.java` anterior fallan las 3 pruebas nuevas de `ArticuloIT`. La primera versión de la prueba de inyección (`x' or '1'='1`) no fallaba con el código viejo, porque devolvía 4 filas y `buscar()` exige una; se cambió por una inyección que devuelve una sola fila.
  - **Despliegue** en GlassFish 7.1.1 con JDK 17: `herramientas/verificar_flujos.py` termina con código 0 (38 coinciden, 1 no alcanzable). La tabla `articulo` quedó restaurada e idéntica.

## D-022. Consultas filtradas y paginadas del catálogo en `Articulo` (tarea 3.1)

Funcionalidad nueva de la fase 3 (rama `feature/filtrado-paginacion`). En el `CHANGELOG.md` va en la versión v2.1, bajo "Agregado". El diseño lo aprobó el autor: filtro por nombre, marca y categoría, tamaño de página 2, 5 o 10 (5 por omisión) y el estado en parámetros GET.

- **Qué se agregó en `Articulo.java`** (CRLF; `buscarTodos()` no cambia):
  - **`contarFiltrados(nombre, marca, tipo)`:** `select count(*)::int from articulo where bajalogica = 0 [and nombre ilike ? escape '\'] [and marca …] [and tipo …]`. El `::int` hace que el driver lo informe como `INTEGER` (→ `Long` en `convierteAVector`) en lugar de `bigint` (→ `Double`).
  - **`buscarPagina(nombre, marca, tipo, desplazamiento, límite)`:** las mismas columnas que `buscarTodos()`, con el mismo filtro, más `order by clave limit ? offset ?`.
  - **Auxiliares:** `patronContiene(texto)` (paquete) envuelve el texto en `%…%` y escapa `\`, `%` y `_`. `condicionFiltro(...)` arma el `WHERE`: solo los campos con texto, sin espacios alrededor, y combinados con `AND`. `filasAArticulos(...)` hace la misma conversión que `buscarTodos()`.
  - **Conexión:** los métodos nuevos abren y cierran su propio `AccesoDatos` con `try/finally`, sin usar el campo `oAD`.
- **Por qué así:**
  - Todo se resuelve en la base: el filtro va en el `WHERE` y la página en `LIMIT`/`OFFSET`, sin cargar todo en memoria (`CLAUDE.md`, fase 3).
  - Solo varían fragmentos fijos del SQL y los valores van siempre como parámetros de `ejecutarConsultaPreparada` (D-021). El apóstrofo no necesita tratamiento especial.
  - Ordenar por `clave`, la clave primaria, da un orden estable entre páginas.
  - `ILIKE` con `%` y `_` escapados busca el texto tal cual, en cualquier parte del campo, sin distinguir mayúsculas.
- **Limitación conocida:** la base está en LATIN1 con `LC_CTYPE 'C'` (`docs/03`), así que `ILIKE` solo iguala mayúsculas y minúsculas ASCII: `OFIMáTICA` encuentra `Ofimática`, pero `OFIMÁTICA` no. Se deja documentada y fijada en una prueba. Corregirla exigiría cambiar la configuración regional de la base o normalizar los textos, y queda fuera de alcance.
- **Alternativas descartadas:**
  - Filtrar en Java sobre `buscarTodos()`: no cumple el requisito de hacerlo en la base.
  - `LIKE` con `lower()`: tiene la misma limitación de configuración regional y es más largo.
  - Igualdad exacta en la categoría: obliga a escribir el valor completo y con el acento correcto.
- **Pruebas:**
  - **`ArticuloTest`** (unitaria, 3): escape de `%`, `_` y `\`; el apóstrofo y los acentos no se tocan.
  - **`ArticuloIT`** (+10):
    - Sin filtro (cuenta 4 y ordena por clave; también con `null`).
    - Nombre sin distinguir mayúsculas y con espacios alrededor; marca; categoría.
    - Combinación con `AND`; sin resultados (0 y arreglo vacío).
    - Páginas de 2: primera, última, página parcial y página fuera de rango vacía y sin error.
    - Solo artículos activos.
    - `%` y `_` como caracteres, y `\`.
    - Apóstrofo e intento de inyección; categoría con acento.
    - La limitación de las mayúsculas acentuadas.
- **Verificación (JDK 17):**
  - `mvn -B clean verify` → 41 pruebas unitarias y 40 de integración, 0 fallos.
  - **Control negativo:** en una copia sin el escape de `%` y `_`, falla la prueba unitaria. Saltando las unitarias, falla también `buscaPorcentajeYGuionBajoComoCaracteres` (el filtro `%` devolvía los 6 artículos en lugar de 1).
  - **Corrección de una prueba durante la tarea:** el filtro por categoría `ofimática` devolvía 2 artículos porque la copia `PR00003` hereda la categoría de SW00001. La prueba esperaba 1 y era ella la que estaba mal.

## D-023. `ConsultaArticulos` con filtro, página y tamaño (tarea 3.2)

Funcionalidad nueva de la fase 3. En el `CHANGELOG.md` va en v2.1, bajo "Agregado".

- **Qué había:** `ConsultaArticulos` (`oConsArticulos`, de petición) solo tenía `getLista()`, que llamaba a `buscarTodos()` una vez por petición y devolvía `null` si la base fallaba.
- **Qué se cambió** (CRLF; mismo nombre EL y mismo ámbito):
  - **Estado:** en `@PostConstruct` se leen los parámetros de la petición `nombre`, `marca`, `tipo`, `pagina` y `tam` (`ExternalContext.getRequestParameterMap()`, que incluye tanto el GET como el POST). No se guarda nada en la sesión.
  - **Una consulta por petición:** `getLista()` y las demás propiedades consultan una sola vez (`contarFiltrados` y `buscarPagina` de la 3.1).
  - **Reglas:**
    - Tamaño 2, 5 o 10; 5 por omisión, también si el valor no es válido.
    - Al menos una página aunque no haya resultados.
    - Una página fuera de rango o no numérica se ajusta a la primera o a la última, sin error.
    - El desplazamiento es `(página − 1) × tamaño`.
  - **Propiedades para la vista:** filtros, `tamano`, `tamanos`, `pagina`, `total`, `totalPaginas`, `hayAnterior`, `haySiguiente`, `sinResultados` y `consultaCorrecta`.
  - **Base caída:** si la base falla, la lista queda en `null` como en el original (C-05: tabla vacía, sin mensaje) y no se muestran ni el aviso de "sin resultados" ni el paginador.
  - **Pruebas:** `nuevoArticulo()` (de paquete) permite sustituir el `Articulo` en las pruebas unitarias.
- **Por qué el estado va en la petición:** el bean sigue siendo de petición y las URL del filtro y de cada página se pueden guardar como marcador. Leer también el POST resuelve los botones "Modificar" y "Eliminar" de cada fila: hacen *postback* del formulario `articulos` y Faces vuelve a evaluar la lista para saber qué fila se pulsó. Si el filtro y la página no viajaran en ese POST, la fila 1 apuntaría al primer artículo sin filtrar. En la 3.3, el formulario `articulos` llevará el filtro, la página y el tamaño como campos ocultos.
- **Alternativas descartadas:**
  - Bean de vista o de sesión: cambiaría el ámbito del original y el estado no se podría guardar en la URL.
  - `f:viewParam`: necesita `f:metadata` en el cliente de la plantilla y un `ui:insert` nuevo en `plantilla.xhtml`, y aun así habría que reenviar los parámetros en el *postback*.
- **Verificación (JDK 17):**
  - `mvn -B clean verify` → 49 pruebas unitarias (8 nuevas en `ConsultaArticulosTest`, con un `Articulo` simulado) y 40 de integración, 0 fallos.
  - **Desplegado en GlassFish 7.1.1:** `herramientas/verificar_flujos.py` termina con código 0 (38 coinciden, 1 no alcanzable). La vista todavía no cambia y el catálogo sigue mostrando los 4 artículos, ahora ordenados por clave, que es el mismo orden que daba la consulta sin `ORDER BY`.
  - **Parámetros en la URL**, aunque aún no haya formulario: `?tam=2` → SW00001 y SW00002; `?tam=2&pagina=2` → SW00003 y SW00004; `?nombre=office` → SW00001; `?pagina=99&tam=2` → última página (SW00003 y SW00004).

## D-024. Filtro, total y paginador en `consultarCatalogo.xhtml` (tarea 3.3)

Funcionalidad nueva de la fase 3. En el `CHANGELOG.md` va en v2.1, bajo "Agregado".

- **Qué se agregó** (la vista sigue en LF; la tabla de artículos y sus botones no cambian):
  - **Formulario de filtro** `<form id="filtro" method="get">` en HTML plano, con `action` igual a `#{facesContext.externalContext.requestContextPath}/faces/consultarCatalogo.xhtml`, la misma expresión que ya usa `plantilla.xhtml`:
    - Campos `nombre`, `marca` y `tipo`, con `maxlength` 50, 50 y 10 como las columnas.
    - Lista `tam` con 2, 5 y 10, que marca el tamaño elegido.
    - Botón "Filtrar". Como no envía `pagina`, cambiar el filtro vuelve a la página 1.
    - Enlace "Quitar filtro" (`h:link` a `consultarCatalogo` sin parámetros).
  - **Bloque `paginacion`**, que solo se dibuja si la consulta funcionó, para conservar C-05:
    - "Artículos encontrados: N. Página x de y."
    - "< Anterior" y "Siguiente >" con `h:link` y `f:param` (filtro, tamaño y página ±1), desactivados en los extremos (`disabled`, que Faces dibuja como `span`).
    - "No hay artículos que coincidan con el filtro." cuando el total es 0.
  - **Formulario `articulos`:** campos ocultos `nombre`, `marca`, `tipo`, `tam` y `pagina`, con los valores de la página dibujada (D-023).
  - **Estilos:** se reutilizan las clases `fondo2`, `submit2` y `txt*`, `h:panelGrid` y la capa `left`. No se tocaron la plantilla ni `estilos.css`.
- **Por qué un formulario GET en HTML plano:** un `h:form` siempre envía por POST a la misma vista. Con GET, la URL refleja el filtro y la página (se puede guardar y compartir) y el bean de petición lee el estado de la URL. Facelets escapa las expresiones de los atributos, así que lo que escribe el usuario se devuelve escapado.
- **Alternativas descartadas:**
  - `h:form` con `h:inputText` y una acción: el filtro no quedaría en la URL y haría falta estado en la sesión.
  - `h:selectOneMenu` para el tamaño: necesita un `h:form`.
  - Paginador numerado (1, 2, 3…): con "Anterior" y "Siguiente", el total y la página actual se cumple el requisito.
- **Verificación (JDK 17 + GlassFish 7.1.1):**
  - La vista es XML bien formado (`xmllint` con el DTD de Mojarra).
  - `mvn -B clean verify` → 49 + 40 pruebas, 0 fallos. Desplegado con `asadmin deploy --force=true`.
  - Respuestas observadas:
    - Sin parámetros: 4 artículos, "Página 1 de 1", los dos enlaces desactivados.
    - `?tam=2`: SW00001 y SW00002, "Siguiente" con `nombre=&marca=&tipo=&tam=2&pagina=2`.
    - `?tam=2&pagina=2`: SW00003 y SW00004, "Anterior" con `pagina=1`.
    - `?nombre=zzz`: 0 artículos y el mensaje.
    - `?tipo=ofimática`, con la URL codificada en UTF-8: SW00001.
    - `?nombre=<b>"x`: el campo devuelve `value="&lt;b&gt;&quot;x"`.
    - `?tam=10`: el `select` marca el 10.
  - **Postback en una página filtrada** (`nombre=windows&marca=micro&tam=2`): el formulario `articulos` lleva los campos ocultos con esos valores y "Modificar" en la fila 1 abre SW00002, el artículo de esa fila.
  - **Matriz completa** con el script sin cambios: 37 coinciden, 1 no alcanzable y 1 difiere. C-01 exige "sin botones" y ahora encuentra el botón público "Filtrar"; es el cambio buscado, no una regresión. El script se ajusta en la 3.4, junto con los flujos nuevos del filtro.

## D-025. Verificación desplegada del filtro y la paginación (tarea 3.4)

- **Qué se hizo:**
  - **Grupo F nuevo** en `herramientas/verificar_flujos.py`, con 10 flujos:
    - Sin filtro; filtro por cada campo; combinación con `AND`; sin resultados.
    - Recorrer las páginas; página fuera de rango y tamaño no permitido; cambiar el filtro vuelve a la página 1.
    - `%`, `_`, `'`, inyección, `\` y acentos, más el escape de HTML.
    - Solo artículos activos.
    - Permisos y *postback* con filtro.
  - Los flujos F envían el formulario GET como el navegador (sus cuatro campos, sin `pagina`) y siguen los enlaces del paginador.
  - **Resultados:** en `docs/02-verificacion.md`, apartado 7. La ejecución 5 (todos los grupos) dio 48 coinciden, 0 difieren y 1 no alcanzable.
- **Ajustes del script:**
  - **C-01:** "sin botones" mira solo el formulario `articulos`. El formulario de filtro es público y tiene su botón "Filtrar" por diseño (D-024).
  - **Restauración tras los flujos E:** la tabla `articulo` se restaura en cuanto terminan, antes de A y F. En la primera ejecución se restauraba al final y F-01, F-05, F-06 y F-09 vieron los cambios de E-02 (alta de `PRU0001`) y E-15 (baja de SW00004). Era un fallo del script, no de la aplicación: los F con filtro no se vieron afectados, y con la restauración en su sitio los 10 coinciden.
  - **F-09:** da de baja SW00002 de forma temporal con `psql` y lo restaura en un `finally`, como C-02.
- **Observación:** tras la ejecución, la tabla `articulo` tiene los mismos datos que al principio (volcado ordenado con el mismo md5), pero otro orden físico por el `UPDATE` de F-09. `buscarTodos()` no tiene `ORDER BY` y habría devuelto otro orden; el catálogo ya no depende de eso porque `buscarPagina()` ordena por clave.
- **No ejecutado en esta tarea:** C-05 y L-09 con la base caída, porque exige detener PostgreSQL. Quedan cubiertos por la prueba unitaria `conLaBaseCaidaLaListaEsNullYNoSeMuestraElAviso` y por el `rendered` del bloque de paginación. Si el autor lo pide, se repiten con `--base-caida`.
