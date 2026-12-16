package modelo.validadores;

import static org.junit.jupiter.api.Assertions.assertDoesNotThrow;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;

import jakarta.faces.application.FacesMessage;
import jakarta.faces.validator.FacesValidator;
import jakarta.faces.validator.ValidatorException;
import java.util.Calendar;
import java.util.Date;
import java.util.GregorianCalendar;
import org.junit.jupiter.api.Test;

/**
 * Comportamiento ACTUAL de ValidarFechaSalida, documentado tal cual aunque sea incorrecto.
 * No se corrige en la fase 2.
 *
 * Solo lo usa el campo txtFecha del formulario de cambio (ope 'modificar',
 * articuloEdicion.xhtml:50-53), cuyo f:convertDateTime usa el patrón "yyy-MM-dd". El alta y la
 * baja (líneas 148 y 100), donde está el patrón "YYYY" del hallazgo F1, no tienen validador.
 *
 * El validador recibe la fecha ya convertida, la vuelve a formatear con "yyyy-MM-dd" y comprueba
 * que el texto tenga la forma 4-2-2 dígitos. Como el formato lo produce el propio validador, en
 * la práctica acepta cualquier fecha: solo rechaza años de 5 o más dígitos (10000 en adelante).
 * No comprueba que la fecha sea razonable (año 1012, por ejemplo).
 *
 * Las fechas se construyen con la zona horaria por omisión, la misma que usa el validador
 * al formatear, así que la prueba no depende de la zona de la máquina.
 */
class ValidarFechaSalidaTest {

    private final ValidarFechaSalida validador = new ValidarFechaSalida();

    private static Date fecha(int anio, int mes, int dia) {
        Calendar c = new GregorianCalendar(anio, mes - 1, dia);
        return c.getTime();
    }

    @Test
    void elIdentificadorCoincideConElDeLaVista() {
        assertEquals("modelo.ValidarFechaSalida",
                ValidarFechaSalida.class.getAnnotation(FacesValidator.class).value());
    }

    @Test
    void aceptaUnaFechaNormal() {
        assertDoesNotThrow(() -> validador.validate(null, null, fecha(2012, 5, 20)));
    }

    @Test
    void aceptaFechasAbsurdasPorqueSoloMiraElFormato() {
        // SW00003 de llenado.sql tiene fechasalida 1012-03-24.
        assertDoesNotThrow(() -> validador.validate(null, null, fecha(1012, 3, 24)));
        assertDoesNotThrow(() -> validador.validate(null, null, fecha(1, 1, 1)));
        assertDoesNotThrow(() -> validador.validate(null, null, fecha(9999, 12, 31)));
    }

    @Test
    void soloRechazaAniosDeCincoDigitos() {
        ValidatorException e = assertThrows(ValidatorException.class,
                () -> validador.validate(null, null, fecha(10000, 1, 1)));
        FacesMessage msj = e.getFacesMessage();
        assertEquals("fecha incorrecta", msj.getSummary());
        assertEquals("La fecha no es correcta", msj.getDetail());
        assertSame(FacesMessage.SEVERITY_ERROR, msj.getSeverity());
    }

    @Test
    void conNullLanzaNullPointerException() {
        // Desde la vista no ocurre: txtFecha tiene required="true".
        assertThrows(NullPointerException.class, () -> validador.validate(null, null, null));
    }

    @Test
    void conUnValorQueNoEsFechaLanzaClassCastException() {
        // Desde la vista no ocurre: f:convertDateTime entrega un Date o falla antes de validar.
        assertThrows(ClassCastException.class, () -> validador.validate(null, null, "2012-05-20"));
    }
}
