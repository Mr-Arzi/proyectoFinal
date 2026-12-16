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
| WAR | `target/proyectoUII.war`, commit `7cb77df` sin cambios locales, SHA-256 `62f20a82cbeac16b2db6b45bca32d721dd7a8b18a77a181c8d464405c28d13a2` (4 208 411 bytes) | `mvn -B clean verify` con Maven 3.8.7 y JDK 17.0.21.1: 38 pruebas unitarias y 27 de integración, 0 fallos |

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
- **Comprobación mínima:** `GET http://localhost:8080/proyectoUII/` responde 200 (7 398 bytes) con el menú "Inicio", "Consultar catálogo" y "Login". Los flujos completos se verifican en la tabla siguiente.

## 3. Matriz de flujos

La columna "Flujo" repite la pantalla y la acción del diagnóstico; el resultado esperado detallado está en `docs/01-diagnostico.md`, sección 10. Entorno E1 en todas las filas.

| ID | Pantalla | Acción | Estado | Resultado observado | Fecha |
|---|---|---|---|---|---|
| N-01 | — | Abrir la aplicación | Pendiente (2.12b) | | |
| N-02 | Menú | "Consultar catálogo" | Pendiente (2.12b) | | |
| N-03 | Menú | "Login" (sin sesión) | Pendiente (2.12b) | | |
| C-01 | Catálogo | Ver sin sesión | Pendiente (2.12b) | | |
| C-02 | Catálogo | Ver un artículo con fecha futura | Pendiente (2.12b) | | |
| C-03 | Catálogo | Ver como administrador | Pendiente (2.12b) | | |
| C-04 | Catálogo | Ver como cliente | Pendiente (2.12b) | | |
| C-05 | Catálogo | Ver con la base caída | Pendiente (2.12b) | | |
| L-01 | Login | Iniciar sesión como administrador | Pendiente (2.12b) | | |
| L-02 | Login | Contraseña incorrecta | Pendiente (2.12b) | | |
| L-03 | Login | Iniciar sesión como cliente del script | Pendiente (2.12b) | | |
| L-04 | Login | Usuario inexistente | Pendiente (2.12b) | | |
| L-05 | Login | Validación: campos vacíos | Pendiente (2.12b) | | |
| L-06 | Login | Validación: usuario corto | Pendiente (2.12b) | | |
| L-07 | Login | Validación: caracteres no permitidos | Pendiente (2.12b) | | |
| L-08 | Login | Validación: contraseña fuera de rango | Pendiente (2.12b) | | |
| L-09 | Login | Base caída | Pendiente (2.12b) | | |
| L-10 | Login | Abrir `login` con sesión iniciada | Pendiente (2.12b) | | |
| O-01 | Cualquiera | "Logout" en el menú | Pendiente (2.12b) | | |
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
