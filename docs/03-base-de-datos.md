# Base de datos `tiendasw`: creación y carga de los scripts de 2012

Instrucciones para crear la base `tiendasw` en PostgreSQL y cargar los scripts originales `Proyecto/script/creacion.sql` y `Proyecto/script/llenado.sql` **sin modificarlos**.

Se probaron en un PostgreSQL 16 limpio el 2026-12-15 (ver "Verificación" al final). Todas las órdenes se ejecutan desde la raíz del repositorio (`ProyectoFinal/`).

## 1. Por qué hace falta LATIN1

| Archivo | Codificación | Fin de línea | Contenido |
|---|---|---|---|
| `creacion.sql` | ASCII | CRLF | Tablas, claves foráneas, rol `usrtiendasw` y permisos. **No crea la base**: la orden `CREATE DATABASE` está dentro de un comentario |
| `llenado.sql` | **ISO-8859-1 (LATIN1)**, no es UTF-8 válido | CRLF | 4 artículos, 2 usuarios y 1 cliente. Tiene 35 caracteres acentuados (á, é, í, ñ, ó, ú), por ejemplo `Ofimática` |

`psql` usa por omisión la codificación de la terminal (UTF-8 en Ubuntu). Si `llenado.sql` se carga así, el servidor rechaza el byte `0xE1` de `á` (`invalid byte sequence for encoding "UTF8"`) y **no se inserta ninguno de los 4 artículos**, porque todos tienen algún acento. Solo entran los 2 usuarios. Hay que declarar que el cliente envía LATIN1 con `PGCLIENTENCODING=LATIN1`. Así se carga el archivo tal como está, sin convertirlo ni editarlo.

La base se crea con codificación LATIN1, la que indica el comentario de `creacion.sql` (`CREATE DATABASE tiendasw ENCODING = 'LATIN1'`). La aplicación no se ve afectada: el driver JDBC siempre conversa en UTF-8 y el servidor convierte.

## 2. Requisitos

- PostgreSQL 16 (servidor y cliente `psql`) escuchando en `localhost:5432`. Es la URL fija en `AccesoDatos.java:26`: `jdbc:postgresql://localhost/tiendasw`.
- Acceso como superusuario `postgres`. En Ubuntu, `sudo -u postgres`.
- Que no exista ya una base `tiendasw` ni un rol `usrtiendasw`. Si existen, ver el apartado 5.

## 3. Pasos

### 3.1 Crear la base

```bash
sudo -u postgres psql -v ON_ERROR_STOP=1 -c "CREATE DATABASE tiendasw ENCODING 'LATIN1' LC_COLLATE 'C' LC_CTYPE 'C' TEMPLATE template0;"
```

Resultado esperado: `CREATE DATABASE`.

- `TEMPLATE template0` es obligatorio: la plantilla por omisión (`template1`) está en UTF-8 y PostgreSQL no permite cambiar la codificación al copiarla.
- `LC_COLLATE 'C'` y `LC_CTYPE 'C'` son necesarios porque LATIN1 no es compatible con la configuración regional `*.UTF-8` del clúster. La orden del comentario de 2012, sin estas opciones, falla en un clúster UTF-8. La aplicación no ordena ni compara texto en SQL (no hay `ORDER BY`, `LIKE`, `lower` ni `upper`), así que la configuración regional `C` no cambia su comportamiento.

### 3.2 Crear las tablas, el rol y los permisos

```bash
sudo -u postgres psql -v ON_ERROR_STOP=1 -d tiendasw < Proyecto/script/creacion.sql
```

Resultado esperado: 5 `CREATE TABLE`, 4 `ALTER TABLE`, `CREATE ROLE` y 5 `GRANT`, sin errores.

- El archivo se pasa con `<` y no con `-f`: así lo abre tu usuario, porque `postgres` no tiene permiso para leer dentro de tu carpeta personal.
- El script crea el rol `usrtiendasw` con la contraseña `usrtiendasw`, que es la que tiene fija `AccesoDatos.java:27-28`. Las tablas pertenecen a `postgres` y el rol solo recibe `select`, `insert`, `delete` y `update`.

### 3.3 Cargar los datos con `client_encoding` LATIN1

```bash
PGCLIENTENCODING=LATIN1 psql -h localhost -U usrtiendasw -d tiendasw < Proyecto/script/llenado.sql
```

Cuando lo pida, escribe la contraseña `usrtiendasw`. La carga se hace con el usuario de la aplicación y por TCP, igual que la conexión JDBC, así que también comprueba la autenticación y los permisos.

Resultado esperado: 6 `INSERT 0 1` (4 artículos y 2 usuarios) y **un error esperado** en la última orden:

```
ERROR:  insert or update on table "cliente" violates foreign key constraint "fkcliente229643"
DETAIL:  Key (clave)=(opp) is not present in table "usuario".
```

Es un defecto del script original (hallazgo F8 del diagnóstico): el cliente se da de alta con la clave `opp`, pero el usuario se llama `opp026`. No se corrige en la fase 2 (decisión 1 de `CLAUDE.md`); su corrección es la tarea 2b.7. Por eso **no** se usa `ON_ERROR_STOP` en este paso, aunque daría lo mismo, porque es la última orden del archivo.

