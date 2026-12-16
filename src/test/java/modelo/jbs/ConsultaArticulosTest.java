package modelo.jbs;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import modelo.Articulo;
import org.junit.jupiter.api.Test;

/** Reglas del filtro y la paginación del catálogo, sin base de datos (fase 3). */
class ConsultaArticulosTest {

    /** Articulo simulado: total fijo, registra las llamadas y devuelve artículos numerados. */
    static class ArticuloSimulado extends Articulo {
        final int total;
        final boolean falla;
        final List<String> llamadas = new ArrayList<>();

        ArticuloSimulado(int total, boolean falla) {
            this.total = total;
            this.falla = falla;
        }

        @Override
        public int contarFiltrados(String nombre, String marca, String tipo) throws Exception {
            llamadas.add("contar " + nombre + "|" + marca + "|" + tipo);
            if (falla) {
                throw new Exception("base caída (simulada)");
            }
            return total;
        }

        @Override
        public Articulo[] buscarPagina(String nombre, String marca, String tipo, int desplazamiento, int limite) {
            llamadas.add("pagina " + desplazamiento + "+" + limite);
            int n = Math.max(0, Math.min(limite, total - desplazamiento));
            Articulo[] r = new Articulo[n];
            for (int i = 0; i < n; i++) {
                r[i] = new Articulo();
                r[i].setClave("A" + (desplazamiento + i + 1));
            }
            return r;
        }
    }

    private static ConsultaArticulos consulta(ArticuloSimulado simulado, String... claveValor) {
        Map<String, String> p = new HashMap<>();
        for (int i = 0; i < claveValor.length; i += 2) {
            p.put(claveValor[i], claveValor[i + 1]);
        }
        ConsultaArticulos c = new ConsultaArticulos() {
            @Override
            Articulo nuevoArticulo() {
                return simulado;
            }
        };
        c.cargar(p);
        return c;
    }

    private static String[] claves(Articulo[] a) {
        String[] r = new String[a.length];
        for (int i = 0; i < a.length; i++) {
            r[i] = a[i].getClave();
        }
        return r;
    }

    @Test
    void sinParametrosEsLaPrimeraPaginaSinFiltroConElTamanoPorOmision() {
        ArticuloSimulado s = new ArticuloSimulado(4, false);
        ConsultaArticulos c = consulta(s);
        assertEquals(5, c.getTamano());
        assertArrayEquals(new String[] {"A1", "A2", "A3", "A4"}, claves(c.getLista()));
        assertEquals(List.of("contar ||", "pagina 0+5"), s.llamadas);
        assertEquals(1, c.getPagina());
        assertEquals(1, c.getTotalPaginas());
        assertFalse(c.isHayAnterior());
        assertFalse(c.isHaySiguiente());
        assertFalse(c.isSinResultados());
    }

    @Test
    void pasaElFiltroALaConsultaYCalculaElDesplazamiento() {
        ArticuloSimulado s = new ArticuloSimulado(5, false);
        ConsultaArticulos c = consulta(s, "nombre", "win", "marca", "micro", "tipo", "ofi", "tam", "2", "pagina", "2");
        assertArrayEquals(new String[] {"A3", "A4"}, claves(c.getLista()));
        assertEquals(List.of("contar win|micro|ofi", "pagina 2+2"), s.llamadas);
        assertEquals("win", c.getFiltroNombre());
        assertEquals(3, c.getTotalPaginas());
        assertTrue(c.isHayAnterior());
        assertTrue(c.isHaySiguiente());
    }

    @Test
    void laUltimaPaginaPuedeEstarIncompleta() {
        ConsultaArticulos c = consulta(new ArticuloSimulado(5, false), "tam", "2", "pagina", "3");
        assertArrayEquals(new String[] {"A5"}, claves(c.getLista()));
        assertTrue(c.isHayAnterior());
        assertFalse(c.isHaySiguiente());
    }

    @Test
    void unaPaginaFueraDeRangoSeAjustaSinError() {
        assertEquals(3, consulta(new ArticuloSimulado(5, false), "tam", "2", "pagina", "99").getPagina());
        assertEquals(1, consulta(new ArticuloSimulado(5, false), "tam", "2", "pagina", "0").getPagina());
        assertEquals(1, consulta(new ArticuloSimulado(5, false), "tam", "2", "pagina", "-4").getPagina());
        assertEquals(1, consulta(new ArticuloSimulado(5, false), "tam", "2", "pagina", "abc").getPagina());
    }

    @Test
    void unTamanoNoPermitidoUsaElDePorOmision() {
        assertEquals(10, consulta(new ArticuloSimulado(5, false), "tam", "10").getTamano());
        assertEquals(5, consulta(new ArticuloSimulado(5, false), "tam", "3").getTamano());
        assertEquals(5, consulta(new ArticuloSimulado(5, false), "tam", "x").getTamano());
    }

    @Test
    void sinResultadosHayUnaSolaPaginaYSeAvisa() {
        ConsultaArticulos c = consulta(new ArticuloSimulado(0, false), "nombre", "zzz", "pagina", "4");
        assertEquals(0, c.getLista().length);
        assertEquals(1, c.getPagina());
        assertEquals(1, c.getTotalPaginas());
        assertTrue(c.isSinResultados());
        assertFalse(c.isHaySiguiente());
    }

    @Test
    void conLaBaseCaidaLaListaEsNullYNoSeMuestraElAviso() {
        ArticuloSimulado s = new ArticuloSimulado(4, true);
        ConsultaArticulos c = consulta(s);
        assertNull(c.getLista());
        assertFalse(c.isConsultaCorrecta());
        assertFalse(c.isSinResultados());
        assertFalse(c.isHaySiguiente());
    }

    @Test
    void consultaUnaSolaVezPorPeticion() {
        ArticuloSimulado s = new ArticuloSimulado(4, false);
        ConsultaArticulos c = consulta(s);
        c.getLista();
        c.getTotal();
        c.getLista();
        assertEquals(2, s.llamadas.size());
    }
}
