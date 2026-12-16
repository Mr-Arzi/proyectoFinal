# Proyecto final: migración de proyectoUII (JSF, 2012) a Java 17 y Jakarta EE

Tienda web de 2012 (base `tiendasw`). Hay que:

1. Diagnosticarla.
2. Migrarla a Java 17 y Jakarta EE **sin cambiar su comportamiento**.
3. Agregarle una funcionalidad nueva.
4. Documentarla.

Todo en español: informes, commits, README, changelog y comentarios. El código conserva el idioma y los nombres que ya usa el proyecto.

## Hechos confirmados en la exploración (verifícalos, no los repitas a ciegas)

| Dato | Valor |
|---|---|
| Raíz de trabajo | `ProyectoFinal/` (repositorio Git con ramas `master` y `develop`) |
| Aplicación | `Proyecto/proyectoUII/` (Ant de NetBeans 7.2, Java 1.6, Tomcat 7.0.27) |
| Proyecto migrado | Raíz del repositorio (`ProyectoFinal/`): `pom.xml` y `src/main/...`, copiados del original. `Proyecto/` queda intacto y solo se lee |
| Código | `src/java`, `src/conf`, vistas en `web/` |
| Otros entregables de 2012 | `Proyecto/script/` (creacion.sql, llenado.sql), `Proyecto/VP/`, `Proyecto/imagenes/` |
| JSF | Mojarra 2.1.1 (jsf-api/jsf-impl), JSTL 1.1.2 |
| Base de datos | PostgreSQL, `DriverManager`, sin JNDI ni pool |
| Beans | `ConsultaArticulos` (request), `EdicionArticulo` (session), `Identificado` (session), `LoginJB` (request) |
| Descriptores | Solo `web.xml` (Servlet 3.0) y `context.xml` de Tomcat. No hay `faces-config.xml`, `beans.xml` ni `persistence.xml` |
| `javax.*` | 30 imports (27 faces, 3 servlet) más 2 referencias en `web.xml`. Ninguno del JDK |
| Pruebas | No existen |

## Reglas de trabajo

- **Una tarea a la vez** (ver "Protocolo de tareas y commits"). Al terminar cada fase, resume y espera mi aprobación.
- **No modifiques nada dentro de `Proyecto/`.** Es el original de 2012 y solo se lee. El proyecto nuevo (Maven) va en la raíz del repositorio.
- **Los commits los hago yo, no tú.** Nunca ejecutes `git add`, `git commit`, `git tag`, `git init` ni `git push`. Sí puedes usar `git status`, `git diff` y `git log`.
- **No inventes nada.** Si un dato no está en el código, escribe "no determinado" y pregúntame.
- **No digas que algo funciona si no lo ejecutaste.** Distingue siempre "compila", "despliega" y "flujo probado".
- **Documenta cada cambio relevante** en `docs/decisiones.md`: qué había, qué se cambió, por qué y qué alternativa se descartó. Tengo que poder defenderlo.
- No cambies los finales de línea (solo los `.java`, los `.sql` y 2 plantillas usan CRLF; se respeta el de cada archivo) ni reformatees archivos: el diff de cada commit debe contener solo el cambio de la tarea.
- No incluyas en ningún bloque de commit `build/`, `dist/`, `nbproject/private/`, `sesiones/`, `target/`, contraseñas nuevas ni archivos del IDE.
- Las etiquetas (`v1.0-original-2012`, `v2.0-jakarta`, `v2.1`) las pongo yo: dime cuándo corresponde y con qué comando. `v1.0-original-2012` va en `master`; las demás en `develop`.
- **Ramas:** `master` guarda el proyecto original y solo recibe el pull request final. El trabajo va en `develop`. Antes de cada tarea confirma con `git branch --show-current` que estás en `develop` (o en la rama de la fase 3) y avísame si no es así.
- El pull request final debe fusionarse **conservando los commits** (merge commit o rebase), nunca con squash, porque el historial incremental es parte de la evaluación.
- Si copias o adaptas código externo, anota la fuente en `docs/decisiones.md`.
- Nunca ejecutes ni copies al proyecto nada de `.github/modernize/` sin mostrármelo antes. Es ajeno a la aplicación.

## Decisiones tomadas

