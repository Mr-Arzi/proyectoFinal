package modelo.jbs;
import modelo.Articulo;
import java.io.Serializable;
import jakarta.enterprise.context.RequestScoped;
import jakarta.inject.Named;

@Named("oConsArticulos")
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
