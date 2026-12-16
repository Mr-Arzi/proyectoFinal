package modelo.jbs;
import modelo.Articulo;
import java.io.Serializable;
import jakarta.faces.bean.ManagedBean;
import jakarta.faces.bean.RequestScoped;

@ManagedBean(name="oConsArticulos")
@RequestScoped
public class ConsultaArticulos implements Serializable{
    
    private Articulo[] arrArticulo = null;
    
    public Articulo[] getLista() {
        Articulo oArticulo = new Articulo();

        if(arrArticulo == null) {
            try{
                arrArticulo = (Articulo[])oArticulo.buscarTodos();
            } catch(Exception e){
                e.printStackTrace();
            }
        }
        return arrArticulo;
    }
}
