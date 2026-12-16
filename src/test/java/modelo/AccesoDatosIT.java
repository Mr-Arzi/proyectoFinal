package modelo;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import java.sql.SQLException;
import java.util.List;
import java.util.Vector;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

/**
 * Integración de AccesoDatos con PostgreSQL 16 y el driver 42.7.15: comportamiento actual.
 * Requiere Docker; sin Docker las pruebas se omiten.
 */
class AccesoDatosIT {

    @BeforeAll
    static void base() throws Exception {
        assumeTrue(BaseDatosPrueba.hayDocker(), "Docker no disponible: se omiten las pruebas de integración");
        BaseDatosPrueba.iniciar();
    }

    @BeforeEach
    void datos() throws Exception {
        BaseDatosPrueba.recargar();
    }

    /** Fila única de una consulta hecha por AccesoDatos, como la usa el modelo. */
    private static Vector<?> fila(String sql) throws Exception {
        Vector<?> filas = consulta(sql);
        assertEquals(1, filas.size(), "filas devueltas");
        return (Vector<?>) filas.get(0);
    }

    private static Vector<?> consulta(String sql) throws Exception {
        AccesoDatos ad = new AccesoDatos();
        ad.conectar();
        try {
            return ad.ejecutarConsulta(sql);
        } finally {
            ad.desconectar();
        }
    }

    @Test
    void laUrlFijaSeAbreContraLaBaseDePruebasEnLatin1() throws Exception {
        int antes = BaseDatosPrueba.CONEXIONES_REDIRIGIDAS.get();
        assertEquals("tiendasw", fila("select current_database()").get(0));
        assertEquals("LATIN1", fila("select current_setting('server_encoding')").get(0));
        assertTrue(BaseDatosPrueba.CONEXIONES_REDIRIGIDAS.get() > antes, "la conexión pasó por la redirección");
    }

    @Test
    void convierteCadaTipoDeColumnaALaClaseQueEsperaElModelo() throws Exception {
        Vector<?> f = fila("select clave, fechasalida, precio, existencia, bajalogica, descripcion"
                + " from articulo where clave = 'SW00001'");
        assertInstanceOf(String.class, f.get(0));          // varchar
        assertInstanceOf(java.sql.Date.class, f.get(1));   // date
        assertInstanceOf(Float.class, f.get(2));           // float4 (REAL)
        assertInstanceOf(Long.class, f.get(3));            // int4 (INTEGER)
        assertInstanceOf(Integer.class, f.get(4));         // int2 (SMALLINT)
        assertInstanceOf(String.class, f.get(5));          // text (el driver lo informa como VARCHAR)
        assertEquals("2015-03-15", f.get(1).toString());
        assertEquals(3000.0f, f.get(2));
        assertEquals(4L, f.get(3));
        assertEquals(0, f.get(4));
    }

    @Test
    void laConsultaPreparadaDevuelveLoMismoQueLaConcatenada() throws Exception {
        String columnas = "select clave, nombre, fechasalida, tipo, precio, existencia, bajalogica, requisitoshw"
                + " from articulo where clave = ";
        Vector<?> concatenada = fila(columnas + "'SW00001'");
        AccesoDatos ad = new AccesoDatos();
        ad.conectar();
        Vector<?> preparada;
        try {
            Vector<?> filas = ad.ejecutarConsultaPreparada(columnas + "?", "SW00001");
            assertEquals(1, filas.size());
            preparada = (Vector<?>) filas.get(0);
            assertEquals(0, ad.ejecutarConsultaPreparada(columnas + "?", "x' or '1'='1").size());
        } finally {
            ad.desconectar();
        }
        assertEquals(concatenada, preparada);
        for (int i = 0; i < concatenada.size(); i++) {
            assertEquals(concatenada.get(i).getClass(), preparada.get(i).getClass(), "columna " + i);
        }
    }

    @Test
    void conservaAcentosYLosSaltosDeLineaCrlfDelScript() throws Exception {
        Vector<?> f = fila("select tipo, requisitoshw from articulo where clave = 'SW00001'");
        assertEquals("Ofimática", f.get(0));
        assertTrue(((String) f.get(1)).startsWith("Procesador: 500 MHz\r\nRAM: 256 MB\r\n"), "requisitosHW con CRLF");
    }

    @Test
    void cambiaLasComillasDoblesPorQuotYElNullDeTextoPorCadenaVacia() throws Exception {
        BaseDatosPrueba.ejecutar("update articulo set nombre = 'Office \"2010\"' where clave = 'SW00001'");
        assertEquals("Office &quot;2010&quot;", fila("select nombre from articulo where clave = 'SW00001'").get(0));
        assertEquals("", fila("select cast(null as varchar)").get(0));
    }

    @Test
    void ejecutarComandoSumaLasFilasAfectadas() throws Exception {
        Vector<String> sentencias = new Vector<>();
        sentencias.add("update articulo set existencia = 5 where clave = 'SW00001'");
        sentencias.add("update articulo set existencia = 6 where clave in ('SW00002', 'SW00003')");
        AccesoDatos ad = new AccesoDatos();
        ad.conectar();
        try {
            assertEquals(3, ad.ejecutarComando(sentencias));
        } finally {
            ad.desconectar();
        }
    }

    @Test
    void ejecutarComandoDeshaceTodoSiUnaSentenciaFalla() throws Exception {
        Vector<String> sentencias = new Vector<>();
        sentencias.add("update articulo set existencia = 99 where clave = 'SW00001'");
        sentencias.add("insert into articulo(clave) values ('X')"); // viola NOT NULL
        AccesoDatos ad = new AccesoDatos();
        ad.conectar();
        try {
            assertThrows(SQLException.class, () -> ad.ejecutarComando(sentencias));
        } finally {
            ad.desconectar();
        }
        assertEquals(List.of("4"), BaseDatosPrueba.consultar("select existencia from articulo where clave = 'SW00001'"));
    }
}
