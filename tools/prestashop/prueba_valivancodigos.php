<?php
// prueba.php - prueba del modulo valivancodigos con imitaciones minimas de PrestaShop 1.6 (SQLite en memoria)
define('_PS_VERSION_', '1.6.1.24');
define('_DB_PREFIX_', 'ps_');
define('_MYSQL_ENGINE_', 'InnoDB');
$GLOBALS['MAILS'] = array();
$GLOBALS['LOGS'] = array();
$GLOBALS['CONF'] = array('PS_SHOP_EMAIL' => 'tienda@valivan.test', 'PS_LANG_DEFAULT' => 1);

class Db {
    static $i; public $pdo; private $aff = 0;
    static function getInstance() { if (!self::$i) { self::$i = new Db(); } return self::$i; }
    function __construct() {
        $this->pdo = new PDO('sqlite::memory:'); $this->pdo->setAttribute(PDO::ATTR_ERRMODE, PDO::ERRMODE_EXCEPTION);
        $this->pdo->exec('CREATE TABLE ps_orders (id_order INTEGER PRIMARY KEY, reference TEXT)');
    }
    private function fix($sql) {
        if (stripos($sql, 'CREATE TABLE') !== false) {
            return 'CREATE TABLE IF NOT EXISTS ps_valivan_codigos (id_codigo INTEGER PRIMARY KEY AUTOINCREMENT, id_product INTEGER NOT NULL, '
                .'codigo TEXT NOT NULL UNIQUE, id_order INTEGER NOT NULL DEFAULT 0, date_add TEXT NULL)';
        }
        return $sql;
    }
    function execute($sql) { $this->aff = $this->pdo->exec($this->fix($sql)); return true; }
    function Affected_Rows() { return $this->aff; }
    function executeS($sql) { return $this->pdo->query($sql)->fetchAll(PDO::FETCH_ASSOC); }
    function getRow($sql) { $r = $this->pdo->query(rtrim($sql, " ;").' LIMIT 1')->fetch(PDO::FETCH_ASSOC); return $r ? $r : false; }
    function getValue($sql) { $r = $this->pdo->query($sql)->fetch(PDO::FETCH_NUM); return $r ? $r[0] : false; }
    function insert($t, $data) {
        $k = array_keys($data); $v = array();
        foreach ($data as $x) { $v[] = "'".$x."'"; }
        return $this->pdo->exec('INSERT INTO ps_'.$t.' ('.implode(',', $k).') VALUES ('.implode(',', $v).')') == 1;
    }
}
function pSQL($s) { return str_replace("'", "''", (string)$s); }
class Module { public $context; function __construct() { $this->context = Context::getContext(); }
    function install() { return true; } function uninstall() { return true; } function registerHook($h) { $GLOBALS['HOOKS'][] = $h; return true; }
    function displayConfirmation($t) { return '<ok>'.$t.'</ok>'; } function displayError($t) { return '<err>'.$t.'</err>'; } }
class Configuration { static function get($k) { return isset($GLOBALS['CONF'][$k]) ? $GLOBALS['CONF'][$k] : false; }
    static function updateValue($k, $v) { $GLOBALS['CONF'][$k] = $v; return true; } static function deleteByName($k) { unset($GLOBALS['CONF'][$k]); return true; } }
class Validate { static function isLoadedObject($o) { return is_object($o) && !empty($o->id); } }
class Tools { static function safeOutput($s) { return htmlspecialchars((string)$s, ENT_QUOTES, 'UTF-8'); }
    static function getValue($k, $d = false) { return isset($_POST[$k]) ? $_POST[$k] : (isset($_GET[$k]) ? $_GET[$k] : $d); }
    static function isSubmit($k) { return isset($_POST[$k]) || isset($_GET[$k]); } static function getAdminTokenLite($c) { return 'tok'; } }
class AdminController { static $currentIndex = 'index.php?controller=AdminModules'; }
class PrestaShopLogger { static function addLog($m, $s = 1) { $GLOBALS['LOGS'][] = array($s, $m); } }
class Language { static function getIsoById($i) { return $i == 2 ? 'fr' : 'es'; } static function getIdByIso($iso) { return $iso == 'es' ? 1 : 0; } }
class Link { function getAdminLink($c) { return 'index.php?controller='.$c.'&token=abc'; }
    function getModuleLink($m, $c, $p = array(), $ssl = null) { return 'https://tienda.test/module/'.$m.'/'.$c.'?'.http_build_query($p); } }
