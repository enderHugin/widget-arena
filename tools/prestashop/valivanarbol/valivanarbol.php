<?php
/**
 * valivanarbol.php - "Un regalo de Valivan": la pagina del arbol de Navidad para el ordenador, en la propia tienda (/arbol).
 * Un aviso en la portada (del 1 de diciembre al 6 de enero) lleva a ella. Cuenta visitas, descargas y arboles puestos, por dias: no guarda nada de nadie.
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
        $this->version = '1.8.2';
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

    /** valivan.shop/arbol, y tambien como lo escribe la gente: con tilde (de las dos formas de codificarla), mayusculas o barra al final. */
    public function hookModuleRoutes($params)
    {
        $r = array();
        $formas = array('arbol', 'árbol', "a\xCC\x81rbol", 'Arbol', 'Árbol', "A\xCC\x81rbol", 'ARBOL', 'ÁRBOL', "A\xCC\x81RBOL");
        foreach ($formas as $f) {
            foreach (array('', '/') as $b) {
                $r['module-valivanarbol-arbol'.($f.$b === 'arbol' ? '' : '-'.count($r))] = array(
                    'controller' => 'arbol',
                    'rule' => $f.$b,
                    'keywords' => array(),
                    'params' => array('fc' => 'module', 'module' => $this->name),
                );
            }
        }
        return $r;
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
            .'Para tu escritorio.</span>'
            .'<span style="background:#facc15;color:#2e2500;font-weight:bold;font-size:16px;line-height:1.3;border-radius:9px;padding:10px 20px">Ver el árbol</span></a></div>';
    }

    /** Suma uno: 'windows', 'mac' o 'linux' es una descarga; 'visita', 'github' (viene del enlace antiguo) o 'inst_<sistema>' (arbol puesto). */
    public function contar($que)
    {
        if (isset(self::$sistemas[$que])) {                         // el total de descargas de siempre
            $k = 'VALIVAN_ARBOL_N_'.Tools::strtoupper($que);
            Configuration::updateGlobalValue($k, (int)Configuration::getGlobalValue($k) + 1);
        }
        $db = Db::getInstance();
        if (!Configuration::getGlobalValue('VALIVAN_ARBOL_TABLA')) {
            if (!$db->execute('CREATE TABLE IF NOT EXISTS `'._DB_PREFIX_.'valivan_arbol` (`dia` DATE NOT NULL, `que` VARCHAR(16) NOT NULL, `n` INT UNSIGNED NOT NULL DEFAULT 0, PRIMARY KEY (`dia`, `que`)) DEFAULT CHARSET=utf8')) {
                return false;
            }
            Configuration::updateGlobalValue('VALIVAN_ARBOL_TABLA', 1);
        }
        return $db->execute('INSERT INTO `'._DB_PREFIX_.'valivan_arbol` (`dia`, `que`, `n`) VALUES (\''.date('Y-m-d').'\', \''.pSQL($que).'\', 1) ON DUPLICATE KEY UPDATE `n` = `n` + 1');
    }

    /** Un navegador de verdad (ni buscadores, ni previsualizaciones de enlaces, ni programas). */
    public static function esPersona($ua)
    {
        return Tools::strlen($ua) > 40 && stripos($ua, 'mozilla') !== false
            && !preg_match('/bot|crawl|spider|slurp|preview|facebookexternal|whatsapp|telegram|headless|lighthouse|monitor|python|curl|wget|scan/i', $ua);
    }

    /** dia => array(visita, github, descarga, instalado); y 'total' */
    public function cuentas()
    {
        $r = array('total' => array('visita' => 0, 'github' => 0, 'descarga' => 0, 'instalado' => 0));
        if (!Configuration::getGlobalValue('VALIVAN_ARBOL_TABLA')) {
            return $r;
        }
        $f = Db::getInstance()->executeS('SELECT `dia`, `que`, `n` FROM `'._DB_PREFIX_.'valivan_arbol` ORDER BY `dia` DESC');
        foreach (($f ? $f : array()) as $x) {
            $c = isset(self::$sistemas[$x['que']]) ? 'descarga' : (strpos($x['que'], 'inst_') === 0 ? 'instalado' : $x['que']);
            if (!isset($r[$x['dia']])) {
                $r[$x['dia']] = array('visita' => 0, 'github' => 0, 'descarga' => 0, 'instalado' => 0);
            }
            foreach (array('total', $x['dia']) as $d) {
                $r[$d][$c] = (isset($r[$d][$c]) ? $r[$d][$c] : 0) + (int)$x['n'];
            }
        }
        return $r;
    }

    private function tabla()
    {
        $h = '<table class="table" style="max-width:640px"><thead><tr><th>Día</th><th>Visitas</th><th>De ellas, desde GitHub</th><th>Descargas</th><th>Árboles puestos</th></tr></thead><tbody>';
        $i = 0;
        foreach ($this->cuentas() as $d => $c) {
            if ($i++ > 30) {
                break;
            }
            $t = $d === 'total' ? '<strong>Total</strong>' : Tools::safeOutput(date('d/m/Y', strtotime($d)));
            $h .= '<tr><td>'.$t.'</td><td>'.(int)$c['visita'].'</td><td>'.(int)$c['github'].'</td><td>'.(int)$c['descarga'].'</td><td>'.(int)$c['instalado'].'</td></tr>';
        }
        return $h.'</tbody></table><p class="help-block">Desde el 28/12/2026. Visita: una por persona y día, sin contar buscadores. Árbol puesto: el programa avisa una sola vez, cuando el árbol sale en el escritorio; '
            .'no manda ningún dato de la persona, solo si es Windows, Mac o Linux.</p>';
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
            .'<p>La página: <a href="'.$u.'" target="_blank">'.$u.'</a></p>'.$this->tabla().'<p>Descargas desde el principio. '.implode(' · ', $n).'</p>'
            .'<p><label><input type="checkbox" name="va_portada" value="1"'.(Configuration::get('VALIVAN_ARBOL_PORTADA') ? ' checked' : '').'> '
            .'Avisar en la portada (solo del 1 de diciembre al 6 de enero)</label></p>'
            .'<button type="submit" name="submitValivanArbol" value="1" class="btn btn-default">Guardar</button></form>';
    }
}
