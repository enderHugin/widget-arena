<?php
// prueba_valivanarbol.php - Prueba del modulo valivanarbol con una tienda simulada: php prueba_valivanarbol.php [pagina|windows|mac|linux]
define('_PS_VERSION_', '1.6.1.24'); define('_PS_MODULE_DIR_', __DIR__.'/');
define('_DB_PREFIX_', 'ps_'); $GLOBALS['C'] = array(); date_default_timezone_set('Europe/Madrid');
function pSQL($s) { return addslashes($s); }
class Db { static $i; public $t = array(); public $hay = false; static function getInstance() { if (!self::$i) { self::$i = new Db(); } return self::$i; }
    function execute($q) { if (strpos($q, 'CREATE TABLE') === 0) { return $this->hay = true; } if (!$this->hay || !preg_match("/VALUES \\('([\\d-]+)', '(\\w+)', 1\\) ON DUPLICATE KEY/", $q, $m)) { return false; } $k = $m[1].'|'.$m[2]; $this->t[$k] = isset($this->t[$k]) ? $this->t[$k] + 1 : 1; return true; }
    function executeS($q) { krsort($this->t); $r = array(); foreach ($this->t as $k => $n) { list($d, $w) = explode('|', $k); $r[] = array('dia' => $d, 'que' => $w, 'n' => $n); } return $r; } }
class Ck { function write() {} }
class Module { public $context; protected $_path = '/modules/valivanarbol/'; public $hooks = array();
    function __construct() { $this->context = Context::getContext(); } function install() { return true; } function uninstall() { return true; } function updatePosition($a, $b, $c) { return true; }
    function registerHook($h) { $this->hooks[] = $h; return true; } function getLocalPath() { return __DIR__.'/valivanarbol/'; } function getPathUri() { return $this->_path; } function displayConfirmation($t) { return $t; } }
class L { function getModuleLink($m, $c, $p = array(), $s = null) { return 'https://valivan.shop/arbol'.($p ? '?'.http_build_query($p) : ''); } function getPageLink($c, $s = null) { return 'https://valivan.shop/'; } }
class Hook { static function getIdByName($n) { return 5; } }
class Context { public $cookie; public $link; static $i; static function getContext() { if (!self::$i) { self::$i = new Context(); self::$i->link = new L(); self::$i->cookie = new Ck(); } return self::$i; } }
class Configuration { static function updateValue($k, $v) { $GLOBALS['C'][$k] = $v; return true; } static function updateGlobalValue($k, $v) { return self::updateValue($k, $v); } static function get($k) { return isset($GLOBALS['C'][$k]) ? $GLOBALS['C'][$k] : false; } static function getGlobalValue($k) { return self::get($k); } static function deleteByName($k) { unset($GLOBALS['C'][$k]); return true; } }
class Tools { static function strlen($s) { return strlen($s); } static function getValue($k, $d = false) { return isset($_GET[$k]) ? $_GET[$k] : $d; } static function isSubmit($k) { return isset($_POST[$k]); } static function safeOutput($s) { return htmlspecialchars($s, ENT_QUOTES, 'UTF-8'); } static function strtoupper($s) { return strtoupper($s); } static function ucfirst($s) { return ucfirst($s); }
    static function getShopDomainSsl($h = false) { return 'https://valivan.shop'; } static function file_get_contents($f) { return file_get_contents($f); } static function redirect($u) { echo 'REDIRIGE '.$u; exit; } }
class ModuleFrontController { public $module, $context; function __construct() { $this->context = Context::getContext(); } }
class PrestaShopLogger { static function addLog($t) { fwrite(STDERR, $t."\n"); } }
require __DIR__.'/valivanarbol/valivanarbol.php'; require __DIR__.'/valivanarbol/controllers/front/arbol.php';
function ok($c, $t) { if (!$c) { echo "MAL $t\n"; exit(1); } echo "ok  $t\n"; }
$m = new ValivanArbol();
if (isset($argv[1])) { if ($argv[1] != 'pagina') { $_GET['descarga'] = $argv[1]; } $c = new ValivanArbolArbolModuleFrontController(); $c->module = $m; $c->initContent(); }
ok($m->install() && in_array('moduleRoutes', $m->hooks) && in_array('displayTopColumn', $m->hooks), 'se instala');
$r = $m->hookModuleRoutes(array()); ok($r['module-valivanarbol-arbol']['rule'] === 'arbol', 'valivan.shop/arbol');
ok(ValivanArbol::enTemporada(mktime(12, 0, 0, 12, 28, 2026)) && ValivanArbol::enTemporada(mktime(23, 0, 0, 1, 6, 2027)) && !ValivanArbol::enTemporada(mktime(1, 0, 0, 1, 7, 2027)) && !ValivanArbol::enTemporada(mktime(1, 0, 0, 11, 30, 2026)), 'el aviso, del 1 de diciembre al 6 de enero');
$m->contar('windows'); $m->contar('windows'); ok(strpos($m->getContent(), 'Windows: <strong>2</strong>') !== false, 'cuenta descargas');
ok(strpos($m->hookDisplayTopColumn(array()), 'https://valivan.shop/arbol') !== false || !ValivanArbol::enTemporada(), 'el aviso lleva a la pagina');
$_POST = array('submitValivanArbol' => 1); $m->getContent(); ok($m->hookDisplayTopColumn(array()) === '', 'el aviso se puede quitar');
$ch = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0 Safari/537.36';
ok(ValivanArbol::esPersona($ch) && !ValivanArbol::esPersona('Mozilla/5.0') && !ValivanArbol::esPersona('Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)'), 'personas y buscadores');
$c = new ValivanArbolArbolModuleFrontController(); $c->module = $m; $v = new ReflectionMethod($c, 'visita'); $v->setAccessible(true); $_SERVER['HTTP_USER_AGENT'] = $ch; $_SERVER['REQUEST_METHOD'] = 'GET'; $_GET['de'] = 'github';
$v->invoke($c); $v->invoke($c); $m->contar('inst_windows'); $m->contar('inst_mac'); $q = $m->cuentas();
ok($q['total'] == array('visita' => 1, 'github' => 1, 'descarga' => 2, 'instalado' => 2) && $q[date('Y-m-d')] == $q['total'], 'visitas (una por dia), descargas y arboles puestos');
ok(strpos($m->getContent(), '<td><strong>Total</strong></td><td>1</td><td>1</td><td>2</td><td>2</td>') !== false, 'la tabla');
echo "FIN OK\n";