class FrontController {} class ModuleFrontController extends FrontController {}
class Context { static $c; public $language; public $link; public $controller; public $customer; static function getContext() { if (!self::$c) { self::$c = new Context(); self::$c->language = (object)array('id' => 1); self::$c->link = new Link(); } return self::$c; } }
class Mail { static $fail = false; static function Send($id_lang, $tpl, $subj, $vars, $to, $toName = null, $from = null, $fromName = null, $att = null, $smtp = null, $path = null, $die = false, $id_shop = null, $bcc = null) {
    if (!file_exists($path.Language::getIsoById($id_lang).'/'.$tpl.'.html')) { throw new Exception('falta la plantilla '.$tpl); }
    $GLOBALS['MAILS'][] = array('lang' => $id_lang, 'tpl' => $tpl, 'subj' => $subj, 'vars' => $vars, 'to' => $to, 'bcc' => $bcc); return !self::$fail; } }
class Customer { public $id, $firstname = 'Ana', $lastname = 'Pérez', $email = 'ana@example.com'; function __construct($id) { $this->id = $id; } }
class Product { public $id, $name, $active = 1, $available_for_order = 1; function __construct($id, $full = false, $lang = null, $shop = null) { $this->id = in_array($id, array(50, 51)) ? $id : 0; $this->name = $id == 50 ? 'Tim en tu escritorio' : 'Otro widget'; } }
class OrderState { public $id = 1, $logable, $paid; function __construct($l, $p) { $this->logable = $l; $this->paid = $p; } }
class Order {
    static $db = array(); static $langs = array(); public $id, $id_customer = 7, $id_lang = 1, $id_shop = 1, $secure_key = '';
    function __construct($id) { if (isset(self::$db[$id])) { $this->id = $id; $this->secure_key = md5('clave'.$id); } if (isset(self::$langs[$id])) { $this->id_lang = self::$langs[$id]; } }
    function getProducts() { return self::$db[$this->id]; }
    function getUniqReference() { return 'REF'.$this->id; }
}
function cm() { return array_values(array_filter($GLOBALS['MAILS'], function ($x) { return $x['tpl'] == 'valivan_codigo'; })); }
function av() { return array_values(array_filter($GLOBALS['MAILS'], function ($x) { return $x['tpl'] == 'valivan_aviso'; })); }
function ok($c, $m) { if (!$c) { echo "FALLA: $m\n"; exit(1); } echo "ok   $m\n"; }

