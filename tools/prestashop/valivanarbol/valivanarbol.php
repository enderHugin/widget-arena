<?php
/**
 * valivanarbol.php - "Un regalo de Valivan": la pagina del arbol de Navidad para el ordenador, en la propia tienda (/arbol).
 * Un aviso en la portada (del 1 de diciembre al 6 de enero) lleva a ella. Solo cuenta descargas: no guarda nada de nadie.
 */
if (!defined('_PS_VERSION_')) {
    exit;
}

class ValivanArbol extends Module
{
    /** sistema => archivo que recibe quien lo descarga (en views/descargas estan como <sistema>.dat) */
    public static $sistemas = array(
        'windows' => 'instalar-arbol.exe',
        'mac' => 'instalar-arbol-macos.zip',
        'linux' => 'instalar-arbol.desktop',
    );

    public function __construct()
    {
        $this->name = 'valivanarbol';
        $this->tab = 'front_office_features';
        $this->version = '1.6.1';
        $this->author = 'Valivan';
        $this->need_instance = 0;
        $this->bootstrap = true;
        $this->controllers = array('arbol');
        parent::__construct();
        $this->displayName = 'Valivan te regala un árbol de Navidad';
        $this->description = 'La página para descargar el árbol de Navidad para el ordenador (/arbol) y un aviso en la portada.';
        $this->ps_versions_compliancy = array('min' => '1.6', 'max' => _PS_VERSION_);
    }

    public function install()
    {
        return parent::install()
            && $this->registerHook('moduleRoutes')
            && $this->ponerAviso()
            && Configuration::updateValue('VALIVAN_ARBOL_PORTADA', 1);
    }

    /** El aviso va en la columna de arriba de la portada, el primero. */
    public function ponerAviso()
    {
        if (!$this->registerHook('displayTopColumn')) {
            return false;
        }
        $id = (int)Hook::getIdByName('displayTopColumn');
        if ($id) {
            $this->updatePosition($id, 0, 1);
        }
        return true;
    }

    public function uninstall()
    {
        Configuration::deleteByName('VALIVAN_ARBOL_PORTADA');
        return parent::uninstall();
    }

    /** valivan.shop/arbol */
    public function hookModuleRoutes($params)
    {
        return array(
            'module-valivanarbol-arbol' => array(
                'controller' => 'arbol',
                'rule' => 'arbol',
                'keywords' => array(),
                'params' => array('fc' => 'module', 'module' => $this->name),
            ),
        );
    }

    public static function enTemporada($t = null)
    {
        $d = date('md', $t === null ? time() : $t);
        return $d >= '1201' || $d <= '0106';
    }

    public function enlace($params = array())
    {
        return $this->context->link->getModuleLink($this->name, 'arbol', $params, true);
    }

    public function img($f)
    {
        return $this->_path.'views/img/'.$f.'?v='.$this->version;
    }

    public function hookDisplayTopColumn($params)
    {
        if (!Configuration::get('VALIVAN_ARBOL_PORTADA') || !self::enTemporada()) {
            return '';
        }
        $u = Tools::safeOutput($this->enlace());
        return '<div id="valivan-arbol" style="clear:both;margin:0 0 14px;border-radius:10px;background:#143338;overflow:hidden">'
            .'<a href="'.$u.'" style="display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:8px 26px;padding:10px 18px;color:#eef5f2;text-decoration:none">'
            .'<img src="'.Tools::safeOutput($this->img('arbol-quieto.png')).'" width="72" height="80" alt="" style="width:72px;height:80px;flex:none">'
            .'<span style="flex:0 1 auto;min-width:200px;font-size:16px;line-height:1.4"><strong style="display:block;font-size:21px;line-height:1.25;color:#fff">Valivan te regala un árbol de Navidad</strong>'
            .'Para la pantalla de tu ordenador, con las luces encendidas.</span>'
            .'<span style="background:#facc15;color:#2e2500;font-weight:bold;font-size:16px;line-height:1.3;border-radius:9px;padding:10px 20px">Ver el árbol</span></a></div>';
    }

    public function contar($sistema)
    {
        $k = 'VALIVAN_ARBOL_N_'.Tools::strtoupper($sistema);
        Configuration::updateGlobalValue($k, (int)Configuration::getGlobalValue($k) + 1);
    }

    public function getContent()
    {
        $html = '';
        if (Tools::isSubmit('submitValivanArbol')) {
            Configuration::updateValue('VALIVAN_ARBOL_PORTADA', (int)(bool)Tools::getValue('va_portada'));
            $html .= $this->displayConfirmation('Guardado.');
        }
        $u = Tools::safeOutput($this->enlace());
        $n = array();
        foreach (array_keys(self::$sistemas) as $s) {
            $n[] = Tools::ucfirst($s).': <strong>'.(int)Configuration::getGlobalValue('VALIVAN_ARBOL_N_'.Tools::strtoupper($s)).'</strong>';
        }
        return $html.'<form method="post" class="panel"><h3>Valivan te regala un árbol de Navidad</h3>'
            .'<p>La página: <a href="'.$u.'" target="_blank">'.$u.'</a></p><p>Descargas. '.implode(' · ', $n).'</p>'
            .'<p><label><input type="checkbox" name="va_portada" value="1"'.(Configuration::get('VALIVAN_ARBOL_PORTADA') ? ' checked' : '').'> '
            .'Avisar en la portada (solo del 1 de diciembre al 6 de enero)</label></p>'
            .'<button type="submit" name="submitValivanArbol" value="1" class="btn btn-default">Guardar</button></form>';
    }
}
