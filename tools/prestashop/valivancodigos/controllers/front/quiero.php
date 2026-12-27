<?php
/**
 * quiero.php - Comprar un widget con un solo clic: lo pone en el carrito (si no estaba) y va directo a pagar.
 * index.php?fc=module&module=valivancodigos&controller=quiero&producto=tim
 * Solo vale para productos con codigos libres de ese prefijo (TIM-...), asi que no sirve para meter otra cosa en el carrito.
 */
if (!defined('_PS_VERSION_')) {
    exit;
}

class ValivanCodigosQuieroModuleFrontController extends ModuleFrontController
{
    public $ssl = true;

    public function initContent()
    {
        $destino = 'index.php';
        try {
            $id = $this->module->productoDePrefijo((string)Tools::getValue('producto', 'tim'));
            if ($id) {
                $destino = $this->context->link->getProductLink((int)$id);          // si algo falla, al menos la ficha
                if ($this->module->ponerEnCarrito((int)$id)) {
                    $destino = $this->context->link->getPageLink('order', true);
                }
            }
        } catch (Exception $e) {
            PrestaShopLogger::addLog('valivancodigos: quiero: '.$e->getMessage(), 3, null, null, null, true);
        }
        header('X-Robots-Tag: noindex, nofollow');
        header('Cache-Control: private, no-store, max-age=0');
        Tools::redirect($destino);
    }
}
