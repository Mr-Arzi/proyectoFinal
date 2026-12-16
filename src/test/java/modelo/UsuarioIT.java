package modelo;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

/**
 * Integración del login: Usuario.buscarCvePwd (administrador, tipo 0) y Cliente.buscarCvePwd
 * (cliente, tipo 1), en el orden en que los llama LoginJB. Comportamiento ACTUAL, incluidos
 * S2 (SQL concatenado, se corrige en la 2b.2) y F8 (opp026 sin fila en cliente, 2b.7).
 * Requiere Docker; sin Docker las pruebas se omiten.
 */
class UsuarioIT {

    @BeforeAll
    static void base() throws Exception {
        assumeTrue(BaseDatosPrueba.hayDocker(), "Docker no disponible: se omiten las pruebas de integración");
        BaseDatosPrueba.iniciar();
    }

    @BeforeEach
    void datos() throws Exception {
        BaseDatosPrueba.recargar();
    }

    private static Usuario usuario(String clave, String psswd) {
        Usuario u = new Usuario();
        u.setClave(clave);
        u.setPsswd(psswd);
        return u;
    }

    private static Cliente cliente(String clave, String psswd) {
        Cliente c = new Cliente();
        c.setClave(clave);
        c.setPsswd(psswd);
        return c;
    }

    @Test
    void elAdministradorEntraConSuContrasena() throws Exception {
        assertTrue(usuario("admin", "123456").buscarCvePwd());
        assertFalse(cliente("admin", "123456").buscarCvePwd()); // no es cliente
    }

    @Test
    void unaContrasenaIncorrectaNoEntra() throws Exception {
        assertFalse(usuario("admin", "654321").buscarCvePwd());
        assertFalse(usuario("nadie", "123456").buscarCvePwd());
    }

    @Test
    void opp026NoPuedeEntrarConLosDatosDelScript() throws Exception {
        // F8: opp026 es tipo 1, pero el cliente se dio de alta como "opp" y su INSERT falló.
        assertFalse(cliente("opp026", "123456").buscarCvePwd());
        assertFalse(usuario("opp026", "123456").buscarCvePwd()); // Usuario exige tipo 0
    }

    @Test
    void unClienteConDatosCoherentesEntraYCargaSusDatos() throws Exception {
        // Datos corregidos solo para esta prueba (la corrección del script es la 2b.7).
        BaseDatosPrueba.ejecutar("insert into usuario(clave, psswd, tipo) values ('opp', '123456', 1);"
                + " insert into cliente(clave, nombreUsuario, apellidoP, apellidoM, telefonoF, telefonoC, correoE)"
                + " values ('opp', 'Oscar', 'p', 'Prieto', '72-8-88-14', '72-5-33-66', 'opp@hotmail.com')");
        Cliente c = cliente("opp", "123456");
        assertTrue(c.buscarCvePwd());
        assertEquals("Oscar", c.getNombreUsuario());
        assertEquals("opp@hotmail.com", c.getCorreoE());
    }

    @Test
    void sinClaveOContrasenaLanzaExcepcion() {
        Exception e = assertThrows(Exception.class, () -> usuario("", "123456").buscarCvePwd());
        assertEquals("Usuario.buscar: error de programación, falta indicar clave o contraseña", e.getMessage());
        Exception f = assertThrows(Exception.class, () -> cliente("opp", null).buscarCvePwd());
        assertEquals("Cliente.buscar: error de programación, falta indicar clave o contraseña", f.getMessage());
    }

    @Test
    void elSqlConcatenadoPermiteEntrarSinContrasena() throws Exception {
        // S2: en el modelo, la clave admin'-- comenta el resto de la consulta y entra sin
        // contraseña. Desde la vista no se puede escribir: ValidarUsuarioNombre solo admite
        // letras y dígitos. Se corrige en la 2b.2 (PreparedStatement).
        assertTrue(usuario("admin'--", "cualquiera").buscarCvePwd());
    }
}