1. **Primero migrar, después corregir.** Durante la fase 2 se conservan los errores funcionales del original (fechas con `YYYY`, `oEdicion` que conserva el artículo anterior, existencia 0, etc.) para poder demostrar "mismo comportamiento". Las correcciones van después de `v2.0-jakarta`, en commits `fix` separados (fase 2b).
2. **Seguridad.** Se corrige el SQL concatenado con `PreparedStatement` en la fase 2b. Las contraseñas en texto plano y las credenciales en el código **solo se documentan** en el diagnóstico.
3. **Código sin uso** (`registrarCliente`, `consultarCatalogo_1` y `_2`, `Cliente`, `Venta`, `Direccion`, `FiltroAcceso`, `images2/`): se migra a Jakarta (imports y namespaces) pero no se repara ni se elimina. `FiltroAcceso` no se activa en la fase 2.
4. **Base de datos.** Se mantiene `DriverManager`, sin pool ni JNDI. El driver `pgjdbc` va como dependencia dentro del WAR.
5. **Referencia de comportamiento.** Ejecutar el original es opcional. Si no se hace, la matriz de flujos se marca "deducida del código".

## Versiones objetivo

| Elemento | Versión |
|---|---|
| Compilación | `release 17` |
| API | Jakarta EE 10 Web Profile (Faces 4.0, CDI 4.0, Servlet 6.0), alcance `provided` |
| Servidor principal | GlassFish 7.1.1 sobre JDK 17 |
| Verificación adicional | GlassFish 8.0.5 sobre JDK 21, con el mismo WAR |
| Construcción | Maven. El `pom.xml` va en la raíz del repositorio (`ProyectoFinal/`) |
| Driver | `org.postgresql:postgresql` 42.x, alcance de ejecución dentro del WAR |

La rama 8 de GlassFish exige JDK 21 y la empresa usará Java 17, por eso el servidor principal es la 7.1.1. No subas `release` a 21 ni uses APIs exclusivas de Jakarta EE 11.

Antes de fijar versiones de librerías y plugins, comprueba en Maven Central que existan y que soporten Jakarta EE 10. Si JSTL (`jakarta.tags.core`) no viene en la API de Web Profile, agrégala con el alcance correcto y confirma que el servidor aporta la implementación.

## Protocolo de tareas y commits

Cada tarea sigue estos pasos:

1. **Anuncia la tarea** en una línea: número, nombre y archivos que tocarás.
2. **Haz solo esa tarea.** No adelantes la siguiente.
3. **Verifica** lo que corresponda y di exactamente qué ejecutaste y qué resultado dio.
4. **Detente** y entrégame este bloque, sin ejecutar nada de git que modifique el repositorio:

```
TAREA N COMPLETADA: <nombre>

Qué se hizo: <2 a 4 líneas>
Verificación: <comando ejecutado y resultado, o "no verificado" y por qué>
Archivos modificados: <salida de git status --short>

Para el commit:
  git add <rutas exactas>
  git commit -m "tipo(alcance): descripción"

Siguiente tarea: <N+1, nombre>
Responde "sigue" para continuar.
```

5. **No empieces la siguiente tarea** hasta que yo responda. Si te digo que hay un problema, corrígelo dentro de la misma tarea.

Reglas del bloque:

- Rutas exactas en `git add`, nunca `git add .` ni `git add -A`.
- Una tarea = un cambio lógico = un commit. Si mezcla temas, divídela.
- Tipos de commit: `docs`, `build`, `refactor`, `feat`, `fix`, `test`, `chore`. Formato `tipo(alcance): descripción`.
- Tras un movimiento de archivos con `git mv`, dime que ejecute `git status` para confirmar que Git los detectó como renombrados.
- Si una tarea deja el proyecto sin compilar, indícalo y explica cuándo volverá a compilar.

## Fase 0: Línea base

El repositorio ya existe. `master` tiene el primer commit con el proyecto original y yo trabajo en la rama `develop`. Al final se hará un pull request de `develop` a `master`.

- **0.1** Solo lectura. Revisa con `git log --oneline --all --graph`, `git branch -a`, `git tag`, `git remote -v` y `git ls-files`: en qué rama estás, qué contiene el primer commit, y si hay archivos versionados que no deberían estar (`build/`, `dist/`, `sesiones/`, `nbproject/private/`, `.github/modernize/`). Muéstrame el contenido de `.github/modernize/` sin ejecutar nada.
- **0.2** Revisa si existe `.gitignore`. Si falta o está incompleto, créalo o complétalo con `build/`, `dist/`, `nbproject/private/`, `sesiones/`, `target/`, archivos de IDE y `.github/modernize/` (según lo que yo decida). Commit: `chore: agregar .gitignore`.
- **0.3** Si algún archivo de esa lista ya está versionado, dame el comando `git rm --cached <rutas>` en un commit aparte: `chore: dejar de versionar archivos generados`.
- **0.4** Dime que ponga la etiqueta `v1.0-original-2012` en el commit de `master` con el proyecto original sin modificar (con `git tag v1.0-original-2012 <hash>`), si todavía no existe.

Estando en `develop`, no crees ramas nuevas para la migración. Las fases 0 a 2b se hacen directamente en `develop`.

