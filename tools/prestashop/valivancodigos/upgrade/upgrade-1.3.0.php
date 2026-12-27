<?php
// upgrade-1.3.0.php: "quiero", un enlace que pone el widget en el carrito y va directo a pagar (no hay nada que migrar)
if (!defined('_PS_VERSION_')) {
    exit;
}

function upgrade_module_1_3_0($module)
{
    return true;
}
