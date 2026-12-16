package modelo.jbs;

import modelo.Usuario;
import java.io.Serializable;
import jakarta.enterprise.context.RequestScoped;
import jakarta.faces.context.FacesContext;
import jakarta.inject.Inject;
import jakarta.inject.Named;
import jakarta.servlet.http.HttpSession;
import modelo.Cliente;

@Named("oLogin")
@RequestScoped
public class LoginJB implements Serializable {
    private static final long serialVersionUID = 1L;
    private String cve;
    private String pwd;
    // Bean de sesión oIdentificado inyectado por CDI. Antes se creaba con new y se
    // guardaba con session.setAttribute("oIdentificado", ...); con CDI ese atributo
    // no lo ve el EL, por eso se actualiza el bean de sesión inyectado.
    @Inject
    private Identificado oIdentificado;

    public String getCve(){return cve;}
    public void setCve(String value){cve = value;}
    public String getPwd(){return pwd;}
    public void setPwd(String value){pwd = value;}

    public String login() {
        Usuario oUsu = new Cliente();
        String sRet = "index";

        oUsu.setClave(cve);
        oUsu.setPsswd(pwd);
        try {
            if(oUsu.buscarCvePwd()) {
                oIdentificado.setUsuario(oUsu);
            } else {
                oUsu = new Usuario();
                oUsu.setClave(cve);
                oUsu.setPsswd(pwd);
                if (oUsu.buscarCvePwd()){
                    oIdentificado.setUsuario(oUsu);
                } else {
                    sRet = "failure";
                }
            }
        } catch(Exception e) {
            sRet = "error";
            e.printStackTrace();
        }
        return sRet;
    }
    public String logout(){
        FacesContext facesContext = FacesContext.getCurrentInstance();
        HttpSession session =
        (HttpSession)facesContext.getExternalContext().
        getSession(false);
        if (session != null){
            // Con CDI el bean de sesión sigue vivo hasta el final de esta petición; se vacía
            // para que la página que se dibuja tras el logout ya no muestre al usuario.
            oIdentificado.setUsuario(null);
            session.invalidate();
        }
        return "index";
    }
}
