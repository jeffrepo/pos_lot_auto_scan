{
    'name': 'POS Auto Add Product by Lot Barcode',
    'version': '19.0.1.0.0',
    'category': 'Point of Sale',
    'summary': 'Add product automatically in POS when scanning a lot/serial barcode',
    'author': 'Jefferson Silva / ChatGPT',
    'license': 'LGPL-3',
    'depends': ['point_of_sale', 'stock'],
    'assets': {
        'point_of_sale._assets_pos': [
            'pos_lot_auto_scan/static/src/js/pos_lot_auto_scan.js',
        ],
    },
    'installable': True,
    'application': False,
}
