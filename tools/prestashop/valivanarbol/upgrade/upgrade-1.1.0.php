<?php
// upgrade-1.1.0.php: el aviso de la portada, arriba del todo (encima de la foto grande) en vez de al final
if (!defined('_PS_VERSION_')) {
    exit;
}

function upgrade_module_1_1_0($module)
{
    $module->unregisterHook('displayHome');
    return $module->ponerAviso();
}
