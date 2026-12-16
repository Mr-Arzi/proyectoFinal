package modelo.jbs;
import modelo.Articulo;
import java.io.Serializable;
import java.util.Map;
import jakarta.annotation.PostConstruct;
import jakarta.enterprise.context.RequestScoped;
import jakarta.faces.context.FacesContext;
import jakarta.inject.Named;

/**
 * Catálogo: lista de artículos activos con filtro y paginación (fase 3).
 * El estado viaja en parámetros de la petición (GET del filtro y del paginador, o campos ocultos
 * del formulario en un postback): nombre, marca, tipo, pagina y tam. El filtro y la página se
 * resuelven en la base (Articulo.contarFiltrados y buscarPagina).
 */
@Named("oConsArticulos")
@RequestScoped
public class ConsultaArticulos implements Serializable{
    
    /** Tamaños de página que se pueden elegir y el que se usa por omisión. */
    static final int[] TAMANOS = {2, 5, 10};
    static final int TAMANO_POR_OMISION = 5;

    private Articulo[] arrArticulo = null;
    private String filtroNombre = "";
    private String filtroMarca = "";
    private String filtroTipo = "";
    private int tamano = TAMANO_POR_OMISION;
    private int paginaPedida = 1;
    private int pagina = 1;
    private int total = 0;
    private int totalPaginas = 1;
    private boolean consultado = false;
    private boolean error = false;

    @PostConstruct
    void iniciar() {
        FacesContext facesContext = FacesContext.getCurrentInstance();
        if (facesContext != null) {
            cargar(facesContext.getExternalContext().getRequestParameterMap());
        }
    }

    /** Lee el filtro, la página y el tamaño de los parámetros de la petición. */
    void cargar(Map<String, String> parametros) {
        filtroNombre = texto(parametros.get("nombre"));
        filtroMarca = texto(parametros.get("marca"));
        filtroTipo = texto(parametros.get("tipo"));
        tamano = tamanoValido(parametros.get("tam"));
        paginaPedida = numero(parametros.get("pagina"), 1);
    }

    /** Artículo con el que se consulta la base (las pruebas lo sustituyen). */
    Articulo nuevoArticulo() {
        return new Articulo();
    }

    public Articulo[] getLista() {
        consultar();
        return arrArticulo;
    }

    /**
     * Consulta una sola vez por petición. Si la base falla, como en el original, la lista queda
     * en null (tabla vacía, sin mensaje) y la traza va a la salida de error.
     */
    private void consultar() {
        if (consultado) {
            return;
        }
        consultado = true;
        Articulo oArticulo = nuevoArticulo();
        try {
            total = oArticulo.contarFiltrados(filtroNombre, filtroMarca, filtroTipo);
            totalPaginas = totalPaginas(total, tamano);
            pagina = paginaAjustada(paginaPedida, totalPaginas);
            arrArticulo = oArticulo.buscarPagina(filtroNombre, filtroMarca, filtroTipo, (pagina - 1) * tamano, tamano);
        } catch(Exception e){
            error = true;
            arrArticulo = null;
            e.printStackTrace();
        }
    }

    // ---- reglas de la paginación ----

    static String texto(String valor) {
        return valor == null ? "" : valor;
    }

    static int numero(String valor, int porOmision) {
        try {
            return Integer.parseInt(valor == null ? "" : valor.trim());
        } catch (NumberFormatException e) {
            return porOmision;
        }
    }

    /** Un tamaño que no está en TAMANOS usa el de por omisión. */
    static int tamanoValido(String valor) {
        int n = numero(valor, TAMANO_POR_OMISION);
        for (int t : TAMANOS) {
            if (t == n) {
                return n;
            }
        }
        return TAMANO_POR_OMISION;
    }

    /** Siempre hay al menos una página, aunque no haya artículos. */
    static int totalPaginas(int total, int tamano) {
        return Math.max(1, (total + tamano - 1) / tamano);
    }

    /** Una página fuera de rango se ajusta a la primera o a la última, sin error. */
    static int paginaAjustada(int pedida, int totalPaginas) {
        return Math.min(Math.max(pedida, 1), totalPaginas);
    }

    // ---- propiedades para la vista ----

    public String getFiltroNombre() { return filtroNombre; }
    public String getFiltroMarca() { return filtroMarca; }
    public String getFiltroTipo() { return filtroTipo; }
    public int getTamano() { return tamano; }
    public int[] getTamanos() { return TAMANOS.clone(); }
    public int getPagina() { consultar(); return pagina; }
    public int getTotal() { consultar(); return total; }
    public int getTotalPaginas() { consultar(); return totalPaginas; }
    public boolean isHayAnterior() { consultar(); return !error && pagina > 1; }
    public boolean isHaySiguiente() { consultar(); return !error && pagina < totalPaginas; }
    /** "No hay artículos que coincidan" solo si la consulta funcionó y no devolvió nada. */
    public boolean isSinResultados() { consultar(); return !error && total == 0; }
    /** El total y el paginador no se muestran si la base falló (C-05 conserva su tabla vacía). */
    public boolean isConsultaCorrecta() { consultar(); return !error; }
}
