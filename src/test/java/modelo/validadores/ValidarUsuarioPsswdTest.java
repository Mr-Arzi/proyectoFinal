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
 * Comportamiento actual de ValidarUsuarioPsswd (campo txtPwd de login.xhtml):
 * acepta de 6 a 12 letras ASCII o dígitos y rechaza todo lo demás.
 * El validador no usa el FacesContext ni el componente, por eso se pasan como null.
 */
class ValidarUsuarioPsswdTest {

    private final ValidarUsuarioPsswd validador = new ValidarUsuarioPsswd();

    @Test
    void elIdentificadorCoincideConElDeLaVista() {
        assertEquals("modelo.ValidarUsuarioPsswd",
                ValidarUsuarioPsswd.class.getAnnotation(FacesValidator.class).value());
    }

    @ParameterizedTest
    @ValueSource(strings = {"123456", "abcdef", "abcDEF123", "123456789012"})
    void aceptaDeSeisADoceLetrasODigitos(String psswd) {
        assertDoesNotThrow(() -> validador.validate(null, null, psswd));
    }

    @ParameterizedTest
    @ValueSource(strings = {"", "12345", "1234567890123", "12345 6", "contraseña", "pass-word",
            "123456'", "clave%_"})
    void rechazaLongitudFueraDeRangoYCaracteresNoAlfanumericos(String psswd) {
        ValidatorException e = assertThrows(ValidatorException.class,
                () -> validador.validate(null, null, psswd));
        FacesMessage msj = e.getFacesMessage();
        assertEquals("contraseña incorrecta", msj.getSummary());
        assertEquals("Formato de contraseña incorrecto y sólo se permiten números y letras", msj.getDetail());
        assertSame(FacesMessage.SEVERITY_ERROR, msj.getSeverity());
    }

    @Test
    void conNullLanzaNullPointerException() {
        // Comportamiento actual. Desde la vista no ocurre: txtPwd tiene required="true".
        assertThrows(NullPointerException.class, () -> validador.validate(null, null, null));
    }
}
