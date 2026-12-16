# Registro de cambios

Cambios de cada versión, agrupados en Agregado, Cambiado, Eliminado y Corregido. Cada versión corresponde a una etiqueta de Git. El detalle y el motivo de cada cambio están en [`docs/decisiones.md`](docs/decisiones.md), con el identificador D-NNN que se indica entre paréntesis.

## [v2.1] - 2026-12-15

Funcionalidad nueva: filtro y paginación del catálogo. Rama `feature/filtrado-paginacion`, unida a `develop`.

### Agregado
- **Filtro del catálogo** por nombre, marca y categoría. Busca el texto en cualquier parte del campo, sin distinguir mayúsculas, y los filtros se combinan con `AND`. `%`, `_`, `\` y `'` se buscan tal cual (D-022, D-024).
- **Paginación del catálogo** en la base (`LIMIT` y `OFFSET`):
  - Tamaño de página de 2, 5 o 10 (5 por omisión).
  - Total de artículos, "Página x de y" y enlaces "Anterior" y "Siguiente".
  - Mensaje "No hay artículos que coincidan con el filtro.".
  - Cambiar el filtro vuelve a la página 1 y una página fuera de rango se ajusta sin error.
  - El filtro y la página quedan en la URL (D-022 a D-024).
- `Articulo.contarFiltrados()` y `Articulo.buscarPagina()`, y `AccesoDatos.ejecutarConsultaPreparada()` para consultas con parámetros (D-021, D-022).
- **Pruebas:**
  - 11 unitarias (escape del filtro y reglas de la paginación).
  - 13 de integración (filtro, paginación, caracteres especiales y la consulta preparada).
  - 10 flujos nuevos (F-01 a F-10) en `herramientas/verificar_flujos.py` (D-025).

### Cambiado
- El catálogo se ordena por clave. Antes, la consulta no tenía `ORDER BY` y el orden dependía de cómo estuvieran guardadas las filas (D-022).
- `ConsultaArticulos` lee el filtro, la página y el tamaño de la petición, y el formulario de la tabla los reenvía como campos ocultos. Así, "Modificar" y "Eliminar" actúan sobre la fila que se ve aunque haya un filtro (D-023, D-024).

### Corregido
- Listar y buscar artículos usan `PreparedStatement`. Una clave con apóstrofo ya no rompe la búsqueda y no admite inyección SQL (hallazgo S1, en la parte que usa el catálogo; D-021).

## [v2.0] - 2026-12-15

Etiqueta `v2.0-jakarta`. Migración a **Java 17** y **Jakarta EE 10** sobre **GlassFish 7.1.1**, con el **mismo comportamiento** que el original: verificado con los 41 flujos de la matriz del diagnóstico (40 coinciden y 1 no se puede provocar con los datos del script; `docs/02-verificacion.md`).

### Agregado
- **Construcción con Maven** (`pom.xml`): WAR `proyectoUII`, `release 17`, UTF-8, `jakarta.jakartaee-web-api` 10.0.0 `provided` y `postgresql` 42.7.15 dentro del WAR (D-003).
- `WEB-INF/beans.xml` (CDI 4.0, `bean-discovery-mode="annotated"`) y `WEB-INF/glassfish-web.xml` (ruta de contexto `/proyectoUII`) (D-007).
- **Pruebas** (antes no había ninguna):
  - 38 unitarias de los tres validadores con JUnit 5 (D-012).
  - 27 de integración de acceso a datos, artículos y login con Testcontainers y PostgreSQL 16, cargado con los scripts originales (D-013).
- `herramientas/verificar_flujos.py`: recorre la matriz de flujos contra un despliegue real (D-015, D-018).
- **Documentación:** diagnóstico (`docs/01-diagnostico.md` y su PDF), verificación (`docs/02-verificacion.md`), creación de la base en LATIN1 (`docs/03-base-de-datos.md`) y el registro de decisiones.
- `.gitignore` (D-001).

### Cambiado
- **Estructura Maven** en la raíz del repositorio, copiada del original (`src/main/java`, `src/main/resources` y `src/main/webapp`). El original queda intacto en `Proyecto/` (D-002).
- **De Java 6 y Tomcat 7.0.27 a Java 17 y GlassFish 7.1.1.** Mojarra, Weld y JSTL los aporta el servidor (D-003, D-014, D-019).
- **Espacios de nombres:**
  - Los 30 imports `javax.*` pasan a `jakarta.*`, y lo mismo las 2 referencias de `web.xml` (D-004).
  - Las vistas usan los espacios de nombres `jakarta.faces.*` y `jakarta.tags.core` (D-008).
  - `web.xml` pasa a la versión 6.0, con el mismo mapeo `/faces/*`, la misma sesión de 30 minutos y el mismo `PROJECT_STAGE` (D-007).
