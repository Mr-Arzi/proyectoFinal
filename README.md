# proyectoUII: tienda web migrada a Java 17 y Jakarta EE 10

Tienda de software hecha en 2012 con JSF 2.1 sobre Tomcat 7 y Java 6, con la base PostgreSQL `tiendasw`. Este repositorio la migra a **Java 17** y **Jakarta EE 10** (Faces 4.0, CDI 4.0, Servlet 6.0) sobre **GlassFish 7.1.1**, con Maven y pruebas automáticas, **sin cambiar su comportamiento**, y le agrega **filtro y paginación en el catálogo**.

| Versión (etiqueta) | Contenido |
|---|---|
| `v1.0-original-2012` | El proyecto original de NetBeans, sin cambios (en `Proyecto/`) |
| `v2.0-jakarta` | La migración: mismo comportamiento, verificado con 41 flujos en GlassFish 7.1.1 + JDK 17 |
| `v2.1` | Filtro por nombre, marca y categoría, y paginación del catálogo |

Los cambios por versión están en [`CHANGELOG.md`](CHANGELOG.md).

## Estructura

| Ruta | Contenido |
|---|---|
| `pom.xml`, `src/main/` | La aplicación migrada (WAR `proyectoUII`) |
| `src/test/` | Pruebas unitarias (JUnit 5) y de integración (Testcontainers) |
| `Proyecto/` | El original de 2012, **solo de lectura**: proyecto de NetBeans, scripts SQL (`Proyecto/script/`), diagramas |
| `herramientas/verificar_flujos.py` | Recorre la matriz de flujos contra un despliegue real |
| `docs/` | Diagnóstico (y su PDF), instrucciones de la base, verificación y registro de decisiones |

## Requisitos

| Elemento | Versión | Comprobado con |
|---|---|---|
| JDK | 17 | OpenJDK 17.0.21.1 (Ubuntu) |
| Maven | 3.6.3 o superior (lo exigen los plugins del `pom.xml`) | 3.8.7 |
| PostgreSQL | 16 (servidor y `psql`) en `localhost:5432` | 16.15 (Ubuntu 24.04) |
| GlassFish | 7.1.1 (Jakarta EE 10) sobre JDK 17 | 7.1.1, commit `8e05816b` |
| Docker | Opcional: solo para las pruebas de integración | 29.9.2 |
| Python 3 | Opcional: solo para `herramientas/verificar_flujos.py` | 3.12 |

GlassFish 8 exige JDK 21 y queda fuera de alcance (ver `docs/decisiones.md`, D-019).

## 1. Crear la base `tiendasw`

La aplicación se conecta siempre a `jdbc:postgresql://localhost/tiendasw` con el usuario `usrtiendasw` y la contraseña `usrtiendasw`, que están fijos en el código. Los scripts de 2012 están en `Proyecto/script/` y no se modifican. **`llenado.sql` está en LATIN1**, así que hay que cargarlo declarando esa codificación. Desde la raíz del repositorio:

```bash
sudo -u postgres psql -v ON_ERROR_STOP=1 -c "CREATE DATABASE tiendasw ENCODING 'LATIN1' LC_COLLATE 'C' LC_CTYPE 'C' TEMPLATE template0;"
sudo -u postgres psql -v ON_ERROR_STOP=1 -d tiendasw < Proyecto/script/creacion.sql
PGCLIENTENCODING=LATIN1 psql -h localhost -U usrtiendasw -d tiendasw < Proyecto/script/llenado.sql   # contraseña: usrtiendasw
```

El último paso da 6 `INSERT 0 1` y **un error esperado** (`violates foreign key constraint "fkcliente229643"`), que es un defecto del script original (ver "Problemas conocidos"). La explicación de cada opción, cómo comprobar la carga y cómo rehacerla están en [`docs/03-base-de-datos.md`](docs/03-base-de-datos.md).

## 2. Compilar y probar

```bash
export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64   # si el JDK por omisión no es el 17
mvn -B clean verify
```

- Genera `target/proyectoUII.war` y ejecuta **49 pruebas unitarias** (validadores, filtro y reglas de la paginación) y **40 de integración** (acceso a datos, artículos y login contra PostgreSQL 16 en un contenedor desechable, cargado con los scripts originales como en el paso 1).
- Las pruebas de integración necesitan Docker. Si no lo hay, se omiten y la construcción continúa.
- Las pruebas que fijan errores del original (por ejemplo, el día que suma el cambio de artículo) documentan el comportamiento actual a propósito.

