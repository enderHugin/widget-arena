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
class Link { function getAdminLink($c) { return 'index.php?controller='.$c.'&token=abc'; } }
class Context { static $c; public $language; public $link; static function getContext() { if (!self::$c) { self::$c = new Context(); self::$c->language = (object)array('id' => 1); self::$c->link = new Link(); } return self::$c; } }
class Mail { static $fail = false; static function Send($id_lang, $tpl, $subj, $vars, $to, $toName = null, $from = null, $fromName = null, $att = null, $smtp = null, $path = null, $die = false, $id_shop = null, $bcc = null) {
    if (!file_exists($path.Language::getIsoById($id_lang).'/'.$tpl.'.html')) { throw new Exception('falta la plantilla '.$tpl); }
    $GLOBALS['MAILS'][] = array('lang' => $id_lang, 'tpl' => $tpl, 'subj' => $subj, 'vars' => $vars, 'to' => $to, 'bcc' => $bcc); return !self::$fail; } }
class Customer { public $id, $firstname = 'Ana', $lastname = 'Pérez', $email = 'ana@example.com'; function __construct($id) { $this->id = $id; } }
class Product { public $id, $name; function __construct($id, $full = false, $lang = null) { $this->id = in_array($id, array(50, 51)) ? $id : 0; $this->name = $id == 50 ? 'Tim en tu escritorio' : 'Otro widget'; } }
class OrderState { public $id = 1, $logable, $paid; function __construct($l, $p) { $this->logable = $l; $this->paid = $p; } }
class Order {
    static $db = array(); static $langs = array(); public $id, $id_customer = 7, $id_lang = 1, $id_shop = 1;
    function __construct($id) { if (isset(self::$db[$id])) { $this->id = $id; } if (isset(self::$langs[$id])) { $this->id_lang = self::$langs[$id]; } }
    function getProducts() { return self::$db[$this->id]; }
    function getUniqReference() { return 'REF'.$this->id; }
}
function cm() { return array_values(array_filter($GLOBALS['MAILS'], function ($x) { return $x['tpl'] == 'valivan_codigo'; })); }
function av() { return array_values(array_filter($GLOBALS['MAILS'], function ($x) { return $x['tpl'] == 'valivan_aviso'; })); }
function ok($c, $m) { if (!$c) { echo "FALLA: $m\n"; exit(1); } echo "ok   $m\n"; }

require dirname(__FILE__).'/valivancodigos/valivancodigos.php';
$m = new ValivanCodigos();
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
ok(strpos($cm[0]['vars']['{codigos_html}'], 'dl/instalar-tim.cmd') !== false && strpos($cm[0]['vars']['{codigos_txt}'], 'instalar-tim.cmd') !== false, 'el correo lleva el instalador de ese widget');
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
ok(strpos($h, 'TIM-AAAA-BBBB-CCCC-DDD1') !== false && strpos($h, 'Canjear c') !== false && strpos($h, 'instalar-tim.cmd') !== false, 'detalle del pedido en la cuenta: el codigo y como se usa');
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
echo "FIN OK\n";
