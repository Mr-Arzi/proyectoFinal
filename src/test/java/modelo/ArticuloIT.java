package modelo;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import java.sql.SQLException;
import java.util.Arrays;
import java.util.Date;
import java.util.GregorianCalendar;
import java.util.List;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

/**
 * Integración de Articulo (listar, buscar, alta, cambio y baja): comportamiento ACTUAL,
 * incluidos los errores del original que no se corrigen (S1 en el alta, F2 día sumado,
 * F4 existencia 0, F5 condiciones mal escritas). Listar y buscar usan PreparedStatement
 * desde la 2b.1.
 * Requiere Docker; sin Docker las pruebas se omiten.
 */
class ArticuloIT {

    private static final String[] CLAVES_SCRIPT = {"SW00001", "SW00002", "SW00003", "SW00004"};

    @BeforeAll
    static void base() throws Exception {
        assumeTrue(BaseDatosPrueba.hayDocker(), "Docker no disponible: se omiten las pruebas de integración");
        BaseDatosPrueba.iniciar();
    }

    @BeforeEach
    void datos() throws Exception {
        BaseDatosPrueba.recargar();
    }

    private static Date fecha(int anio, int mes, int dia) {
        return new GregorianCalendar(anio, mes - 1, dia).getTime();
    }

    private static String[] clavesDelCatalogo() throws Exception {
        return Arrays.stream(new Articulo().buscarTodos()).map(Articulo::getClave).sorted().toArray(String[]::new);
    }

    private static Articulo buscado(String clave) throws Exception {
        Articulo a = new Articulo();
        a.setClave(clave);
        assertTrue(a.buscar(), "existe " + clave);
        return a;
    }

    private static Articulo nuevo(String clave) {
        Articulo a = new Articulo();
        a.setClave(clave);
        a.setNombre("Edición de prueba ñ");
        a.setMarca("Marca");
        a.setFechaSalida(fecha(2012, 5, 20));
        a.setTipo("Educativo");
        a.setPrecio(99.5f);
        a.setExistencia(3);
        a.setRequisitosHW("HW");
        a.setRequisitosSW("SW");
        a.setDescripcion("Descripción con acentos: áéíóú");
        a.setImagen("");
        return a;
    }

    private static List<String> filaEnBase(String clave) throws Exception {
        return BaseDatosPrueba.consultar("select concat_ws('|', nombre, fechasalida, tipo, precio, existencia,"
                + " descripcion, imagen, bajalogica) from articulo where clave = '" + clave + "'");
    }

    // ---- listar y buscar ----

    @Test
    void buscarTodosDevuelveLosCuatroArticulosDelScriptConSusDatos() throws Exception {
        Articulo[] todos = new Articulo().buscarTodos();
        assertArrayEquals(new String[] {"SW00001", "SW00002", "SW00003", "SW00004"}, clavesDelCatalogo());
        Articulo a = Arrays.stream(todos).filter(x -> x.getClave().equals("SW00001")).findFirst().orElseThrow();
        assertEquals("Office 2010", a.getNombre());
        assertEquals("Microsoft", a.getMarca());
        assertEquals("Ofimática", a.getTipo());
        assertEquals("2015-03-15", a.getFechaSalida().toString());
        assertEquals(3000.0f, a.getPrecio());
        assertEquals(4, a.getExistencia());
        assertEquals("SW00001", a.getImagen());
        assertEquals(0, a.getBajaLogica());
    }

    @Test
    void buscarCargaElArticuloIncluidaLaFechaDelAnio1012() throws Exception {
        Articulo a = buscado("SW00003");
        assertEquals("AutoCAD", a.getNombre());
        assertEquals("1012-03-24", a.getFechaSalida().toString());
        assertEquals(0, a.getExistencia());
    }

    @Test
    void buscarDevuelveFalseSiNoExisteOEstaDadoDeBaja() throws Exception {
        Articulo a = new Articulo();
        a.setClave("NOEXIST");
        assertFalse(a.buscar());
        BaseDatosPrueba.ejecutar("update articulo set bajalogica = 1 where clave = 'SW00004'");
        Articulo b = new Articulo();
        b.setClave("SW00004");
        assertFalse(b.buscar());
    }

    @Test
    void buscarSinClaveLanzaExcepcion() {
        Exception e = assertThrows(Exception.class, () -> new Articulo().buscar());
        assertEquals("Articulo.buscar: error de programación, falta indicar clave", e.getMessage());
    }

    @Test
    void buscarConApostrofoNoRompeLaConsulta() throws Exception {
        // 2b.1: la clave va como parámetro. Antes, "SW'01" daba SQLState 42601 (S1).
        Articulo a = new Articulo();
        a.setClave("SW'01");
        assertFalse(a.buscar());
    }

    @Test
    void buscarNoPermiteInyeccionSql() throws Exception {
        // Con SQL concatenado, esta clave devolvía SW00001 (una sola fila, así que buscar() la aceptaba).
        Articulo a = new Articulo();
        a.setClave("x' or clave='SW00001");
        assertFalse(a.buscar());
    }

