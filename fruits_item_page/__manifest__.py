{
    'name': 'Fruits Item Page',
    'version': '18.0.1.1.0',
    'summary': 'One-page fresh fruits & vegetables shop with live stock, '
               'order capture and WhatsApp order notification',
    'category': 'Website',
    'author': 'ITL',
    'license': 'LGPL-3',
    'depends': ['website', 'sale_stock'],
    'data': [
        'security/ir.model.access.csv',
        'data/fruits_category_data.xml',
        'views/fruits_category_views.xml',
        'views/product_template_views.xml',
        'views/sale_order_views.xml',
        'views/res_config_settings_views.xml',
        'views/menus.xml',
        'views/fruits_page_templates.xml',
    ],
    'demo': [
        'data/fruits_demo.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'fruits_item_page/static/src/scss/fruits_page.scss',
            'fruits_item_page/static/src/js/fruits_page.js',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'uninstall_hook': 'uninstall_hook',
    'installable': True,
    'application': True,
}