require dirname(__FILE__).'/valivancodigos/valivancodigos.php';
// el instalador publicado (imitado): .cmd con CRLF y el script de PowerShell detras de ##PS##
$GLOBALS['WEB'] = ":: install-windows.cmd\r\n@echo off\r\nrem py-installer\r\ntitle Instalar Tim\r\npowershell ...\r\nexit /b %PYI_RC%\r\n##PS##\r\n# script\r\n";
$GLOBALS['BAJADAS'] = array();
class VcPrueba extends ValivanCodigos { protected function bajar($u) { $GLOBALS['BAJADAS'][] = $u; return $GLOBALS['WEB']; } }
define('_PS_CACHE_DIR_', sys_get_temp_dir().'/vc_prueba_'.getmypid().'/');
$m = new VcPrueba();
ok($m->install() && in_array('actionOrderStatusPostUpdate', $GLOBALS['HOOKS']), 'se instala (tabla y ganchos)');
$csv = "TIM-AAAA-BBBB-CCCC-DDD1\r\nTIM-AAAA-BBBB-CCCC-DDD2\nTIM-AAAA-BBBB-CCCC-DDD3\nTIM-AAAA-BBBB-CCCC-DDD4\nTIM-AAAA-BBBB-CCCC-DDD5\nTIM-AAAA-BBBB-CCCC-DDD6\nbasura\n\ntim-aaaa-bbbb-cccc-ddd1\n";
$r = $m->cargar(50, $csv);
ok($r == array(6, 1, 1), 'carga: 6 nuevos, 1 repetido (sin distinguir mayusculas), 1 linea que no es codigo');
Order::$db = array(
    101 => array(array('product_id' => 50, 'product_name' => 'Tim en tu escritorio', 'product_quantity' => 1)),
    102 => array(array('product_id' => 50, 'product_name' => 'Tim en tu escritorio', 'product_quantity' => 2), array('product_id' => 9, 'product_name' => 'DVD', 'product_quantity' => 1)),
    103 => array(array('product_id' => 9, 'product_name' => 'DVD', 'product_quantity' => 1)),
    104 => array(array('product_id' => 50, 'product_name' => 'Tim en tu escritorio', 'product_quantity' => 4)),
    105 => array(array('product_id' => 50, 'product_name' => 'Tim en tu escritorio', 'product_quantity' => 1)),
);
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(0, 0), 'id_order' => 101));
ok(!$m->codigosDelPedido(101) && !$GLOBALS['MAILS'], 'en espera de pago: nada');
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 101));
$c = $m->codigosDelPedido(101);
ok(count($c) == 1 && $c[0]['codigo'] == 'TIM-AAAA-BBBB-CCCC-DDD1', 'pagado: le toca el primer codigo libre');
$cm = cm();
$u = 'https://tienda.test/module/valivancodigos/descarga?pedido=101&clave='.md5('clave101').'&n=0';
ok(strpos($cm[0]['vars']['{codigos_html}'], htmlspecialchars($u)) !== false && strpos($cm[0]['vars']['{codigos_txt}'], $u) !== false, 'el correo lleva la descarga del instalador con su codigo dentro');
ok(count($cm) == 1 && $cm[0]['to'] == 'ana@example.com' && strpos($cm[0]['vars']['{codigos_txt}'], 'TIM-AAAA-BBBB-CCCC-DDD1') !== false && $cm[0]['bcc'] == 'tienda@valivan.test',
   'correo al cliente con su codigo (y copia oculta a la tienda)');
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 0), 'id_order' => 101));
ok(count($m->codigosDelPedido(101)) == 1 && count(cm()) == 1, 'otro estado pagado (enviado): no repite codigo ni correo');
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 102));
$cm = cm();
ok(count($m->codigosDelPedido(102)) == 2 && count($cm) == 2 && substr_count($cm[1]['vars']['{codigos_txt}'], "Instalador para Windows") == 2, 'dos unidades: dos codigos en un correo');
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 103));
ok(!$m->codigosDelPedido(103) && count(cm()) == 2, 'un pedido sin widgets: nada');
$GLOBALS['CONF']['VALIVAN_CODIGOS_AVISO'] = 2;
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 104));
$avisos = av(); $f = end($avisos);
ok(strpos($avisos[0]['subj'], 'Quedan 5') === 0, 'aviso al quedar 5');
ok(count($m->codigosDelPedido(104)) == 3 && strpos($f['subj'], 'Faltan') === 0 && $f['to'] == 'tienda@valivan.test',
   'pide 4 y quedan 3: le da 3 y avisa a la tienda de que faltan');
$m->cargar(50, "TIM-AAAA-BBBB-CCCC-DDD7\nTIM-AAAA-BBBB-CCCC-DDD8\nTIM-AAAA-BBBB-CCCC-DDD9\n");
$_GET = array('vc_pedido' => 104, 'vc_accion' => 'entregar');
$html = $m->getContent();
$_GET = array();
ok(count($m->codigosDelPedido(104)) == 4 && strpos($html, '<ok>1 c') !== false, '"Entregar ahora" en la ficha completa el pedido');
$before = count($GLOBALS['MAILS']);
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 105));
$last = end($GLOBALS['MAILS']);
ok($m->libres(50) == 1 && count($GLOBALS['MAILS']) == $before + 1, 'quedan 1 libre');
$GLOBALS['CONF']['VALIVAN_CODIGOS_AVISO'] = 1;
Order::$db[106] = array(array('product_id' => 50, 'product_name' => 'Tim en tu escritorio', 'product_quantity' => 1));
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 106));
$last = end($GLOBALS['MAILS']);
ok($m->libres(50) == 0 && $last['tpl'] == 'valivan_aviso' && strpos($last['subj'], 'Quedan 0') === 0, 'al gastarse el ultimo, aviso de que quedan 0');
// ganchos de pantalla
$o = new Order(101);
$h = $m->hookDisplayOrderDetail(array('order' => $o));
ok(strpos($h, 'TIM-AAAA-BBBB-CCCC-DDD1') !== false && strpos($h, 'Canjear c') !== false && strpos($h, 'descarga?pedido=101') !== false && strpos($h, 'Ya lleva tu c') !== false,
   'detalle del pedido en la cuenta: el codigo, la descarga con el codigo dentro y como se usa');
