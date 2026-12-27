<?php
/**
 * valivancodigos.php - Codigos de Widget Arena para PrestaShop 1.6.
 *
 * Cuando un pedido pasa a un estado pagado, entrega a cada unidad de un producto que tenga codigos cargados el siguiente
 * codigo libre de su lista y lo guarda con el pedido. Lo muestra en la pagina de confirmacion, en el detalle del pedido de
 * su cuenta y en la ficha del pedido del panel, con un boton que descarga el instalador de Windows con el codigo ya
 * dentro (el cliente solo pulsa Instalar). Si el pago se confirma despues (transferencia, el panel...), tambien lo manda
 * por correo, porque el cliente ya no esta en la pagina (con la opcion "siempre", tambien al pagar en el momento).
 * Avisa a la tienda cuando quedan pocos codigos o cuando no queda ninguno.
 * Nunca interrumpe un pedido: cualquier error queda en el registro (Parametros avanzados > Registros).
 */
if (!defined('_PS_VERSION_')) {
    exit;
}

class ValivanCodigos extends Module
{
    const TABLA = 'valivan_codigos';
    const WEB_PROGRAMA = 'https://enderhugin.github.io/widget-arena/';
    const WEB_INSTALADOR = 'https://enderhugin.github.io/widget-arena/dl/instalar-%s.cmd';
    const FORMA = '/^[A-Z0-9]{2,32}(-[0-9A-Z]{4}){4}$/';
    const ENV_CODIGO = 'WA_CODIGO';        // el instalador (py-installer) lee el codigo de esta variable
    const CACHE_SEG = 3600;                // el instalador publicado se guarda una hora

    public function __construct()
    {
        $this->name = 'valivancodigos';
        $this->tab = 'checkout';
        $this->version = '1.3.0';
        $this->controllers = array('descarga', 'quiero');
        $this->author = 'Widget Arena';
        $this->need_instance = 0;
        $this->bootstrap = true;
        parent::__construct();
        $this->displayName = 'Códigos de Widget Arena';
        $this->description = 'Entrega un código de compra cuando se paga un pedido con un widget de la tienda, con su instalador para Windows ya listo.';
        $this->ps_versions_compliancy = array('min' => '1.6', 'max' => _PS_VERSION_);
    }