## Fase 1: Diagnóstico (sin modificar código de la aplicación)

La exploración inicial ya existe. Ahora hay que verificarla y convertirla en el informe. Cada tarea lleva su commit `docs(diagnostico): ...`.

- **1.1** Verifica cada afirmación que cite archivo y línea. Marca como "confirmado", "corregido" o "no verificable". Corrige lo que esté mal. Revisa en especial: la exposición del fuente XHTML sin `/faces/` (`web.xml:12-15`), el `c:if` dentro de `h:dataTable` y el comportamiento exacto de `LoginJB.java:33-36`.
- **1.2** Redacta `docs/01-diagnostico.md` con estas secciones: resumen y estructura, dependencias (tabla con el reemplazo de cada una), paquetes `javax.*` por archivo, beans con su ámbito actual y el CDI propuesto, descriptores, vistas, APIs retiradas de Java, base de datos, hallazgos.
- **1.3** Agrega la **matriz de flujos** (pantalla, acción, entrada, resultado esperado), con casos de error: login inválido, validaciones fallidas y acceso directo por URL a la edición sin sesión. Marca cada resultado como "deducido del código" o "ejecutado".
- **1.4** Agrega el **plan de migración**: pasos ordenados por prioridad, dependencias entre ellos, riesgo y esfuerzo estimado en horas de una persona. Incluye la fase 2b y la fase 3.
- **1.5** Convierte a `docs/01-diagnostico.pdf` y revisa que las tablas no se corten.

**Detente aquí y espera mi aprobación.**

## Fase 2: Migración

Cada punto es una tarea con su commit. Si uno es grande, divídelo y muéstrame la lista antes.

- **2.1** Estructura Maven en la raíz del repositorio. Los fuentes se **copian** desde `Proyecto/proyectoUII/` (no se mueven), sin cambiar contenido: `src/java` a `src/main/java`, `src/conf` a `src/main/resources`, `web` a `src/main/webapp`. El original no se toca.
- **2.2** `pom.xml`: packaging `war`, `release 17`, UTF-8, API Jakarta EE 10 Web `provided`, driver PostgreSQL, `finalName` `proyectoUII`. Verifica que `mvn clean package` genera el WAR (aunque aún falle por imports).
- **2.3** Imports `javax.*` a `jakarta.*` en **todos** los archivos (30 imports) y las 2 referencias de `web.xml`.
- **2.4** Beans a CDI: `@ManagedBean(name="oX")` a `@Named("oX")` con el ámbito `jakarta.enterprise.context`. Conserva los nombres EL. `LoginJB` debe recibir `Identificado` con `@Inject` en lugar de crearlo a mano, y tiene que seguir produciendo el mismo resultado. Documenta el cambio.
- **2.5** `Serializable` en `Usuario`, `Articulo` y los beans de sesión.
- **2.6** Descriptores: `web.xml` 6.0 (mantén el mapeo `/faces/*`, la sesión de 30 minutos y `PROJECT_STAGE`), `beans.xml` con `bean-discovery-mode="annotated"`, y `glassfish-web.xml` con `context-root` `/proyectoUII` en lugar de `context.xml`.
- **2.7** Vistas: namespaces `jakarta.faces.html`, `jakarta.faces.core`, `jakarta.faces.facelets` y `jakarta.tags.core`, en **todas** las vistas y plantillas, incluidas las sin uso.
- **2.8** APIs retiradas: `Class.newInstance()`, `new Float/Long/Integer/Double(...)`. Para `finalize()` en `AccesoDatos`, **propón** la alternativa y pregúntame, porque cambia cuándo se cierra la conexión.
- **2.9** Base de datos: instrucciones para cargar los scripts con `client_encoding` LATIN1. No cambies los scripts en esta fase.
- **2.10** Pruebas unitarias JUnit 5 de los 3 validadores. Para el de fecha, documenta el comportamiento actual aunque sea incorrecto.
- **2.11** Pruebas de integración de acceso a datos. Propón la opción (PostgreSQL local de pruebas, o Testcontainers si hay Docker) y pregúntame antes de elegir.
- **2.12** Despliegue en GlassFish 7.1.1 con JDK 17 y verificación de la matriz completa en `docs/02-verificacion.md` (flujo, resultado, entorno, fecha). Marca "pendiente" lo que no pudiste ejecutar.
- **2.13** Repite el despliegue en GlassFish 8.0.5 con JDK 21.

Correspondencia de ámbitos:

| Original (`javax.faces.bean`) | Nuevo |
|---|---|
| `@RequestScoped` | `jakarta.enterprise.context.RequestScoped` |
| `@SessionScoped` | `jakarta.enterprise.context.SessionScoped` + `Serializable` |
| `@ApplicationScoped` | `jakarta.enterprise.context.ApplicationScoped` |
| `@ViewScoped` | `jakarta.faces.view.ViewScoped` + `Serializable` |
| `@ManagedProperty("#{otro}")` | `@Inject` |

