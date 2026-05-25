# -*- coding: utf-8 -*-
from odoo import http, _
from odoo.http import request


class PosLotAutoScanController(http.Controller):

    @http.route('/pos_lot_auto_scan/find_lot', type='json', auth='user')
    def find_lot(self, barcode, config_id=None):
        """Return product and lot information for a scanned lot/serial barcode.

        This endpoint is intentionally small and POS-friendly. It searches by
        stock.lot.name, limits the result to the active POS stock location when
        possible, and returns only the fields needed by the frontend.
        """
        barcode = (barcode or '').strip()
        if not barcode:
            return {'found': False, 'error': _('Empty barcode.')}

        PosConfig = request.env['pos.config'].sudo()
        StockLot = request.env['stock.lot'].sudo()
        Quant = request.env['stock.quant'].sudo()

        config = PosConfig.browse(int(config_id)).exists() if config_id else False

        lots = StockLot.search([('name', '=', barcode)], limit=20)
        if not lots:
            return {'found': False, 'error': _('No lot/serial was found for barcode %s.') % barcode}

        # Prefer a lot with available quantity in the POS source location.
        selected_lot = lots[0]
        available_qty = 0.0
        if config and config.picking_type_id and config.picking_type_id.default_location_src_id:
            location = config.picking_type_id.default_location_src_id
            for lot in lots:
                quants = Quant.search([
                    ('lot_id', '=', lot.id),
                    ('product_id', '=', lot.product_id.id),
                    ('location_id', 'child_of', location.id),
                ])
                qty = sum(quants.mapped('available_quantity'))
                if qty > 0:
                    selected_lot = lot
                    available_qty = qty
                    break
        else:
            quants = Quant.search([
                ('lot_id', '=', selected_lot.id),
                ('product_id', '=', selected_lot.product_id.id),
            ])
            available_qty = sum(quants.mapped('available_quantity'))

        product = selected_lot.product_id
        if not product:
            return {'found': False, 'error': _('The lot exists, but it is not linked to a product.')}

        return {
            'found': True,
            'lot_id': selected_lot.id,
            'lot_name': selected_lot.name,
            'product_id': product.id,
            'product_display_name': product.display_name,
            'tracking': product.tracking,
            'available_qty': available_qty,
        }
