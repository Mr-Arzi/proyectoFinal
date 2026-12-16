package modelo;

import java.sql.Connection;
import java.sql.Driver;
import java.sql.DriverManager;
import java.sql.DriverPropertyInfo;
import java.sql.ResultSet;
import java.sql.SQLException;
import java.sql.SQLFeatureNotSupportedException;
import java.sql.Statement;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Properties;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.logging.Logger;
import org.testcontainers.DockerClientFactory;
import org.testcontainers.containers.Container.ExecResult;
import org.testcontainers.postgresql.PostgreSQLContainer;
import org.testcontainers.utility.DockerImageName;
import org.testcontainers.utility.MountableFile;

/**
 * Base de datos de pruebas de integración: PostgreSQL 16 en un contenedor desechable, cargado
 * con los scripts originales de Proyecto/script siguiendo docs/03-base-de-datos.md (base LATIN1 y
 * llenado.sql con PGCLIENTENCODING=LATIN1).
 *
 * AccesoDatos tiene fija la URL jdbc:postgresql://localhost/tiendasw. Para no modificarla, aquí
 * se retira del DriverManager el driver de PostgreSQL y se registra DriverRedireccion, que solo
 * acepta esa URL y la abre contra el contenedor. Solo existe en las pruebas.
 *
 * Se arranca un solo contenedor por ejecución; Testcontainers lo elimina al terminar.
 */
final class BaseDatosPrueba {

    static final String URL_FIJA = "jdbc:postgresql://localhost/tiendasw";
    /** Conexiones que la aplicación abrió con la URL fija (comprueba que la redirección actúa). */
    static final AtomicInteger CONEXIONES_REDIRIGIDAS = new AtomicInteger();

    private static PostgreSQLContainer contenedor;
    private static String urlContenedor;

    private BaseDatosPrueba() {
    }

    static boolean hayDocker() {
        return DockerClientFactory.instance().isDockerAvailable();
    }

    static synchronized void iniciar() throws Exception {
        if (contenedor != null) {
            return;
        }
        PostgreSQLContainer c = new PostgreSQLContainer(DockerImageName.parse("postgres:16"))
                .withCopyFileToContainer(MountableFile.forHostPath("Proyecto/script/creacion.sql"), "/scripts/creacion.sql")
                .withCopyFileToContainer(MountableFile.forHostPath("Proyecto/script/llenado.sql"), "/scripts/llenado.sql");
        c.start();
        contenedor = c;
        // docs/03-base-de-datos.md, apartados 3.1 y 3.2.
        exigir(psql("psql -v ON_ERROR_STOP=1 -U " + c.getUsername() + " -d " + c.getDatabaseName()
                + " -c \"CREATE DATABASE tiendasw ENCODING 'LATIN1' LC_COLLATE 'C' LC_CTYPE 'C' TEMPLATE template0;\""), "crear la base");
        exigir(psql("psql -v ON_ERROR_STOP=1 -U " + c.getUsername() + " -d tiendasw < /scripts/creacion.sql"), "creacion.sql");
        cargarLlenado();
        urlContenedor = "jdbc:postgresql://" + c.getHost() + ":" + c.getMappedPort(5432) + "/tiendasw";
        instalarRedireccion();
    }

    /** Borra todos los datos y vuelve a cargar llenado.sql, para que cada prueba parta del mismo estado. */
    static void recargar() throws Exception {
        exigir(psql("psql -v ON_ERROR_STOP=1 -U " + contenedor.getUsername() + " -d tiendasw -c "
                + "\"DELETE FROM direccion; DELETE FROM venta; DELETE FROM cliente; DELETE FROM articulo; DELETE FROM usuario;\""),
                "vaciar tablas");
        cargarLlenado();
    }

    /** docs/03-base-de-datos.md, apartado 3.3: 6 INSERT y el error esperado del cliente opp. */
    private static void cargarLlenado() throws Exception {
        ExecResult r = psql("PGCLIENTENCODING=LATIN1 PGPASSWORD=usrtiendasw psql -h localhost -U usrtiendasw -d tiendasw < /scripts/llenado.sql");
        long inserts = r.getStdout().lines().filter("INSERT 0 1"::equals).count();
        if (inserts != 6 || !r.getStderr().contains("fkcliente229643")) {
            throw new IllegalStateException("llenado.sql no dio el resultado documentado:\n" + r.getStdout() + r.getStderr());
        }
    }

    private static ExecResult psql(String orden) throws Exception {
        return contenedor.execInContainer("bash", "-c", orden);
    }

    private static void exigir(ExecResult r, String paso) {
        if (r.getExitCode() != 0) {
            throw new IllegalStateException(paso + " falló:\n" + r.getStdout() + r.getStderr());
        }
    }

    /** Ejecuta SQL como superusuario, fuera de la aplicación (preparar o comprobar datos). */
    static void ejecutar(String sql) throws SQLException {
        try (Connection c = conexionDirecta(); Statement s = c.createStatement()) {
            s.execute(sql);
        }
    }

    /** Consulta como superusuario y devuelve la primera columna de cada fila como texto. */
    static List<String> consultar(String sql) throws SQLException {
        List<String> filas = new ArrayList<>();
        try (Connection c = conexionDirecta(); Statement s = c.createStatement(); ResultSet r = s.executeQuery(sql)) {
            while (r.next()) {
                filas.add(r.getString(1));
            }
        }
        return filas;
    }

    private static Connection conexionDirecta() throws SQLException {
        Properties p = new Properties();
        p.setProperty("user", contenedor.getUsername());
        p.setProperty("password", contenedor.getPassword());
        return new org.postgresql.Driver().connect(urlContenedor, p);
    }

    private static void instalarRedireccion() throws Exception {
        Class.forName("org.postgresql.Driver"); // se registra solo al cargar la clase
        for (Driver d : Collections.list(DriverManager.getDrivers())) {
            if (d instanceof org.postgresql.Driver) {
                DriverManager.deregisterDriver(d);
            }
        }
        DriverManager.registerDriver(new DriverRedireccion());
    }

    /** Driver de pruebas: abre la URL fija de AccesoDatos contra el contenedor. */
    private static final class DriverRedireccion implements Driver {
        private final Driver real = new org.postgresql.Driver();

        @Override
        public Connection connect(String url, Properties info) throws SQLException {
            if (!acceptsURL(url)) {
                return null;
            }
            CONEXIONES_REDIRIGIDAS.incrementAndGet();
            return real.connect(urlContenedor, info);
        }

        @Override
        public boolean acceptsURL(String url) {
            return URL_FIJA.equals(url);
        }

        @Override
        public DriverPropertyInfo[] getPropertyInfo(String url, Properties info) throws SQLException {
            return real.getPropertyInfo(urlContenedor, info);
        }

        @Override
        public int getMajorVersion() {
            return real.getMajorVersion();
        }

        @Override
        public int getMinorVersion() {
            return real.getMinorVersion();
        }

        @Override
        public boolean jdbcCompliant() {
            return false;
        }

        @Override
        public Logger getParentLogger() throws SQLFeatureNotSupportedException {
            return real.getParentLogger();
        }
    }
}
