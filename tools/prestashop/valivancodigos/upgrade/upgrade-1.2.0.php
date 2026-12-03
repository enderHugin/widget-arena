<?php
// upgrade-1.2.0.php: descarga del instalador con el codigo dentro; correo solo si el pago se confirma despues
if (!defined('_PS_VERSION_')) {
    exit;
}

function upgrade_module_1_2_0($module)
{
    return Configuration::updateValue('VALIVAN_CODIGOS_SIEMPRE', 0);
}
