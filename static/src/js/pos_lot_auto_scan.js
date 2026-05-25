/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { _t } from "@web/core/l10n/translation";
import { useService } from "@web/core/utils/hooks";
import { ProductScreen } from "@point_of_sale/app/screens/product_screen/product_screen";

patch(ProductScreen.prototype, {
    setup() {
        super.setup(...arguments);
        this.orm = useService("orm");
        this.rpc = useService("rpc");
        this.notification = useService("notification");
    },

    /**
     * Odoo POS already receives parsed barcode objects through _barcodeProductAction.
     * We intercept barcodes classified as lot. If the lot exists, we add the
     * corresponding product and assign the scanned lot to the POS order line.
     */
    async _barcodeProductAction(code) {
        const rawBarcode = code && (code.code || code.base_code || code.value || code.barcode);
        const barcodeType = code && (code.type || code.encoding);

        if (rawBarcode && barcodeType === "lot") {
            const handled = await this._addProductFromScannedLot(rawBarcode);
            if (handled) {
                return;
            }
        }
        return super._barcodeProductAction(...arguments);
    },

    async _addProductFromScannedLot(barcode) {
        const order = this.pos.get_order();
        if (!order) {
            return false;
        }

        let result;
        try {
            result = await this.rpc("/pos_lot_auto_scan/find_lot", {
                barcode: barcode,
                config_id: this.pos.config && this.pos.config.id,
            });
        } catch (error) {
            this.notification.add(_t("No se pudo consultar el lote escaneado."), { type: "danger" });
            return false;
        }

        if (!result || !result.found) {
            return false;
        }

        let product = null;
        if (this.pos.models && this.pos.models["product.product"] && this.pos.models["product.product"].get) {
            product = this.pos.models["product.product"].get(result.product_id);
        }
        if (!product && this.pos.db && this.pos.db.get_product_by_id) {
            product = this.pos.db.get_product_by_id(result.product_id);
        }
        if (!product) {
            this.notification.add(
                _t("El lote existe, pero el producto no está cargado en este POS: ") + result.product_display_name,
                { type: "warning" }
            );
            return true;
        }

        await order.add_product(product, { quantity: 1 });
        const line = order.get_selected_orderline();
        if (!line) {
            return true;
        }

        if (line.setPackLotLines) {
            line.setPackLotLines({
                modifiedPackLotLines: [],
                newPackLotLines: [{ lot_name: result.lot_name }],
            });
        } else if (line.pack_lot_lines && line.pack_lot_lines.add) {
            line.pack_lot_lines.add({ lot_name: result.lot_name });
        } else {
            line.lot_name = result.lot_name;
        }

        this.notification.add(
            _t("Producto agregado con lote: ") + result.lot_name,
            { type: "success" }
        );
        return true;
    },
});