    public function install()
    {
        $sql = 'CREATE TABLE IF NOT EXISTS `'._DB_PREFIX_.self::TABLA.'` (
            `id_codigo` INT UNSIGNED NOT NULL AUTO_INCREMENT,
            `id_product` INT UNSIGNED NOT NULL,
            `codigo` VARCHAR(64) NOT NULL,
            `id_order` INT UNSIGNED NOT NULL DEFAULT 0,
            `date_add` DATETIME NULL,
            PRIMARY KEY (`id_codigo`),
            UNIQUE KEY `codigo` (`codigo`),
            KEY `libres` (`id_product`, `id_order`)
        ) ENGINE='._MYSQL_ENGINE_.' DEFAULT CHARSET=utf8';
        return parent::install()
            && Db::getInstance()->execute($sql)
            && $this->registerHook('actionOrderStatusPostUpdate')
            && $this->registerHook('displayOrderDetail')
            && $this->registerHook('displayOrderConfirmation')
            && $this->registerHook('displayAdminOrder')
            && Configuration::updateValue('VALIVAN_CODIGOS_AVISO', 20)
            && Configuration::updateValue('VALIVAN_CODIGOS_COPIA', 1)
            && Configuration::updateValue('VALIVAN_CODIGOS_SIEMPRE', 0);
    }

    public function uninstall()
    {
        // La tabla no se borra: guarda que codigo se entrego en cada pedido.
        Configuration::deleteByName('VALIVAN_CODIGOS_AVISO');
        Configuration::deleteByName('VALIVAN_CODIGOS_COPIA');
        Configuration::deleteByName('VALIVAN_CODIGOS_SIEMPRE');
        return parent::uninstall();
    }

    // ------------------------------------------------------------------ datos
    private function t()
    {
        return '`'._DB_PREFIX_.self::TABLA.'`';
    }

    /** Ids de los productos que tienen codigos cargados. */
    public function productosConCodigos()
    {
        $out = array();
        $rows = Db::getInstance()->executeS('SELECT DISTINCT id_product FROM '.$this->t());
        if (is_array($rows)) {
            foreach ($rows as $r) {
                $out[] = (int)$r['id_product'];
            }
        }
        return $out;
    }

    public function libres($id_product)
    {
        return (int)Db::getInstance()->getValue('SELECT COUNT(*) FROM '.$this->t().' WHERE id_product='.(int)$id_product.' AND id_order=0');
    }

    /** Codigos ya entregados en un pedido: [['codigo' => ..., 'id_product' => ...], ...] */
    public function codigosDelPedido($id_order)
    {
        $rows = Db::getInstance()->executeS('SELECT codigo, id_product FROM '.$this->t().' WHERE id_order='.(int)$id_order.' ORDER BY id_codigo ASC');
        return is_array($rows) ? $rows : array();
    }

    /** Id del producto que vende los codigos de un prefijo (tim -> el que tiene codigos TIM-... libres), o 0. */
    public function productoDePrefijo($prefijo)
    {
        $p = strtoupper(preg_replace('/[^A-Za-z0-9]/', '', (string)$prefijo));
        if ($p === '' || strlen($p) > 32) {
            return 0;
        }
        return (int)Db::getInstance()->getValue('SELECT id_product FROM '.$this->t()." WHERE codigo LIKE '".pSQL($p)."-%' AND id_order=0 ORDER BY id_codigo ASC");
    }

    /** Deja una unidad del producto en el carrito de quien navega (crea el carrito si no tenia). true si esta en el carrito. */
    public function ponerEnCarrito($id_product)
    {
        $c = $this->context;
        $prod = new Product((int)$id_product, false, (int)$c->language->id, (int)$c->shop->id);
        if (!Validate::isLoadedObject($prod) || !$prod->active || !$prod->available_for_order) {
            return false;
        }
        if (!$c->cart->id) {
            $c->cart->add();
            if (!$c->cart->id) {
                return false;
            }
            $c->cookie->id_cart = (int)$c->cart->id;
            $c->cookie->write();
        }
        foreach ($c->cart->getProducts(true) as $l) {
            if ((int)$l['id_product'] === (int)$id_product) {
                return true;                                   // ya estaba: no se pone otro
            }
        }
        return $c->cart->updateQty(1, (int)$id_product) === true;
    }

    /** Reserva el siguiente codigo libre de un producto para un pedido. Devuelve el codigo o false si no queda ninguno. */
    private function reservar($id_product, $id_order)
    {
        $db = Db::getInstance();
        for ($intento = 0; $intento < 5; $intento++) {
            $row = $db->getRow('SELECT id_codigo, codigo FROM '.$this->t().' WHERE id_product='.(int)$id_product.' AND id_order=0 ORDER BY id_codigo ASC');
            if (!$row) {
                return false;
            }
            $db->execute('UPDATE '.$this->t().' SET id_order='.(int)$id_order.", date_add='".pSQL(date('Y-m-d H:i:s'))."'"
                .' WHERE id_codigo='.(int)$row['id_codigo'].' AND id_order=0');
            if ((int)$db->Affected_Rows() === 1) {
                return $row['codigo'];
            }
        }
        return false;
    }

    /** El instalador para Windows del widget de un codigo (TIM-... -> instalar-tim.cmd). */
    public static function instalador($codigo)
    {
        $pre = strtolower(preg_replace('/[^A-Za-z0-9]/', '', substr($codigo, 0, (int)strpos($codigo, '-'))));
        return sprintf(self::WEB_INSTALADOR, $pre !== '' ? $pre : 'tim');
    }

    /** Prefijo de un codigo en minusculas (TIM-... -> tim). */
    public static function producto($codigo)
    {
        $pre = strtolower(preg_replace('/[^A-Za-z0-9]/', '', substr($codigo, 0, (int)strpos($codigo, '-'))));
        return $pre !== '' ? $pre : 'tim';
    }

    /** El instalador publicado con el codigo dentro: una linea  set "WA_CODIGO=..."  justo despues de @echo off. */
    public static function personalizar($cmd, $codigo)
    {
        if (!is_string($cmd) || !preg_match(self::FORMA, $codigo) || strpos($cmd, '##PS##') === false) {
            return false;
        }
        $linea = 'set "'.self::ENV_CODIGO.'='.$codigo.'"';
        foreach (array("@echo off\r\n", "@echo off\n") as $marca) {
            $i = strpos($cmd, $marca);
            if ($i !== false) {
                $fin = substr($marca, 9);
                return substr($cmd, 0, $i + strlen($marca)).$linea.$fin.substr($cmd, $i + strlen($marca));
            }
        }
        return false;
    }

    /** El instalador publicado de un producto (se guarda una hora; si la web no contesta, vale el guardado). */
    public function instaladorBase($producto)
    {
        $dir = (defined('_PS_CACHE_DIR_') ? _PS_CACHE_DIR_ : dirname(__FILE__).'/') .'valivancodigos/';
        $f = $dir.'instalar-'.preg_replace('/[^a-z0-9]/', '', $producto).'.cmd';
        $viejo = is_file($f) ? (string)@file_get_contents($f) : '';
        if ($viejo !== '' && time() - (int)@filemtime($f) < self::CACHE_SEG) {
            return $viejo;
        }
        $nuevo = $this->bajar(sprintf(self::WEB_INSTALADOR, $producto));
        if (is_string($nuevo) && strpos($nuevo, '##PS##') !== false && strpos($nuevo, '@echo off') !== false) {
            if (!is_dir($dir)) {
                @mkdir($dir, 0755, true);
            }
            @file_put_contents($f, $nuevo);
            return $nuevo;
        }
        if ($viejo === '') {
            PrestaShopLogger::addLog('valivancodigos: no se pudo bajar el instalador de '.$producto, 2, null, null, null, true);
        }
        return $viejo !== '' ? $viejo : false;
    }

    protected function bajar($url)
    {
        return Tools::file_get_contents($url, false, null, 15);
    }

    /** Enlace que descarga el instalador con el n-esimo codigo del pedido (la clave del pedido hace de contrasena). */
    public function urlDescarga($order, $n)
    {
        return $this->context->link->getModuleLink($this->name, 'descarga',
            array('pedido' => (int)$order->id, 'clave' => $order->secure_key, 'n' => (int)$n), true);
    }

    /** Lo que se descarga: ['nombre' => ..., 'datos' => ...], ['url' => instalador sin codigo] si la web no contesta,
     *  o false si el pedido o la clave no valen. */
    public function descargaPara($id_order, $clave, $n)
    {
        $order = new Order((int)$id_order);
        if (!Validate::isLoadedObject($order) || !is_string($clave) || strlen($clave) < 16 || (string)$order->secure_key === '') {
            return false;
        }
        $igual = function_exists('hash_equals') ? hash_equals((string)$order->secure_key, $clave) : ((string)$order->secure_key === $clave);
        if (!$igual) {
            return false;
        }
        $c = $this->codigosDelPedido((int)$order->id);
        if (!isset($c[(int)$n])) {
            return false;
        }
        $codigo = $c[(int)$n]['codigo'];
        $p = self::producto($codigo);
        $datos = self::personalizar($this->instaladorBase($p), $codigo);
        if ($datos === false) {
            return array('url' => self::instalador($codigo));
        }
        $nombre = 'Instalar '.ucfirst($p).(count($c) > 1 ? ' '.((int)$n + 1) : '').'.cmd';
        return array('nombre' => $nombre, 'datos' => $datos);
    }

    /** El pago lo esta haciendo el propio cliente en su navegador: despues vera la pagina de confirmacion con su descarga. */
    protected function pagoEnCaja($order)
    {
        $c = $this->context;
        if (!isset($c->controller) || !is_object($c->controller) || !($c->controller instanceof FrontController)) {
            return false;
        }
        return isset($c->customer) && Validate::isLoadedObject($c->customer) && (int)$c->customer->id === (int)$order->id_customer;
    }

    /** Anade codigos (uno por linea) a un producto. Devuelve [anadidos, repetidos, no_validos]. */
    public function cargar($id_product, $texto)
    {
        $db = Db::getInstance();
        $ok = 0;
        $rep = 0;
        $mal = 0;
        foreach (preg_split('/[\r\n,;]+/', (string)$texto) as $linea) {
            $c = strtoupper(trim($linea, " \t\"'"));
            if ($c === '') {
                continue;
            }
            if (!preg_match(self::FORMA, $c)) {
                $mal++;
                continue;
            }
            $ya = (int)$db->getValue('SELECT COUNT(*) FROM '.$this->t()." WHERE codigo='".pSQL($c)."'");
            if ($ya) {
                $rep++;
                continue;
            }
            if ($db->insert(self::TABLA, array('id_product' => (int)$id_product, 'codigo' => pSQL($c), 'id_order' => 0))) {
                $ok++;
            }
        }
        return array($ok, $rep, $mal);
    }

    // ------------------------------------------------------------------ entregar
    /**
     * Entrega los codigos que falten a un pedido (una vez por unidad; si ya los tiene no hace nada).
     * Devuelve los codigos nuevos: [['codigo' => ..., 'producto' => ...], ...].
     */
    public function entregar($id_order, $enviar = true)
    {
        $order = new Order((int)$id_order);
        if (!Validate::isLoadedObject($order)) {
            return array();
        }
        $con = $this->productosConCodigos();
        if (!$con) {
            return array();
        }
        $nuevos = array();
        $faltan = array();
        $tocados = array();
        foreach ($order->getProducts() as $linea) {
            $idp = (int)$linea['product_id'];
            if (!in_array($idp, $con)) {
                continue;
            }
            $tocados[$idp] = $linea['product_name'];
            $cantidad = (int)$linea['product_quantity'];
            $ya = (int)Db::getInstance()->getValue('SELECT COUNT(*) FROM '.$this->t().' WHERE id_order='.(int)$order->id.' AND id_product='.$idp);
            for ($i = $ya; $i < $cantidad; $i++) {
                $c = $this->reservar($idp, (int)$order->id);
                if ($c === false) {
                    $faltan[$idp] = $linea['product_name'];
                    break;
                }
                $nuevos[] = array('codigo' => $c, 'producto' => $linea['product_name']);
            }
        }
        if ($nuevos && $enviar) {
            $this->correoCliente($order, $nuevos);
        }
        foreach ($faltan as $idp => $nombre) {
            $this->avisoTienda('Faltan códigos de «'.$nombre.'»',
                'El pedido '.$order->getUniqReference().' ha pagado «'.$nombre.'» y no queda ningún código libre: no se le ha enviado. '
                .'Carga más códigos (Módulos › Códigos de Widget Arena › Configurar) y pulsa «Entregar» en la ficha del pedido.');
        }
        $umbral = (int)Configuration::get('VALIVAN_CODIGOS_AVISO');
        foreach ($tocados as $idp => $nombre) {
            if (isset($faltan[$idp])) {
                continue;
            }
            $n = $this->libres($idp);
            if ($n === 0 || $n === 5 || $n === 10 || ($umbral > 0 && $n === $umbral)) {
                $this->avisoTienda('Quedan '.$n.' códigos de «'.$nombre.'»',
                    'Quedan '.$n.' códigos libres de «'.$nombre.'». Prepara un lote nuevo y cárgalo en Módulos › Códigos de Widget Arena › Configurar.');
            }
        }
        return $nuevos;
    }

    private function idLangCorreo($id_lang)
    {
        $dir = dirname(__FILE__).'/mails/';
        $iso = Language::getIsoById((int)$id_lang);
        if ($iso && file_exists($dir.$iso.'/valivan_codigo.txt') && file_exists($dir.$iso.'/valivan_codigo.html')) {
            return (int)$id_lang;
        }
        $es = (int)Language::getIdByIso('es');
        return $es ? $es : (int)Configuration::get('PS_LANG_DEFAULT');
    }

    public function correoCliente($order, $lista)
    {
        $customer = new Customer((int)$order->id_customer);
        if (!Validate::isLoadedObject($customer)) {
            return false;
        }
        $html = '';
        $txt = '';
        $todos = array();
        foreach ($this->codigosDelPedido((int)$order->id) as $i => $r) {
            $todos[$r['codigo']] = $i;
        }
        foreach ($lista as $n) {
            $url = isset($todos[$n['codigo']]) ? $this->urlDescarga($order, $todos[$n['codigo']]) : self::instalador($n['codigo']);
            $html .= '<p style="margin:8px 0;font-family:Consolas,\'Courier New\',monospace;font-size:20px;letter-spacing:1px;color:#333">'
                .'<b>'.Tools::safeOutput($n['codigo']).'</b>'
                .' <span style="font-family:Arial,sans-serif;font-size:13px;color:#777;letter-spacing:0">('.Tools::safeOutput($n['producto']).')</span></p>'
                .'<p style="margin:4px 0 14px 0"><a href="'.Tools::safeOutput($url).'" style="display:inline-block;background:#337ff1;color:#fff;'
                .'font-family:Arial,sans-serif;font-size:15px;font-weight:bold;text-decoration:none;padding:10px 18px;border-radius:4px">'
                .'Descargar el instalador para Windows</a></p>';
            $txt .= $n['codigo'].' ('.$n['producto'].")\n    Instalador para Windows (ya lleva el codigo): ".$url."\n";
        }
        $vars = array(
            '{firstname}' => $customer->firstname,
            '{lastname}' => $customer->lastname,
            '{order_name}' => $order->getUniqReference(),
            '{codigos_html}' => $html,
            '{codigos_txt}' => $txt,
            '{url_programa}' => self::WEB_PROGRAMA,
        );
        $bcc = null;
        if ((int)Configuration::get('VALIVAN_CODIGOS_COPIA')) {
            $bcc = Configuration::get('PS_SHOP_EMAIL');
        }
        $ok = Mail::Send($this->idLangCorreo($order->id_lang), 'valivan_codigo', 'Tu código de compra', $vars, $customer->email,
            trim($customer->firstname.' '.$customer->lastname), null, null, null, null, dirname(__FILE__).'/mails/', false,
            (int)$order->id_shop, $bcc);
        if (!$ok) {
            PrestaShopLogger::addLog('valivancodigos: no se pudo enviar el correo del pedido '.(int)$order->id, 3, null, 'Order', (int)$order->id, true);
        }
        return $ok;
    }

    private function avisoTienda($asunto, $texto)
    {
        PrestaShopLogger::addLog('valivancodigos: '.$texto, 2, null, null, null, true);
        $to = Configuration::get('PS_SHOP_EMAIL');
        if (!$to) {
            return false;
        }
        return Mail::Send($this->idLangCorreo((int)Configuration::get('PS_LANG_DEFAULT')), 'valivan_aviso', $asunto,
            array('{mensaje}' => Tools::safeOutput($texto), '{mensaje_txt}' => $texto), $to, null, null, null, null, null,
            dirname(__FILE__).'/mails/', false);
    }

    // ------------------------------------------------------------------ ganchos
    public function hookActionOrderStatusPostUpdate($params)
    {
        $id_order = isset($params['id_order']) ? (int)$params['id_order'] : 0;
        try {
            $estado = isset($params['newOrderStatus']) ? $params['newOrderStatus'] : null;
            if (!$id_order || !Validate::isLoadedObject($estado)) {
                return;
            }
            $pagado = (int)$estado->logable || (isset($estado->paid) && (int)$estado->paid);
            if ($pagado) {
                // pagando en el momento, el cliente pasa ahora a la confirmacion, que le da la descarga: sin correo
                // (salvo con la opcion "siempre"). Si el pago llega despues (transferencia, el panel, un aviso del banco), correo.
                $order = new Order($id_order);
                $correo = (int)Configuration::get('VALIVAN_CODIGOS_SIEMPRE') || !Validate::isLoadedObject($order) || !$this->pagoEnCaja($order);
                $this->entregar($id_order, $correo);
            }
        } catch (Exception $e) {
            PrestaShopLogger::addLog('valivancodigos: '.$e->getMessage(), 3, null, 'Order', $id_order, true);
        } catch (Throwable $e) {
            PrestaShopLogger::addLog('valivancodigos: '.$e->getMessage(), 3, null, 'Order', $id_order, true);
        }
    }

    private function cajaCodigos($order, $codigos, $titulo)
    {
        $h = '<div class="box valivan-codigos"><h3 class="page-subheading">'.Tools::safeOutput($titulo).'</h3>';
        foreach ($codigos as $i => $c) {
            $p = new Product((int)$c['id_product'], false, (int)$this->context->language->id);
            $h .= '<p style="font-family:Consolas,\'Courier New\',monospace;font-size:18px;letter-spacing:1px;margin:6px 0"><b>'
                .Tools::safeOutput($c['codigo']).'</b> <span style="font-family:inherit;font-size:13px;color:#777;letter-spacing:0">('
                .Tools::safeOutput(is_array($p->name) ? reset($p->name) : $p->name).')</span></p>'
                .'<p><a class="btn btn-default button button-medium" href="'.Tools::safeOutput($this->urlDescarga($order, $i)).'" rel="nofollow">'
                .'<span>Descargar el instalador para Windows</span></a></p>';
        }
        $h .= '<p><b>En Windows:</b> abre el instalador que se descarga. Ya lleva tu código: solo tienes que pulsar «Instalar». Instala Widget Arena '
            .'(gratis) y el widget aparece en tu escritorio. Si Windows avisa, pulsa «Más información» y «Ejecutar de todas formas».</p>'
            .'<p><b>¿Ya tienes Widget Arena, o usas Mac o Linux?</b> Abre el menú de su icono (junto al reloj) › <b>Canjear código</b> y escribe el código. '
            .'Para instalarlo en Mac o Linux: <a href="'.self::WEB_PROGRAMA.'" target="_blank" rel="noopener">'.self::WEB_PROGRAMA.'</a></p></div>';
        return $h;
    }

    private function pedidoDe($params)
    {
        if (isset($params['objOrder']) && is_object($params['objOrder'])) {
            return $params['objOrder'];
        }
        if (isset($params['order']) && is_object($params['order'])) {
            return $params['order'];
        }
        return null;
    }

    public function hookDisplayOrderDetail($params)
    {
        try {
            $order = $this->pedidoDe($params);
            if (!$order || !Validate::isLoadedObject($order)) {
                return '';
            }
            $c = $this->codigosDelPedido((int)$order->id);
            return $c ? $this->cajaCodigos($order, $c, 'Tus códigos de compra') : '';
        } catch (Exception $e) {
            return '';
        }
    }

    public function hookDisplayOrderConfirmation($params)
    {
        try {
            $order = $this->pedidoDe($params);
            if (!$order || !Validate::isLoadedObject($order)) {
                return '';
            }
            $c = $this->codigosDelPedido((int)$order->id);
            if ($c) {
                return $this->cajaCodigos($order, $c, 'Tu compra está lista');
            }
            $con = $this->productosConCodigos();
            foreach ($order->getProducts() as $linea) {
                if (in_array((int)$linea['product_id'], $con)) {
                    return '<div class="box valivan-codigos"><p>Cuando se confirme el pago te llegará por correo el código de compra de «'
                        .Tools::safeOutput($linea['product_name']).'». También lo verás en el detalle de este pedido, en tu cuenta.</p></div>';
                }
            }
        } catch (Exception $e) {
        }
        return '';
    }

    public function hookDisplayAdminOrder($params)
    {
        try {
            $id_order = isset($params['id_order']) ? (int)$params['id_order'] : 0;
            if (!$id_order) {
                return '';
            }
            $order = new Order($id_order);
            $con = $this->productosConCodigos();
            $tiene = false;
            foreach ($order->getProducts() as $linea) {
                if (in_array((int)$linea['product_id'], $con)) {
                    $tiene = true;
                }
            }
            if (!$tiene) {
                return '';
            }
            $c = $this->codigosDelPedido($id_order);
            $url = $this->context->link->getAdminLink('AdminModules').'&configure='.$this->name.'&vc_pedido='.$id_order;
            $h = '<div class="panel"><div class="panel-heading"><i class="icon-key"></i> Códigos de Widget Arena</div>';
            if ($c) {
                foreach ($c as $r) {
                    $h .= '<p style="font-family:Consolas,monospace;font-size:15px"><b>'.Tools::safeOutput($r['codigo']).'</b></p>';
                }
                $h .= '<a class="btn btn-default" href="'.Tools::safeOutput($url.'&vc_accion=reenviar').'">Reenviar el correo al cliente</a>';
            } else {
                $h .= '<p>Este pedido todavía no tiene código: se entrega solo cuando pasa a un estado pagado.</p>'
                    .'<a class="btn btn-default" href="'.Tools::safeOutput($url.'&vc_accion=entregar').'">Entregar ahora</a>';
            }
            return $h.'</div>';
        } catch (Exception $e) {
            return '';
        }
    }

    // ------------------------------------------------------------------ configuracion
    public function getContent()
    {
        $out = '';
        $pedido = (int)Tools::getValue('vc_pedido');
        $accion = Tools::getValue('vc_accion');
        if ($pedido && $accion === 'entregar') {
            $n = $this->entregar($pedido, true);
            $out .= $n ? $this->displayConfirmation(count($n).' código(s) entregado(s) y enviado(s) al cliente del pedido '.$pedido.'.')
                : $this->displayError('No se ha entregado nada al pedido '.$pedido.' (ya los tenía, no lleva productos con códigos o no quedan libres).');
        } elseif ($pedido && $accion === 'reenviar') {
            $order = new Order($pedido);
            $lista = array();
            foreach ($this->codigosDelPedido($pedido) as $r) {
                $p = new Product((int)$r['id_product'], false, (int)$order->id_lang);
                $lista[] = array('codigo' => $r['codigo'], 'producto' => is_array($p->name) ? reset($p->name) : $p->name);
            }
            $out .= ($lista && $this->correoCliente($order, $lista)) ? $this->displayConfirmation('Correo reenviado al cliente del pedido '.$pedido.'.')
                : $this->displayError('No se pudo reenviar el correo del pedido '.$pedido.'.');
        }
        if (Tools::isSubmit('submitValivanCodigos')) {
            $idp = (int)Tools::getValue('vc_product');
            $p = new Product($idp);
            if (!Validate::isLoadedObject($p)) {
                $out .= $this->displayError('No existe el producto '.$idp.'.');
            } else {
                list($ok, $rep, $mal) = $this->cargar($idp, Tools::getValue('vc_codigos'));
                $out .= $this->displayConfirmation($ok.' códigos añadidos al producto '.$idp.($rep ? ', '.$rep.' ya estaban' : '').($mal ? ', '.$mal.' líneas no eran códigos' : '').'.');
            }
        }
        if (Tools::isSubmit('submitValivanAjustes')) {
            Configuration::updateValue('VALIVAN_CODIGOS_AVISO', max(0, (int)Tools::getValue('vc_aviso')));
            Configuration::updateValue('VALIVAN_CODIGOS_COPIA', (int)Tools::getValue('vc_copia') ? 1 : 0);
            Configuration::updateValue('VALIVAN_CODIGOS_SIEMPRE', (int)Tools::getValue('vc_siempre') ? 1 : 0);
            $out .= $this->displayConfirmation('Ajustes guardados.');
        }
        $action = AdminController::$currentIndex.'&configure='.$this->name.'&token='.Tools::getAdminTokenLite('AdminModules');
        $id_lang = (int)$this->context->language->id;
        $out .= '<div class="panel"><div class="panel-heading"><i class="icon-key"></i> Códigos cargados</div>';
        $rows = Db::getInstance()->executeS('SELECT id_product, COUNT(*) AS total, SUM(id_order=0) AS libres FROM '.$this->t().' GROUP BY id_product');
        if ($rows) {
            $out .= '<table class="table"><thead><tr><th>Producto</th><th>Total</th><th>Libres</th><th>Entregados</th></tr></thead><tbody>';
            foreach ($rows as $r) {
                $p = new Product((int)$r['id_product'], false, $id_lang);
                $out .= '<tr><td>'.(int)$r['id_product'].' · '.Tools::safeOutput($p->name).'</td><td>'.(int)$r['total'].'</td><td><b>'.(int)$r['libres']
                    .'</b></td><td>'.((int)$r['total'] - (int)$r['libres']).'</td></tr>';
            }
            $out .= '</tbody></table>';
        } else {
            $out .= '<p>Todavía no hay códigos. Cárgalos abajo.</p>';
        }
        $last = Db::getInstance()->executeS('SELECT c.codigo, c.id_order, c.date_add, o.reference FROM '.$this->t().' c LEFT JOIN `'._DB_PREFIX_
            .'orders` o ON o.id_order = c.id_order WHERE c.id_order > 0 ORDER BY c.date_add DESC, c.id_codigo DESC LIMIT 15');
        if ($last) {
            $out .= '<h4>Últimos entregados</h4><table class="table"><thead><tr><th>Fecha</th><th>Pedido</th><th>Código</th></tr></thead><tbody>';
            foreach ($last as $r) {
                $out .= '<tr><td>'.Tools::safeOutput($r['date_add']).'</td><td>'.(int)$r['id_order'].' · '.Tools::safeOutput($r['reference']).'</td><td><code>'
                    .Tools::safeOutput($r['codigo']).'</code></td></tr>';
            }
            $out .= '</tbody></table>';
        }
        $out .= '</div>';
        $out .= '<form method="post" action="'.Tools::safeOutput($action).'" class="defaultForm form-horizontal"><div class="panel">'
            .'<div class="panel-heading"><i class="icon-plus"></i> Cargar códigos</div>'
            .'<div class="form-group"><label class="control-label col-lg-3">Id del producto</label><div class="col-lg-3">'
            .'<input type="text" name="vc_product" id="vc_product" value=""/></div></div>'
            .'<div class="form-group"><label class="control-label col-lg-3">Códigos (uno por línea)</label><div class="col-lg-9">'
            .'<textarea name="vc_codigos" id="vc_codigos" rows="10" placeholder="TIM-XXXX-XXXX-XXXX-XXXX"></textarea>'
            .'<p class="help-block">Los repetidos y las líneas que no son códigos se saltan.</p></div></div>'
            .'<div class="panel-footer"><button type="submit" name="submitValivanCodigos" class="btn btn-default pull-right"><i class="process-icon-save"></i> Cargar</button></div>'
            .'</div></form>';
        $out .= '<form method="post" action="'.Tools::safeOutput($action).'" class="defaultForm form-horizontal"><div class="panel">'
            .'<div class="panel-heading"><i class="icon-cogs"></i> Ajustes</div>'
            .'<div class="form-group"><label class="control-label col-lg-3">Avisarme cuando queden</label><div class="col-lg-2">'
            .'<input type="text" name="vc_aviso" value="'.(int)Configuration::get('VALIVAN_CODIGOS_AVISO').'"/></div>'
            .'<div class="col-lg-4"><p class="help-block">códigos libres (y también con 10, 5 y 0)</p></div></div>'
            .'<div class="form-group"><label class="control-label col-lg-3">Copia a la tienda</label><div class="col-lg-9"><label>'
            .'<input type="checkbox" name="vc_copia" value="1"'.((int)Configuration::get('VALIVAN_CODIGOS_COPIA') ? ' checked="checked"' : '').'/> '
            .'Recibir una copia oculta de cada correo con códigos</label></div></div>'
            .'<div class="form-group"><label class="control-label col-lg-3">Correo al cliente</label><div class="col-lg-9"><label>'
            .'<input type="checkbox" name="vc_siempre" value="1"'.((int)Configuration::get('VALIVAN_CODIGOS_SIEMPRE') ? ' checked="checked"' : '').'/> '
            .'Mandarlo siempre</label><p class="help-block">Sin marcar: si paga en el momento, el código y su instalador salen en la página '
            .'de confirmación (y en Mis pedidos), sin correo. Si el pago llega después (transferencia, lo marcas tú...), se manda por correo.</p></div></div>'
            .'<div class="panel-footer"><button type="submit" name="submitValivanAjustes" class="btn btn-default pull-right"><i class="process-icon-save"></i> Guardar</button></div>'
            .'</div></form>';
        return $out;
    }
}