## 3. Desplegar en GlassFish 7.1.1

1. GlassFish tiene que correr con **JDK 17**. Fija la ruta en `glassfish7/glassfish/config/asenv.conf`:
   ```
   AS_JAVA="/usr/lib/jvm/java-17-openjdk-amd64"
   ```
2. Arranca el dominio y despliega el WAR:
   ```bash
   glassfish7/bin/asadmin start-domain
   glassfish7/bin/asadmin deploy --force=true target/proyectoUII.war
   ```
   La ruta de contexto `/proyectoUII` la fija `WEB-INF/glassfish-web.xml`. La implementación de Faces (Mojarra), CDI (Weld) y JSTL la aporta GlassFish; el WAR solo lleva el driver de PostgreSQL.
3. Abre **http://localhost:8080/proyectoUII/**.

## 4. Usar la aplicación

**Credenciales de prueba** (vienen de `llenado.sql`; son solo para desarrollo):

| Usuario | Contraseña | Qué puede hacer |
|---|---|---|
| `admin` | `123456` | Administrador: en el catálogo ve "Agregar", "Modificar" y "Eliminar" |
| `opp026` | `123456` | Existe, pero **no puede iniciar sesión**: le falta su fila en `cliente` (ver "Problemas conocidos") |

**Catálogo** ("Consultar catálogo"): es público y muestra solo los artículos activos.

- **Filtro:** por **nombre**, **marca** y **categoría**. Busca el texto en cualquier parte del campo, sin distinguir mayúsculas, y los filtros se combinan. `%`, `_` y `'` se buscan tal cual.
- **Paginación:** de **2, 5 o 10** artículos por página (5 por omisión), con el total, "Página x de y" y "Anterior"/"Siguiente". Cambiar el filtro vuelve a la página 1, y una página fuera de rango se ajusta a la primera o a la última.
- **URL:** el filtro y la página quedan en la dirección (por ejemplo, `…/faces/consultarCatalogo.xhtml?marca=micro&tam=2`), así que se pueden guardar.

## 5. Verificar los flujos contra el despliegue

```bash
python3 herramientas/verificar_flujos.py --base http://localhost:8080/proyectoUII
```

- Recorre como un navegador 49 flujos: los 41 de la matriz del diagnóstico, salvo C-05 y L-09, y los 10 del filtro.
- Escribe una tabla con el resultado de cada uno y termina con código 1 si alguno difiere.
- Necesita la base tal como la deja el paso 1. Los flujos de edición escriben en ella: el script guarda antes una copia de la tabla `articulo` y la restaura al terminar.
- C-05 y L-09 (base caída) se ejecutan aparte con `--base-caida`, con PostgreSQL detenido.
- El último resultado y el entorno están en [`docs/02-verificacion.md`](docs/02-verificacion.md).

## Solución de problemas

| Síntoma | Causa | Solución |
|---|---|---|
| `mvn` compila con otro JDK (`mvn -v` no dice 17) | `JAVA_HOME` apunta a otro JDK | `export JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64` |
| La cabecera `X-Powered-By` de GlassFish no dice `Java/…/17` | GlassFish arrancó con otro JDK | Fija `AS_JAVA` en `asenv.conf` y reinicia el dominio |
| `encoding "LATIN1" does not match locale …` al crear la base | Falta `LC_COLLATE 'C' LC_CTYPE 'C' TEMPLATE template0` | Usa la orden completa del paso 1 |
| `invalid byte sequence for encoding "UTF8": 0xe1` al cargar `llenado.sql` | Falta `PGCLIENTENCODING=LATIN1` | Ver `docs/03-base-de-datos.md`, apartado 5 (rehacer) |
| `psql` muestra `Ofim�tica` | La salida no va a una terminal y `psql` usa LATIN1 | Consulta con `PGCLIENTENCODING=UTF8` |
| `password authentication failed for user "usrtiendasw"` | La base o el rol no existen, o `pg_hba.conf` no permite contraseña por TCP | Repite el paso 1; Ubuntu permite `scram-sha-256` en `localhost` por omisión |
| El catálogo sale vacío, sin mensaje | PostgreSQL no responde (comportamiento del original) | Arranca PostgreSQL; la traza la escribe la aplicación en la salida de error de GlassFish |
| Las pruebas de integración aparecen como omitidas (`Skipped`) | No hay Docker o el usuario no puede usar el socket | Arranca Docker o agrega el usuario al grupo `docker` |
| Una página muestra su código fuente XHTML | Se pidió sin `/faces/` (por ejemplo, `/proyectoUII/login.xhtml`) | Usa las URL bajo `/faces/`; ver "Problemas conocidos" |
| Un error de validación o de login aparece al pie de la página en una lista roja | No hay `h:messages`; Mojarra muestra los mensajes así en modo *Development* (igual que en 2012) | Comportamiento conservado |
| El filtro `OFIMÁTICA` no encuentra `Ofimática` | La base LATIN1 con configuración regional `C` solo iguala mayúsculas y minúsculas ASCII | Escribe el acento en minúscula (`OFIMáTICA` sí encuentra) |