    @Test
    void buscarEncuentraUnaClaveConApostrofo() throws Exception {
        BaseDatosPrueba.ejecutar("insert into articulo select 'SW''0001', nombre, marca, fechasalida, tipo, precio,"
                + " existencia, requisitoshw, requisitossw, descripcion, imagen, bajalogica from articulo"
                + " where clave = 'SW00001'");
        Articulo a = buscado("SW'0001");
        assertEquals("Office 2010", a.getNombre());
        assertEquals(5, new Articulo().buscarTodos().length);
    }

    // ---- alta ----

    @Test
    void insertarGuardaElArticuloConAcentosYUsaLaClaveComoImagen() throws Exception {
        assertEquals(1, nuevo("PR00001").insertar());
        assertEquals(List.of("Edición de prueba ñ|2012-05-20|Educativo|99.5|3|Descripción con acentos: áéíóú|PR00001|0"),
                filaEnBase("PR00001"));
        assertEquals(5, new Articulo().buscarTodos().length);
    }

    @Test
    void insertarAceptaExistenciaCeroYNombreVacio() throws Exception {
        // F5: la condición comprueba "clave" donde debería comprobar "nombre".
        Articulo a = nuevo("PR00002");
        a.setExistencia(0);
        a.setNombre("");
        assertEquals(1, a.insertar());
        assertEquals("|2012-05-20", filaEnBase("PR00002").get(0).substring(0, 11));
    }

    @Test
    void insertarConPrecioCeroLanzaExcepcion() {
        Articulo a = nuevo("PR00003");
        a.setPrecio(0);
        Exception e = assertThrows(Exception.class, a::insertar);
        assertEquals("Articulo.insertar: error de programación, faltan datos", e.getMessage());
    }

    @Test
    void insertarConClaveRepetidaLanzaSqlException() {
        SQLException e = assertThrows(SQLException.class, () -> nuevo("SW00001").insertar());
        assertEquals("23505", e.getSQLState()); // clave primaria duplicada
    }

    @Test
    void insertarConApostrofoRompeElSqlConcatenado() throws Exception {
        // S1: se corrige en la 2b.1.
        Articulo a = nuevo("PR00004");
        a.setNombre("O'Reilly");
        SQLException e = assertThrows(SQLException.class, a::insertar);
        assertEquals("42601", e.getSQLState());
        assertEquals(List.of(), filaEnBase("PR00004"));
    }

    // ---- cambio ----

    @Test
    void modificarGuardaLosCambiosYSumaUnDiaALaFecha() throws Exception {
        // F2: el cambio suma un día a la fecha (el alta no). Se corrige en la 2b.4.
        Articulo a = buscado("SW00001");
        a.setNombre("Office 2010 Pro");
        a.setFechaSalida(fecha(2012, 5, 20));
        assertEquals(1, a.modificar());
        assertEquals(fecha(2012, 5, 21), a.getFechaSalida()); // también cambia el objeto
        assertTrue(filaEnBase("SW00001").get(0).startsWith("Office 2010 Pro|2012-05-21|Ofimática|3000|4|"));
    }

    @Test
    void modificarRechazaExistenciaCero() throws Exception {
        // F4: un artículo con existencia 0 no se puede modificar. Se corrige en la 2b.6.
        Articulo a = buscado("SW00003");
        Exception e = assertThrows(Exception.class, a::modificar);
        assertEquals("Articulo.insertar: error de programación, faltan datos", e.getMessage());
    }

    @Test
    void modificarAceptaBajaLogicaFueraDeRango() throws Exception {
        // F5: la condición de rango usa && y nunca se cumple. Se corrige en la 2b.6.
        Articulo a = buscado("SW00002");
        a.setBajaLogica(2);
        assertEquals(1, a.modificar());
        assertEquals(List.of("2"), BaseDatosPrueba.consultar("select bajalogica from articulo where clave = 'SW00002'"));
        assertArrayEquals(new String[] {"SW00001", "SW00003", "SW00004"}, clavesDelCatalogo());
    }

    // ---- baja ----

    @Test
    void eliminarHaceBajaLogicaYElArticuloDesapareceDelCatalogo() throws Exception {
        Articulo a = new Articulo();
        a.setClave("SW00002");
        assertEquals(1, a.eliminar());
        assertEquals(List.of("1"), BaseDatosPrueba.consultar("select bajalogica from articulo where clave = 'SW00002'"));
        assertArrayEquals(new String[] {"SW00001", "SW00003", "SW00004"}, clavesDelCatalogo());
        Articulo b = new Articulo();
        b.setClave("SW00002");
        assertFalse(b.buscar());
    }

    @Test
    void eliminarUnaClaveInexistenteNoAfectaFilas() throws Exception {
        Articulo a = new Articulo();
        a.setClave("NOEXIST");
        assertEquals(0, a.eliminar());
    }

    // ---- filtro y paginación del catálogo (fase 3) ----

    private static String[] claves(Articulo[] arts) {
        return Arrays.stream(arts).map(Articulo::getClave).toArray(String[]::new);
    }

