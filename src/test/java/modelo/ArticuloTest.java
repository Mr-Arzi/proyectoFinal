package modelo;

import static org.junit.jupiter.api.Assertions.assertEquals;

import org.junit.jupiter.api.Test;

/** Patrón "contiene" del filtro del catálogo (fase 3): sin base de datos. */
class ArticuloTest {

    @Test
    void envuelveElTextoEnComodines() {
        assertEquals("%office%", Articulo.patronContiene("office"));
    }

    @Test
    void escapaLosComodinesYLaBarraParaBuscarlosTalCual() {
        assertEquals("%50\\% off%", Articulo.patronContiene("50% off"));
        assertEquals("%a\\_b%", Articulo.patronContiene("a_b"));
        assertEquals("%c:\\\\x%", Articulo.patronContiene("c:\\x"));
    }

    @Test
    void dejaElApostrofoYLosAcentosSinTocar() {
        // El apóstrofo no necesita escape: el patrón viaja como parámetro.
        assertEquals("%O'Reilly%", Articulo.patronContiene("O'Reilly"));
        assertEquals("%Ofimática%", Articulo.patronContiene("Ofimática"));
    }
}
