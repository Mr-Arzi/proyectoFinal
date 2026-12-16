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
