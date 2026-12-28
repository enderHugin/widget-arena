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
        $i = (string)Tools::getValue('instalado');          // el programa, una vez, cuando el arbol sale en el escritorio
        if ($i !== '') {
            if (isset(ValivanArbol::$sistemas[$i]) && isset($_SERVER['HTTP_USER_AGENT']) && strpos($_SERVER['HTTP_USER_AGENT'], 'WidgetArena') === 0) {
                $this->apuntar('inst_'.$i);
            }
            header('Content-Type: text/plain; charset=utf-8');
            header('Cache-Control: private, no-store, max-age=0');
            header('X-Robots-Tag: noindex');
            echo 'ok';
            exit;
        }
        $this->visita();
        header('Content-Type: text/html; charset=utf-8');
        header('Cache-Control: private, no-cache');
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
            '{logo}' => $m->img('valivan.png'),
            '{compartir}' => $shop.$m->img('arbol-compartir.jpg'),
            '{fuente}' => $m->getPathUri().'views/fuentes/Kalam-Bold.ttf',
        );
        echo strtr(Tools::file_get_contents($m->getLocalPath().'views/arbol.html'), array_map(array('Tools', 'safeOutput'), $v));
        exit;
    }

    private function apuntar($que)
    {
        try {
            $this->module->contar($que);
        } catch (Exception $e) {
            PrestaShopLogger::addLog('valivanarbol: '.$e->getMessage(), 2, null, null, null, true);
        }
    }

    /** Una por persona y dia: se apunta en la cookie que ya usa la tienda. */
    private function visita()
    {
        $ua = isset($_SERVER['HTTP_USER_AGENT']) ? $_SERVER['HTTP_USER_AGENT'] : '';
        if (!ValivanArbol::esPersona($ua) || (isset($_SERVER['REQUEST_METHOD']) && $_SERVER['REQUEST_METHOD'] !== 'GET')) {
            return;
        }
        $c = $this->context->cookie;
        if (isset($c->va_visto) && $c->va_visto === date('Ymd')) {
            return;
        }
        $c->va_visto = date('Ymd');
        $c->write();
        $this->apuntar('visita');
        if (Tools::getValue('de') === 'github') {
            $this->apuntar('github');
        }
    }

    private function descargar($s)
    {
        $f = $this->module->getLocalPath().'views/descargas/'.$s.'.dat';
        if (!is_file($f)) {
            Tools::redirect($this->module->enlace());
        }
        $this->apuntar($s);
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