- **Beans de JSF a CDI:** `@Named` con el ámbito de `jakarta.enterprise.context`, con los mismos nombres EL. `LoginJB` recibe `Identificado` con `@Inject` en lugar de guardarlo a mano en la sesión (D-005).
- `Usuario`, `Cliente` y `Articulo` son `Serializable`, y la conexión que guardan es `transient` (D-006).
- `Class.newInstance()` y los constructores `new Float/Long/Integer/Double` se sustituyen por sus reemplazos actuales (D-009).
- **Imágenes con ruta absoluta** (`url="/imagenes/…"`) en las vistas en uso. Faces 4.0 eliminó el reenvío que Mojarra 2.1 hacía de las rutas relativas bajo `/faces/`, y sin este cambio las imágenes respondían 500. Era una diferencia de la migración, no un error del original (D1, D-016).
- **Logout:** vacía el usuario identificado antes de invalidar la sesión. Con CDI, el bean de sesión sigue vivo hasta el final de la petición, y sin este cambio la página que se dibuja tras el logout seguía mostrando "Bienvenido admin". Era una diferencia de la migración, no un error del original (D2, D-017).

### Eliminado
- `META-INF/context.xml`, que solo usaba Tomcat (D-007).
- Los JAR de JSF y JSTL dentro del WAR (`jsf-api`, `jsf-impl`, `jstl` y `standard`): los aporta GlassFish (D-003).

### Corregido
- Nada. Los errores del original se conservan a propósito para mantener el mismo comportamiento (ver "Problemas conocidos").

## [v1.0] - 2012-10-15

Etiqueta `v1.0-original-2012`. Proyecto original de NetBeans 7.2 (JSF 2.1 con Mojarra 2.1.1, Java 6, Tomcat 7.0.27, PostgreSQL), tal como se entregó en 2012. La fecha es la del WAR compilado que lo acompaña.

### Agregado
- Catálogo público de artículos con imagen, precio, existencia, fecha de salida y requisitos, y la leyenda "aún no sale a la venta" para fechas futuras.
- Inicio y cierre de sesión de administrador y de cliente, con validadores del nombre de usuario y la contraseña.
- Alta, cambio y baja lógica de artículos para el administrador.
- Scripts `creacion.sql` y `llenado.sql` de la base `tiendasw`, y los diagramas de Visual Paradigm.

## Problemas conocidos

Errores del original que **no se corrigen**, porque el enunciado pide conservar su comportamiento (D-020). Las ubicaciones son del código actual. La explicación completa de cada uno está en el [`README.md`](README.md#problemas-conocidos).

- **Fechas con el patrón `YYYY`** (año de semana): en el alta la fecha se guarda como el primer día de la semana 1 de su año, y la baja muestra con el año siguiente las fechas de fin de diciembre. Además, el cambio suma un día a la fecha. Ubicación: `src/main/webapp/articuloEdicion.xhtml:100` y `:148`; `src/main/java/modelo/Articulo.java:310`.
- **`oEdicion` conserva el artículo anterior** si se abandona una edición. Ubicación: `src/main/java/modelo/jbs/EdicionArticulo.java:42-50` y `:29-31`.
- **Un artículo con existencia 0 no se puede modificar.** Ubicación: `src/main/java/modelo/Articulo.java:299`.
- **El cliente `opp` no tiene usuario,** así que ningún cliente puede iniciar sesión. Ubicación: `Proyecto/script/llenado.sql:90` y `:94`.
- **SQL concatenado** en el alta, el cambio y la baja de artículos (y en el login, donde lo mitigan los validadores). Ubicación: `src/main/java/modelo/Articulo.java:260`, `:314` y `:353-354`; `Usuario.java:28-32` y `Cliente.java:39-43`.
- **Contraseñas en texto plano,** y las credenciales de la base escritas en el código. Ubicación: `Proyecto/script/creacion.sql:52`, `llenado.sql:89-90` y `src/main/java/modelo/AccesoDatos.java:27-29`.
- **`finalize()` en `AccesoDatos`:** API marcada para eliminación, que deja un aviso de compilación. Ubicación: `src/main/java/modelo/AccesoDatos.java:58`.