## Problemas conocidos

Errores del original de 2012 que **no se corrigen**: el enunciado pide conservar el comportamiento (`docs/decisiones.md`, D-020). Las líneas son del código actual.

| Problema | Efecto | Ubicación |
|---|---|---|
| Fechas con el patrón `YYYY` (año de semana) en lugar de `yyyy` | En el alta, la fecha escrita se guarda como el primer día de la semana 1 de su año (con la región `es_ES` y UTC−6, `2012-05-20` se guarda como `2012-01-01`); en la baja, fechas de fin de diciembre se muestran con el año siguiente. Además, el cambio suma un día a la fecha (`modificar()`) | `src/main/webapp/articuloEdicion.xhtml:100` (baja) y `:148` (alta); `src/main/java/modelo/Articulo.java:310` (día sumado) |
| `oEdicion` conserva el artículo anterior | Si se abandona un "Modificar" y se elige otro artículo, el formulario sigue mostrando el primero (y guardar lo modificaría) | `src/main/java/modelo/jbs/EdicionArticulo.java:42-50` (`getArticulo()` solo recarga si la clave está vacía, y solo `almacena()` la vacía, en `:29-31`) |
| Existencia 0 | Un artículo con existencia 0 (por ejemplo, AutoCAD, `SW00003`) no se puede modificar: `modificar()` lo trata como "faltan datos" y la vista se queda sin avisar | `src/main/java/modelo/Articulo.java:299` |
| Cliente `opp` sin usuario | El cliente se da de alta con la clave `opp`, pero el usuario se llama `opp026`: el `INSERT` en `cliente` falla y ningún cliente puede iniciar sesión | `Proyecto/script/llenado.sql:90` (usuario `opp026`) y `:94` (cliente `opp`) |
| SQL concatenado en alta, cambio y baja de artículos | Un apóstrofo en un texto rompe la operación (por ejemplo, el nombre `O'Reilly`) y permite inyección SQL (solo el administrador llega a estas pantallas). También el login concatena la clave y la contraseña; ahí lo mitigan los validadores, que solo admiten letras y dígitos. Listar y buscar artículos sí usan `PreparedStatement` desde la v2.1 | `src/main/java/modelo/Articulo.java:260` (`insertar`), `:314` (`modificar`), `:353-354` (`eliminar`); `src/main/java/modelo/Usuario.java:28-32` y `Cliente.java:39-43` (login) |
| Contraseñas en texto plano | Las contraseñas de los usuarios se guardan y se comparan sin cifrar, y la de la base está escrita en el código | `Proyecto/script/creacion.sql:52` (columna `psswd`) y `llenado.sql:89-90`; `src/main/java/modelo/AccesoDatos.java:27-29` (URL, usuario y contraseña de la base) |
| `finalize()` en `AccesoDatos` | API marcada para eliminación desde JDK 18: deja un aviso de compilación. Es lo único que cierra una conexión cuando una excepción ocurre entre `conectar()` y `desconectar()` | `src/main/java/modelo/AccesoDatos.java:58` |

Hay otros hallazgos menores (por ejemplo, las vistas pedidas sin `/faces/` entregan el fuente XHTML, o `almacena()` no comprueba el rol en el servidor). Están en [`docs/01-diagnostico.md`](docs/01-diagnostico.md), sección 9.

## Documentación

- [`docs/01-diagnostico.md`](docs/01-diagnostico.md) (y su PDF): diagnóstico del original, matriz de flujos y plan.
- [`docs/02-verificacion.md`](docs/02-verificacion.md): entorno, despliegue y resultado de cada flujo.
- [`docs/03-base-de-datos.md`](docs/03-base-de-datos.md): creación de la base y carga de los scripts.
- [`docs/decisiones.md`](docs/decisiones.md): qué se cambió en cada paso, por qué y qué se descartó.
