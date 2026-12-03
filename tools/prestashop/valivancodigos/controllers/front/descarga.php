<?php
/**
 * descarga.php - Descarga el instalador de Windows con el codigo de compra ya dentro.
 * module/valivancodigos/descarga?pedido=ID&clave=CLAVE_DEL_PEDIDO&n=0  (la clave del pedido hace de contrasena)
 */
if (!defined('_PS_VERSION_')) {
    exit;
}

class ValivanCodigosDescargaModuleFrontController extends ModuleFrontController
{
    public $ssl = true;

    public function initContent()
    {
        $r = false;
        try {
            $r = $this->module->descargaPara((int)Tools::getValue('pedido'), (string)Tools::getValue('clave'), (int)Tools::getValue('n'));
        } catch (Exception $e) {
            PrestaShopLogger::addLog('valivancodigos: descarga: '.$e->getMessage(), 3, null, null, null, true);
        }
        if (!$r) {
            header('HTTP/1.1 404 Not Found');
            Tools::redirect('index.php?controller=404');
        }
        if (isset($r['url'])) {                 // la web del programa no contesta: el instalador normal (pide el codigo)
            Tools::redirect($r['url']);
        }
        while (ob_get_level() > 0) {
            ob_end_clean();
        }
        header('Content-Type: application/octet-stream');
        header('Content-Disposition: attachment; filename="'.$r['nombre'].'"');
        header('Content-Length: '.strlen($r['datos']));
        header('Cache-Control: private, no-store, max-age=0');
        header('X-Robots-Tag: noindex, nofollow');
        echo $r['datos'];
        exit;
    }
}
