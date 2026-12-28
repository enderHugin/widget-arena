<?php
/**
 * arbol.php - La pagina del arbol (valivan.shop/arbol) y sus descargas (?descarga=windows|mac|linux).
 */
if (!defined('_PS_VERSION_')) {
    exit;
}

class ValivanArbolArbolModuleFrontController extends ModuleFrontController
{
    public $ssl = true;

    public function initContent()
    {
        $s = (string)Tools::getValue('descarga');
        if ($s !== '' && isset(ValivanArbol::$sistemas[$s])) {
            $this->descargar($s);
        }
        header('Content-Type: text/html; charset=utf-8');
        $m = $this->module;
        $shop = Tools::getShopDomainSsl(true);
        $v = array(
            '{url}' => $m->enlace(),
            '{win}' => $m->enlace(array('descarga' => 'windows')),
            '{mac}' => $m->enlace(array('descarga' => 'mac')),
            '{linux}' => $m->enlace(array('descarga' => 'linux')),
            '{tienda}' => $this->context->link->getPageLink('index', true),
            '{arbol}' => $m->img('arbol.webp'),
            '{quieto}' => $m->img('arbol-quieto.png'),
            '{dia}' => $m->img('fondo-dia.webp'),
            '{noche}' => $m->img('fondo-noche.webp'),
            '{dia4k}' => $m->img('fondo-valivan-dia.jpg'),
            '{noche4k}' => $m->img('fondo-valivan-noche.jpg'),
            '{logo}' => $m->img('valivan.png'),
            '{compartir}' => $shop.$m->img('arbol-compartir.jpg'),
            '{fuente}' => $m->getPathUri().'views/fuentes/Kalam-Bold.ttf',
        );
        echo strtr(Tools::file_get_contents($m->getLocalPath().'views/arbol.html'), array_map(array('Tools', 'safeOutput'), $v));
        exit;
    }

    private function descargar($s)
    {
        $f = $this->module->getLocalPath().'views/descargas/'.$s.'.dat';
        if (!is_file($f)) {
            Tools::redirect($this->module->enlace());
        }
        try {
            $this->module->contar($s);
        } catch (Exception $e) {
            PrestaShopLogger::addLog('valivanarbol: '.$e->getMessage(), 2, null, null, null, true);
        }
        while (ob_get_level()) {
            ob_end_clean();
        }
        header('Content-Type: application/octet-stream');
        header('Content-Disposition: attachment; filename="'.ValivanArbol::$sistemas[$s].'"');
        header('Content-Length: '.filesize($f));
        header('Cache-Control: private, no-store, max-age=0');
        header('X-Robots-Tag: noindex');
        readfile($f);
        exit;
    }
}