    /** Copia SW00001 con otra clave y otro nombre, para probar caracteres especiales. */
    private static void copiaConNombre(String clave, String nombre) throws Exception {
        BaseDatosPrueba.ejecutar("insert into articulo select '" + clave + "', '" + nombre.replace("'", "''")
                + "', marca, fechasalida, tipo, precio, existencia, requisitoshw, requisitossw, descripcion, imagen,"
                + " bajalogica from articulo where clave = 'SW00001'");
    }

    @Test
    void sinFiltroCuentaYOrdenaPorClave() throws Exception {
        Articulo a = new Articulo();
        assertEquals(4, a.contarFiltrados("", "", ""));
        assertEquals(4, a.contarFiltrados(null, null, null));
        assertArrayEquals(CLAVES_SCRIPT, claves(a.buscarPagina("", "", "", 0, 10)));
    }

    @Test
    void filtraPorNombreSinDistinguirMayusculasNiEspaciosAlrededor() throws Exception {
        Articulo a = new Articulo();
        assertEquals(1, a.contarFiltrados("office", "", ""));
        assertArrayEquals(new String[] {"SW00001"}, claves(a.buscarPagina("  OFFICE ", "", "", 0, 10)));
    }

    @Test
    void filtraPorMarcaYPorCategoria() throws Exception {
        Articulo a = new Articulo();
        assertArrayEquals(new String[] {"SW00001", "SW00002"}, claves(a.buscarPagina("", "micro", "", 0, 10)));
        assertArrayEquals(new String[] {"SW00003"}, claves(a.buscarPagina("", "", "desarrollo", 0, 10)));
    }

    @Test
    void combinaLosFiltrosConAnd() throws Exception {
        Articulo a = new Articulo();
        assertArrayEquals(new String[] {"SW00002"}, claves(a.buscarPagina("windows", "microsoft", "", 0, 10)));
        assertEquals(0, a.contarFiltrados("windows", "microsoft", "ofim"));
    }

    @Test
    void sinResultadosDevuelveCeroYUnArregloVacio() throws Exception {
        Articulo a = new Articulo();
        assertEquals(0, a.contarFiltrados("zzz", "", ""));
        assertEquals(0, a.buscarPagina("zzz", "", "", 0, 10).length);
    }

    @Test
    void paginaConLimitYOffset() throws Exception {
        Articulo a = new Articulo();
        assertArrayEquals(new String[] {"SW00001", "SW00002"}, claves(a.buscarPagina("", "", "", 0, 2)));
        assertArrayEquals(new String[] {"SW00003", "SW00004"}, claves(a.buscarPagina("", "", "", 2, 2)));
        assertArrayEquals(new String[] {"SW00004"}, claves(a.buscarPagina("", "", "", 3, 2)));
        assertEquals(0, a.buscarPagina("", "", "", 4, 2).length); // fuera de rango: vacío, sin error
    }

    @Test
    void soloCuentaYMuestraArticulosActivos() throws Exception {
        BaseDatosPrueba.ejecutar("update articulo set bajalogica = 1 where clave = 'SW00002'");
        Articulo a = new Articulo();
        assertEquals(3, a.contarFiltrados("", "", ""));
        assertEquals(0, a.contarFiltrados("windows", "", ""));
        assertArrayEquals(new String[] {"SW00001", "SW00003", "SW00004"}, claves(a.buscarPagina("", "", "", 0, 10)));
    }

    @Test
    void buscaPorcentajeYGuionBajoComoCaracteres() throws Exception {
        copiaConNombre("PR00001", "Rebaja 50% off");
        copiaConNombre("PR00002", "Plan a_b");
        Articulo a = new Articulo();
        // Sin escape, "%" y "_" coincidirían con todos los artículos.
        assertArrayEquals(new String[] {"PR00001"}, claves(a.buscarPagina("%", "", "", 0, 10)));
        assertArrayEquals(new String[] {"PR00002"}, claves(a.buscarPagina("_", "", "", 0, 10)));
        assertEquals(0, a.contarFiltrados("\\", "", ""));
    }

    @Test
    void buscaApostrofoYTextoConAcentos() throws Exception {
        copiaConNombre("PR00003", "Manual O'Reilly");
        Articulo a = new Articulo();
        assertArrayEquals(new String[] {"PR00003"}, claves(a.buscarPagina("o'reilly", "", "", 0, 10)));
        assertEquals(0, a.contarFiltrados("x' or '1'='1", "", ""));
        // PR00003 es copia de SW00001: también es de la categoría "Ofimática".
        assertArrayEquals(new String[] {"PR00003", "SW00001"}, claves(a.buscarPagina("", "", "ofimática", 0, 10)));
    }

    @Test
    void lasMayusculasAcentuadasNoSeIgualan() throws Exception {
        // Limitación conocida: base LATIN1 con LC_CTYPE 'C' (docs/03). ILIKE solo iguala
        // mayúsculas y minúsculas ASCII, así que "Á" no coincide con "á".
        Articulo a = new Articulo();
        assertEquals(1, a.contarFiltrados("", "", "OFIMáTICA"));
        assertEquals(0, a.contarFiltrados("", "", "OFIMÁTICA"));
    }
}