ok(strpos($m->hookDisplayOrderConfirmation(array('objOrder' => $o)), 'TIM-AAAA') !== false, 'confirmacion (pago con tarjeta): el codigo');
Order::$db[107] = array(array('product_id' => 50, 'product_name' => 'Tim en tu escritorio', 'product_quantity' => 1));
ok(strpos($m->hookDisplayOrderConfirmation(array('objOrder' => new Order(107))), 'te llegar') !== false, 'confirmacion (transferencia): el codigo llegara por correo');
ok($m->hookDisplayOrderConfirmation(array('objOrder' => new Order(103))) === '', 'confirmacion de un pedido sin widgets: nada');
ok(strpos($m->hookDisplayAdminOrder(array('id_order' => 101)), 'Reenviar') !== false && strpos($m->hookDisplayAdminOrder(array('id_order' => 107)), 'Entregar ahora') !== false
   && $m->hookDisplayAdminOrder(array('id_order' => 103)) === '', 'ficha del pedido en el panel: codigos y reenviar / entregar');
$n = count($GLOBALS['MAILS']);
$_GET = array('vc_pedido' => 101, 'vc_accion' => 'reenviar'); $html = $m->getContent(); $_GET = array();
ok(count($GLOBALS['MAILS']) == $n + 1 && strpos($html, 'reenviado') !== false, 'reenviar el correo');
// un correo que falla no rompe el pedido
Mail::$fail = true; $m->cargar(50, "TIM-ZZZZ-BBBB-CCCC-DDD1\n");
Order::$db[108] = array(array('product_id' => 50, 'product_name' => 'Tim', 'product_quantity' => 1));
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 108));
ok(count($m->codigosDelPedido(108)) == 1 && count($GLOBALS['LOGS']) > 0, 'si el correo falla, el codigo queda en el pedido y se anota en el registro');
Mail::$fail = false;
// cliente en otro idioma sin plantilla: en espanol
Order::$db[109] = array(array('product_id' => 50, 'product_name' => 'Tim', 'product_quantity' => 1)); $m->cargar(50, "TIM-ZZZZ-BBBB-CCCC-DDD2\n");
Order::$langs[109] = 2;
$m->entregar(109);
$last = end($GLOBALS['MAILS']);
ok($last['lang'] == 1, 'cliente con un idioma sin plantilla: el correo va en espanol');
$html = $m->getContent();
ok(strpos($html, 'Tim en tu escritorio') !== false && strpos($html, 'name="vc_codigos"') !== false, 'pagina de configuracion: tabla y formulario');
$_POST = array('submitValivanCodigos' => 1, 'vc_product' => 999, 'vc_codigos' => 'TIM-QQQQ-BBBB-CCCC-DDD1'); $html = $m->getContent(); $_POST = array();
ok(strpos($html, '<err>No existe') !== false, 'no deja cargar codigos a un producto que no existe');
// ---- el instalador con el codigo dentro
$cmd = ValivanCodigos::personalizar($GLOBALS['WEB'], 'TIM-AAAA-BBBB-CCCC-DDD1');
ok(strpos($cmd, "@echo off\r\nset \"WA_CODIGO=TIM-AAAA-BBBB-CCCC-DDD1\"\r\nrem py-installer") !== false && strlen($cmd) == strlen($GLOBALS['WEB']) + strlen("set \"WA_CODIGO=TIM-AAAA-BBBB-CCCC-DDD1\"\r\n"),
   'personalizar: una linea set justo despues de @echo off (CRLF), lo demas igual');
ok(ValivanCodigos::personalizar($GLOBALS['WEB'], 'TIM-AAAA"&calc&"') === false && ValivanCodigos::personalizar('<html>error</html>', 'TIM-AAAA-BBBB-CCCC-DDD1') === false,
   'personalizar: nada que no sea un codigo, ni algo que no sea el instalador');
$GLOBALS['BAJADAS'] = array();
$r = $m->descargaPara(101, md5('clave101'), 0);
ok($r['nombre'] == 'Instalar Tim.cmd' && strpos($r['datos'], 'set "WA_CODIGO=TIM-AAAA-BBBB-CCCC-DDD1"') !== false
   && $GLOBALS['BAJADAS'] == array('https://enderhugin.github.io/widget-arena/dl/instalar-tim.cmd'), 'descarga: el instalador de Tim con su codigo');
$m->descargaPara(101, md5('clave101'), 0);
ok(count($GLOBALS['BAJADAS']) == 1, 'el instalador publicado se guarda un rato (no se baja en cada descarga)');
ok($m->descargaPara(101, md5('otra'), 0) === false && $m->descargaPara(101, '', 0) === false && $m->descargaPara(101, md5('clave101'), 1) === false
   && $m->descargaPara(999, md5('clave999'), 0) === false, 'descarga: con otra clave, sin clave, otro numero o un pedido que no existe, nada');
