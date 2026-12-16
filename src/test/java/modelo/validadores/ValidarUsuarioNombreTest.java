package modelo.validadores;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;

import jakarta.faces.application.FacesMessage;
import jakarta.faces.validator.FacesValidator;
import jakarta.faces.validator.ValidatorException;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

/**
 * Comportamiento actual de ValidarUsuarioNombre (campo txtCve de login.xhtml):
 * acepta de 3 a 20 letras ASCII o dígitos y rechaza todo lo demás.
 * El validador no usa el FacesContext ni el componente, por eso se pasan como null.
 */
class ValidarUsuarioNombreTest {

    private final ValidarUsuarioNombre validador = new ValidarUsuarioNombre();

    @Test
    void elIdentificadorCoincideConElDeLaVista() {
        assertEquals("modelo.ValidarUsuarioNombre",
                ValidarUsuarioNombre.class.getAnnotation(FacesValidator.class).value());
    }

    @ParameterizedTest
    @ValueSource(strings = {"admin", "opp026", "abc", "Abc123", "12345678901234567890"})
    void aceptaDeTresAVeinteLetrasODigitos(String nombre) {
        assertDoesNotThrow(() -> validador.validate(null, null, nombre));
    }

    @ParameterizedTest
    @ValueSource(strings = {"", "ab", "123456789012345678901", "jose perez", "josé", "ñandu",
            "a_b", "admin'--", "admin;", "%", "<b>"})
    void rechazaLongitudFueraDeRangoYCaracteresNoAlfanumericos(String nombre) {
        ValidatorException e = assertThrows(ValidatorException.class,
                () -> validador.validate(null, null, nombre));
        FacesMessage msj = e.getFacesMessage();
        assertEquals("nombre incorrecto", msj.getSummary());
        assertEquals("Formato de nombre incorrecto y sólo se permiten números y letras", msj.getDetail());
        assertSame(FacesMessage.SEVERITY_ERROR, msj.getSeverity());
    }

    @Test
    void conNullLanzaNullPointerException() {
        // Comportamiento actual. Desde la vista no ocurre: txtCve tiene required="true",
        // así que un campo vacío se rechaza antes de llegar al validador.
        assertThrows(NullPointerException.class, () -> validador.validate(null, null, null));
    }
}
