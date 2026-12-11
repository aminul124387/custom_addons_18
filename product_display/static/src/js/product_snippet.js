/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";

publicWidget.registry.ProductSnippet =
publicWidget.Widget.extend({
    selector: '.oe_product_listing_snippet',

    start() {
        console.log("PRODUCT SNIPPET LOADED");

        const el = this.el.querySelector('#product_cards');

        if (el) {
            el.innerHTML =
                '<h3 style="color:red">JS Working</h3>';
        }

        return this._super(...arguments);
    },
});