Errores frecuentes:

- `@Named` solo equivale a `@Dependent`: agrega siempre el ámbito.
- No importes un ámbito de `javax.faces.bean` junto con `@Named`: compila, pero falla en ejecución.
- Los beans con proxy necesitan constructor sin argumentos no privado y no pueden ser `final`.
- `@Inject` en validadores solo funciona con `@FacesValidator(managed = true)`. Hoy no se necesita.

**Criterio de término:** `mvn clean verify` sin errores, despliegue en GlassFish 7.1.1 con JDK 17 y matriz completa sin diferencias frente al original. **Detente aquí y espera mi aprobación.** Yo pongo la etiqueta `v2.0-jakarta`.

## Fase 2b: Correcciones (después de `v2.0-jakarta`)

Una tarea y un commit `fix(...)` por cada una. Preséntame la lista y espera mi elección antes de empezar:

- **2b.1** `PreparedStatement` en `Articulo` (listar, buscar, alta, cambio, baja). Es obligatoria: la fase 3 depende de esto.
- **2b.2** `PreparedStatement` en `Usuario` (login).
- **2b.8** Cierre determinista de conexiones (`AutoCloseable` o `try-with-resources`) y eliminación de `finalize()` en `AccesoDatos`. Es obligatoria y va junto con el `PreparedStatement`: se hace después de 2b.1 y 2b.2. Lleva el número 8 para no cambiar los de 2b.3 a 2b.7, que cita el diagnóstico.
- **2b.3** `EdicionArticulo.almacena()` verifica el rol de administrador.
- **2b.4** Patrón `YYYY` a `yyyy` en `articuloEdicion.xhtml` y suma de un día en el cambio.
- **2b.5** `oEdicion` conserva el artículo anterior.
- **2b.6** Existencia 0 y condiciones mal escritas en `Articulo`.
- **2b.7** Script: cliente `opp` sin fila en `usuario`, índices.

Documenta cada una en el changelog con la sección "Corregido".

## Fase 3: Filtrado y paginación en las listas principales

Dime que cree la rama `feature/filtrado-paginacion` a partir de `develop` y que la una de vuelta a `develop` al terminar. Antes de programar, preséntame el diseño (campos de filtro, consultas y archivos afectados) y la lista de tareas, cada una con su commit.

- Lista principal: el catálogo (`ConsultaArticulos` y `consultarCatalogo.xhtml`) y la lista de administración si existe.
- Filtra por campos reales de `articulo` (revisa `creacion.sql`).
- El filtro y la paginación se hacen **en la base de datos**, con consultas parametrizadas (`LIMIT` y `OFFSET`), no cargando todo en memoria.
- Orden estable, total de resultados, tamaño de página configurable y mensaje cuando no hay resultados.
- Cambiar el filtro regresa a la primera página. Una página fuera de rango no produce error.
- El catálogo sigue mostrando solo `bajalogica=0`.
- Los permisos no cambian: catálogo público, edición solo para el administrador.
- Reutiliza la plantilla, los estilos, las capas y los nombres del proyecto.
- Pruebas: sin filtro, con filtro, combinación, sin resultados, primera y última página, y caracteres especiales (`%`, `_`, `'`, acentos).

**Detente aquí y espera mi aprobación.** Yo pongo la etiqueta `v2.1`.

## Fase 4: Documentación

Cada documento es una tarea con su commit `docs: ...`.

- `README.md`: descripción, requisitos con versiones (JDK 17, Maven, PostgreSQL, GlassFish 7.1.1), creación de la base `tiendasw` con la codificación correcta, compilación, despliegue, pruebas, credenciales **de prueba** (`admin` y `opp026` del script) y solución de problemas. Sigue tus propias instrucciones desde cero para comprobar que funcionan.
- `CHANGELOG.md`: por versión (`v1.0`, `v2.0`, `v2.1`), agrupado en Agregado, Cambiado, Eliminado y Corregido.
- `docs/resumen-presentacion.md`: problema, diagnóstico, decisiones, antes y después con fragmentos reales de código, verificación, funcionalidad nueva, dificultades y lecciones. Servirá de base para las diapositivas.

## Entregables

- [ ] `docs/01-diagnostico.pdf`
- [ ] Repositorio con commits incrementales y etiquetas
- [ ] Pruebas unitarias y de integración
- [ ] `docs/02-verificacion.md` y `docs/decisiones.md`
- [ ] `README.md` y `CHANGELOG.md`
- [ ] Presentación