$r2 = $m->descargaPara(102, md5('clave102'), 1);
$c102 = $m->codigosDelPedido(102);
ok($r2['nombre'] == 'Instalar Tim 2.cmd' && strpos($r2['datos'], $c102[1]['codigo']) !== false, 'dos unidades: un instalador por codigo');
array_map('unlink', glob(_PS_CACHE_DIR_.'valivancodigos/*')); $GLOBALS['WEB'] = false;
$r3 = $m->descargaPara(101, md5('clave101'), 0);
ok(isset($r3['url']) && $r3['url'] == 'https://enderhugin.github.io/widget-arena/dl/instalar-tim.cmd', 'si la web no contesta y no hay nada guardado: el instalador normal (pide el codigo)');
// ---- correo: pagando en el momento (el propio cliente, en la tienda) no hace falta
$GLOBALS['WEB'] = "@echo off\r\n##PS##\r\n";
$m->cargar(50, "TIM-CAJA-BBBB-CCCC-DDD1\nTIM-CAJA-BBBB-CCCC-DDD2\nTIM-CAJA-BBBB-CCCC-DDD3\n");
$ctx = Context::getContext(); $ctx->controller = new ModuleFrontController(); $ctx->customer = new Customer(7);
Order::$db[110] = array(array('product_id' => 50, 'product_name' => 'Tim', 'product_quantity' => 1));
$n = count(cm());
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 110));
ok(count($m->codigosDelPedido(110)) == 1 && count(cm()) == $n, 'pagando en el momento: codigo sin correo (lo ve en la confirmacion)');
ok(strpos($m->hookDisplayOrderConfirmation(array('objOrder' => new Order(110))), 'descarga?pedido=110') !== false, 'y la confirmacion le da la descarga');
$ctx->customer = new Customer(0);
Order::$db[111] = Order::$db[110];
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 111));
ok(count(cm()) == $n + 1, 'pago avisado por el banco (sin el cliente delante): correo');
$ctx->controller = null; $ctx->customer = null;
$GLOBALS['CONF']['VALIVAN_CODIGOS_SIEMPRE'] = 1; $ctx->controller = new ModuleFrontController(); $ctx->customer = new Customer(7);
Order::$db[112] = Order::$db[110];
$m->hookActionOrderStatusPostUpdate(array('newOrderStatus' => new OrderState(1, 1), 'id_order' => 112));
ok(count(cm()) == $n + 2, 'con "mandarlo siempre": correo tambien al pagar en el momento');
$ctx->controller = null; $ctx->customer = null; $GLOBALS['CONF']['VALIVAN_CODIGOS_SIEMPRE'] = 0;
$_POST = array('submitValivanAjustes' => 1, 'vc_aviso' => 20, 'vc_copia' => 1, 'vc_siempre' => 1); $m->getContent(); $_POST = array();
ok((int)Configuration::get('VALIVAN_CODIGOS_SIEMPRE') === 1 && strpos($m->getContent(), 'name="vc_siempre"') !== false, 'ajuste "mandarlo siempre" en la configuracion');
// ---- comprar con un clic (1.3.0)
class CarritoFalso { public $id = 0; public $l = array(); function add() { $this->id = 9; return true; }
    function getProducts($r = false) { return $this->l; } function updateQty($n, $id) { $this->l[] = array('id_product' => $id, 'cart_quantity' => $n); return true; } }
class GalletaFalsa { public $id_cart = 0; public $escrita = 0; function write() { $this->escrita++; } }
$ctx->cart = new CarritoFalso(); $ctx->cookie = new GalletaFalsa(); $ctx->shop = (object)array('id' => 1);
$m->cargar(50, "TIM-QUXE-BBBB-CCCC-DDD1");
ok($m->productoDePrefijo('tim') == 50 && $m->productoDePrefijo("x' OR 1=1 --") == 0 && $m->productoDePrefijo('') == 0, 'quiero: tim es su producto, y nada mas');
ok($m->ponerEnCarrito(50) && $ctx->cookie->id_cart == 9 && $ctx->cookie->escrita == 1 && count($ctx->cart->l) == 1, 'quiero: crea el carrito y pone uno');
ok($m->ponerEnCarrito(50) && count($ctx->cart->l) == 1, 'quiero: si ya estaba, no pone otro');
ok($m->ponerEnCarrito(999) === false, 'quiero: un producto que no existe, no');
array_map('unlink', glob(_PS_CACHE_DIR_.'valivancodigos/*')); @rmdir(_PS_CACHE_DIR_.'valivancodigos'); @rmdir(_PS_CACHE_DIR_);
echo "FIN OK\n";
