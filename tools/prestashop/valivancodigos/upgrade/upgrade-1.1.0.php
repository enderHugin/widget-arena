<?php
if (!defined('_PS_VERSION_')) {
    exit;
}

/** 1.1.0: el correo y el pedido llevan el instalador de Windows y "Canjear codigo" (no cambia la tabla). */
function upgrade_module_1_1_0($module)
{
    return true;
}