### 3.4 Comprobar la carga

```bash
PGCLIENTENCODING=UTF8 psql -h localhost -U usrtiendasw -d tiendasw -c "SHOW server_encoding;" \
  -c "SELECT clave, nombre, tipo, existencia, bajalogica FROM articulo ORDER BY clave;" \
  -c "SELECT clave, tipo FROM usuario ORDER BY clave;" \
  -c "SELECT count(*) AS clientes FROM cliente;"
```

Resultado esperado:

| Consulta | Resultado |
|---|---|
| `server_encoding` | `LATIN1` |
| `articulo` | `SW00001` Office 2010 (`Ofimática`, existencia 4), `SW00002` Windows 7 Ultimate 32 & 64 bits (`Operativo`, 13), `SW00003` AutoCAD (`Desarrollo`, 0), `SW00004` Rosetta Stone (`Educativo`, 10). Todos con `bajalogica` 0 |
| `usuario` | `admin` (tipo 0, administrador) y `opp026` (tipo 1) |
| `cliente` | 0 filas |

Si aparece `Ofimática` con la `á` correcta, la carga quedó bien.

- `PGCLIENTENCODING=UTF8` asegura que el resultado se muestre en UTF-8. Sin esa variable, `psql` detecta la codificación de la terminal, pero cuando la salida no va a una terminal (por ejemplo, con una tubería o redirigida a un archivo) usa la del servidor (LATIN1) y muestra `Ofim�tica`. Es un problema de visualización, no de datos.
- Si falta algún artículo, la carga se hizo sin `PGCLIENTENCODING=LATIN1`: repite desde el apartado 5.

## 4. Particularidades de los datos (se conservan en la fase 2)

- **Saltos de línea CRLF dentro de los textos.** Los campos de varias líneas (`requisitosHW`, `requisitosSW`) se guardan con `\r\n`, porque el script tiene fin de línea CRLF y esos saltos están dentro de las cadenas. No se sabe cómo quedaron en la base de 2012, porque dependía de cómo se cargó en Windows: "no determinado".
- **Fechas raras pero válidas:** `SW00003` tiene `fechasalida` `1012-03-24` (año 1012) y `SW00002` se escribe `'2008-03-15 '`, con un espacio, que PostgreSQL acepta.
- **Credenciales de prueba:** `admin` / `123456` (administrador). `opp026` / `123456` existe en `usuario`, pero no puede iniciar sesión como cliente porque no tiene fila en `cliente` (hallazgo F8). Son contraseñas en texto plano del script original: solo se documentan (decisión 2 de `CLAUDE.md`).

## 5. Rehacer desde cero

`creacion.sql` falla si el rol `usrtiendasw` ya existe (`role "usrtiendasw" already exists`), y con `ON_ERROR_STOP` se detiene antes de los `GRANT`. Para repetir la carga, borra primero la base y el rol:

```bash
sudo -u postgres dropdb --if-exists tiendasw
sudo -u postgres dropuser --if-exists usrtiendasw
```

y vuelve al apartado 3.1. `dropuser` falla si el rol tiene permisos en otra base. En ese caso, revisa con `sudo -u postgres psql -c '\du'` dónde se usa.

## 6. Solución de problemas

| Mensaje | Causa | Solución |
|---|---|---|
| `encoding "LATIN1" does not match locale "es_ES.UTF-8"` (o similar) | Falta `LC_COLLATE 'C' LC_CTYPE 'C'` | Usa la orden completa del apartado 3.1 |
| `new encoding (LATIN1) is incompatible with the encoding of the template database (UTF8)` | Falta `TEMPLATE template0` | Ídem |
| `invalid byte sequence for encoding "UTF8": 0xe1 ...` al cargar `llenado.sql` | Falta `PGCLIENTENCODING=LATIN1` | Apartado 5 y repite con la orden del apartado 3.3 |
| Se ve `Ofim�tica` al consultar | El cliente `psql` usa LATIN1 porque la salida no va a una terminal | Consulta con `PGCLIENTENCODING=UTF8`, como en el apartado 3.4 |
| `could not open file ... Permission denied` | Se usó `-f` con `sudo -u postgres` | Pasa el archivo con `<`, como en el apartado 3.2 |
| `password authentication failed for user "usrtiendasw"` | Rol no creado, o `pg_hba.conf` no permite contraseña por TCP | Repite el apartado 3.2; en Ubuntu, `pg_hba.conf` permite `scram-sha-256` en `127.0.0.1` y `::1` por omisión |

## 7. Verificación

Ejecutado el 2026-12-15 contra un contenedor desechable `postgres:16` (la imagen local de Docker, PostgreSQL 16, con la configuración regional `en_US.utf8` por omisión) publicado en `127.0.0.1:55432`, con el cliente `psql` 16.15 de Ubuntu. Las órdenes son las de los apartados 3.1 a 3.4. Las únicas diferencias son que `sudo -u postgres` se sustituyó por variables de entorno (`PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`) que apuntan al contenedor, y que se añadió `-X` para no leer un `~/.psqlrc` personal. El clúster local del equipo no se tocó.

Los resultados están en `docs/decisiones.md`, entrada D-011.
