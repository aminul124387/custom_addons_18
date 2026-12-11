/** @odoo-module **/

import publicWidget from "@web/legacy/js/public/public_widget";
import { rpc } from "@web/core/network/rpc";

const CART_KEY = "fruits_item_page_cart_v1";

function esc(value) {
    return String(value ?? "").replace(/[&<>"']/g, (c) => ({
        "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[c]);
}

publicWidget.registry.FruitsItemPage = publicWidget.Widget.extend({
    selector: ".o_fruits_page",
    events: {
        "click .fip-cat": "_onCategory",
        "input .fip-search-input": "_applyFilters",
        "change .fip-sort": "_applySort",
        "click .fip-card": "_onCardClick",
        "click .fip-add": "_onQuickAdd",
        "click .fip-close": "_closeAll",
        "click .fip-overlay": "_onOverlayClick",
        "click .fip-cart-fab": "_openDrawer",
        "click .fip-modal-add": "_onModalAdd",
        "click .fip-step": "_onStep",
        "click .fip-line-qty": "_onLineQty",
        "click .fip-line-remove": "_onLineRemove",
        "click .fip-btn-checkout": "_onCheckout",
        "click .fip-btn-order": "_onOrder",
    },

    start() {
        const ds = this.el.dataset;
        this.currency = {
            symbol: ds.currencySymbol || "",
            position: ds.currencyPosition || "after",
            decimals: parseInt(ds.currencyDecimals || "2", 10),
        };
        this.category = "0";
        this.cart = this._loadCart();
        this._renderCart();
        this._onKeydown = (ev) => ev.key === "Escape" && this._closeAll();
        document.addEventListener("keydown", this._onKeydown);
        return this._super(...arguments);
    },

    destroy() {
        document.removeEventListener("keydown", this._onKeydown);
        this._super(...arguments);
    },

    // ------------------------------------------------------------------
    // Utils
    // ------------------------------------------------------------------
    _fmt(amount) {
        const n = Number(amount || 0).toFixed(this.currency.decimals);
        const parts = n.split(".");
        parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ",");
        const v = parts.join(".");
        return this.currency.position === "before"
            ? `${this.currency.symbol} ${v}` : `${v} ${this.currency.symbol}`;
    },
    _loadCart() {
        try {
            const c = JSON.parse(localStorage.getItem(CART_KEY) || "{}");
            return c && typeof c === "object" ? c : {};
        } catch {
            return {};
        }
    },
    _saveCart() {
        localStorage.setItem(CART_KEY, JSON.stringify(this.cart));
        this._renderCart();
    },
    _toast(msg, error = false) {
        const t = document.createElement("div");
        t.className = "fip-toast" + (error ? " fip-toast-error" : "");
        t.textContent = msg;
        this.el.appendChild(t);
        setTimeout(() => t.classList.add("show"), 10);
        setTimeout(() => { t.classList.remove("show"); setTimeout(() => t.remove(), 300); }, 2500);
    },
    _stockText(p) {
        if (!p.in_stock) {
            return `<span class="fip-stock fip-stock-out"><i class="fa fa-times-circle"></i> Out of stock</span>`;
        }
        if (p.track_stock) {
            const q = Math.round(p.qty_available * 100) / 100;
            return `<span class="fip-stock fip-stock-in"><i class="fa fa-check-circle"></i> In stock: ${esc(q)} ${esc(p.uom)} available</span>`;
        }
        return `<span class="fip-stock fip-stock-in"><i class="fa fa-check-circle"></i> In stock</span>`;
    },
    _updateCardStock(p) {
        const card = this.el.querySelector(`.fip-card[data-id="${p.id}"]`);
        if (!card) {
            return;
        }
        card.classList.toggle("fip-out", !p.in_stock);
        card.dataset.stock = p.in_stock ? "1" : "0";
        const btn = card.querySelector(".fip-add");
        btn.disabled = !p.in_stock;
        let badge = card.querySelector(".fip-badge-out");
        if (!p.in_stock && !badge) {
            badge = document.createElement("span");
            badge.className = "fip-badge fip-badge-out";
            badge.textContent = "Out of stock";
            card.querySelector(".fip-card-img").appendChild(badge);
        } else if (p.in_stock && badge) {
            badge.remove();
        }
        card.querySelector(".fip-price-now").textContent = p.price_fmt;
    },

    // ------------------------------------------------------------------
    // Filtering / sorting
    // ------------------------------------------------------------------
    _onCategory(ev) {
        this.el.querySelectorAll(".fip-cat").forEach((b) => b.classList.remove("active"));
        ev.currentTarget.classList.add("active");
        this.category = ev.currentTarget.dataset.category;
        this._applyFilters();
    },
    _applyFilters() {
        const term = (this.el.querySelector(".fip-search-input").value || "").trim().toLowerCase();
        let visible = 0;
        this.el.querySelectorAll(".fip-card").forEach((card) => {
            const okCat = this.category === "0" || card.dataset.category === this.category;
            const okTerm = !term || card.dataset.name.toLowerCase().includes(term);
            const show = okCat && okTerm;
            card.classList.toggle("d-none", !show);
            visible += show ? 1 : 0;
        });
        this.el.querySelector(".fip-visible-count").textContent = visible;
        this.el.querySelector(".fip-empty").classList.toggle("d-none", visible > 0);
    },
    _applySort(ev) {
        const mode = ev.currentTarget.value;
        const grid = this.el.querySelector(".fip-grid");
        const cards = [...grid.querySelectorAll(".fip-card")];
        const num = (c, k) => parseFloat(c.dataset[k] || 0);
        const cmp = {
            default: (a, b) => num(a, "index") - num(b, "index"),
            price_asc: (a, b) => num(a, "price") - num(b, "price"),
            price_desc: (a, b) => num(b, "price") - num(a, "price"),
            name_asc: (a, b) => a.dataset.name.localeCompare(b.dataset.name),
            name_desc: (a, b) => b.dataset.name.localeCompare(a.dataset.name),
            discount: (a, b) => num(b, "discount") - num(a, "discount"),
            stock: (a, b) => num(b, "stock") - num(a, "stock") || num(a, "index") - num(b, "index"),
        }[mode] || (() => 0);
        cards.sort(cmp).forEach((c) => grid.appendChild(c));
    },

    // ------------------------------------------------------------------
    // Product popup
    // ------------------------------------------------------------------
    async _fetchProduct(id) {
        const p = await rpc(`/fruits/product/${parseInt(id, 10)}`, {});
        if (p.error) {
            this._toast(p.error, true);
            return null;
        }
        this._updateCardStock(p);
        return p;
    },
    async _onCardClick(ev) {
        if (ev.target.closest(".fip-add, .fip-wa-card")) {
            return;
        }
        const wrap = this.el.querySelector(".fip-modal-wrap");
        const content = wrap.querySelector(".fip-modal-content");
        content.innerHTML = `<div class="fip-loading"><i class="fa fa-spinner fa-spin fa-2x"></i></div>`;
        wrap.classList.remove("d-none");
        document.body.classList.add("fip-noscroll");
        const p = await this._fetchProduct(ev.currentTarget.dataset.id);
        if (!p) {
            this._closeAll();
            return;
        }
        this.modalProduct = p;
        const inCart = this.cart[p.id] ? this.cart[p.id].qty : 0;
        content.innerHTML = `
            <div class="row g-4">
                <div class="col-md-6"><div class="fip-modal-img"><img src="${esc(p.image_url)}" alt="${esc(p.name)}"/>
                    ${p.discount_pct ? `<span class="fip-badge fip-badge-sale">-${esc(p.discount_pct)}%</span>` : ""}</div></div>
                <div class="col-md-6">
                    <div class="fip-card-cat">${esc(p.category)}</div>
                    <h2 class="fip-modal-title">${esc(p.name)}</h2>
                    <div class="fip-card-unit">${esc(p.unit)}</div>
                    <div class="fip-price fip-modal-price">
                        <span class="fip-price-now">${esc(p.price_fmt)}</span>
                        ${p.compare_price ? `<del class="fip-price-old">${esc(p.compare_price_fmt)}</del>` : ""}
                        <small class="text-muted">/ ${esc(p.uom)}</small>
                    </div>
                    <div class="my-3">${this._stockText(p)}</div>
                    ${p.description ? `<p class="fip-modal-desc">${esc(p.description)}</p>` : ""}
                    ${p.in_stock ? `
                    <div class="fip-modal-actions">
                        <div class="fip-stepper">
                            <button type="button" class="fip-step" data-delta="-1">−</button>
                            <input type="number" class="fip-modal-qty" value="1" min="1" step="1"/>
                            <button type="button" class="fip-step" data-delta="1">+</button>
                        </div>
                        <button type="button" class="btn fip-btn fip-modal-add"><i class="fa fa-shopping-basket me-2"></i>Add to cart</button>
                    </div>
                    ${inCart ? `<div class="small text-muted mt-2">${esc(inCart)} already in cart</div>` : ""}`
                    : `<button type="button" class="btn fip-btn w-100" disabled="disabled">Out of stock</button>`}
                    ${p.whatsapp_url ? `<a class="btn fip-btn fip-btn-wa w-100 mt-3" target="_blank" rel="noopener" href="${esc(p.whatsapp_url)}">
                        <i class="fa fa-whatsapp me-2"></i>${p.in_stock ? "Order on WhatsApp" : "Ask on WhatsApp"}</a>` : ""}
                </div>
            </div>`;
    },
    _onStep(ev) {
        const input = this.el.querySelector(".fip-modal-qty");
        const v = Math.max(1, (parseFloat(input.value) || 1) + parseInt(ev.currentTarget.dataset.delta, 10));
        input.value = v;
    },
    _addToCart(p, qty) {
        if (!p.in_stock) {
            this._toast(`${p.name} is out of stock`, true);
            return false;
        }
        const current = this.cart[p.id] ? this.cart[p.id].qty : 0;
        let newQty = current + qty;
        if (p.track_stock && newQty > p.qty_available) {
            newQty = Math.floor(p.qty_available * 100) / 100;
            this._toast(`Only ${newQty} ${p.uom} of ${p.name} available`, true);
            if (newQty <= current) {
                return false;
            }
        }
        this.cart[p.id] = {
            id: p.id, name: p.name, price: p.price, unit: p.unit, uom: p.uom,
            image_url: p.image_url, qty: newQty,
            max: p.track_stock ? p.qty_available : null, in_stock: p.in_stock,
        };
        this._saveCart();
        this._bumpFab();
        return true;
    },
    _bumpFab() {
        const fab = this.el.querySelector(".fip-cart-fab");
        fab.classList.remove("bump");
        void fab.offsetWidth;
        fab.classList.add("bump");
    },
    _onModalAdd() {
        const qty = parseFloat(this.el.querySelector(".fip-modal-qty").value) || 1;
        if (this._addToCart(this.modalProduct, qty)) {
            this._toast(`${this.modalProduct.name} added to cart`);
            this._closeAll();
        }
    },
    async _onQuickAdd(ev) {
        ev.stopPropagation();
        const btn = ev.currentTarget;
        btn.disabled = true;
        const p = await this._fetchProduct(btn.closest(".fip-card").dataset.id);
        if (p) {
            if (this._addToCart(p, 1)) {
                this._toast(`${p.name} added to cart`);
            }
            btn.disabled = !p.in_stock;
        } else {
            btn.disabled = false;
        }
    },

    // ------------------------------------------------------------------
    // Cart drawer
    // ------------------------------------------------------------------
    _closeAll() {
        this.el.querySelectorAll(".fip-overlay").forEach((o) => o.classList.add("d-none"));
        document.body.classList.remove("fip-noscroll");
    },
    _onOverlayClick(ev) {
        if (ev.target === ev.currentTarget) {
            this._closeAll();
        }
    },
    async _openDrawer() {
        this.el.querySelector(".fip-success").classList.add("d-none");
        this.el.querySelector(".fip-drawer-wrap").classList.remove("d-none");
        document.body.classList.add("fip-noscroll");
        this._showCheckout(false);
        await this._refreshCartStock();
    },
    async _refreshCartStock() {
        const ids = Object.keys(this.cart).map((id) => parseInt(id, 10));
        if (!ids.length) {
            this._renderCart();
            return;
        }
        const data = await rpc("/fruits/stock", { product_ids: ids });
        for (const id of Object.keys(this.cart)) {
            const p = data[id];
            if (!p) {
                delete this.cart[id];
                continue;
            }
            this._updateCardStock(p);
            Object.assign(this.cart[id], {
                name: p.name, price: p.price, unit: p.unit, uom: p.uom, in_stock: p.in_stock,
                max: p.track_stock ? p.qty_available : null,
            });
        }
        this._saveCart();
    },
    _renderCart() {
        const lines = Object.values(this.cart);
        const count = lines.length;
        this.el.querySelector(".fip-cart-count").textContent = count;
        this.el.querySelector(".fip-cart-fab").classList.toggle("has-items", count > 0);
        const box = this.el.querySelector(".fip-cart-lines");
        let total = 0;
        let hasProblem = false;
        if (!lines.length) {
            box.innerHTML = `<div class="fip-cart-empty"><div class="fs-1">🧺</div>Your cart is empty</div>`;
        } else {
            box.innerHTML = lines.map((l) => {
                const sub = l.price * l.qty;
                total += sub;
                let warn = "";
                if (!l.in_stock) {
                    warn = `<div class="fip-line-warn">Out of stock - please remove</div>`;
                    hasProblem = true;
                } else if (l.max !== null && l.max !== undefined && l.qty > l.max) {
                    warn = `<div class="fip-line-warn">Only ${esc(Math.round(l.max * 100) / 100)} ${esc(l.uom)} available</div>`;
                    hasProblem = true;
                }
                return `
                <div class="fip-line" data-id="${esc(l.id)}">
                    <img src="${esc(l.image_url)}" alt=""/>
                    <div class="fip-line-info">
                        <div class="fip-line-name">${esc(l.name)}</div>
                        <div class="fip-line-unit">${esc(l.unit)} · ${esc(this._fmt(l.price))}</div>
                        <div class="fip-stepper fip-stepper-sm">
                            <button type="button" class="fip-line-qty" data-delta="-1">−</button>
                            <span>${esc(l.qty)}</span>
                            <button type="button" class="fip-line-qty" data-delta="1">+</button>
                        </div>
                        ${warn}
                    </div>
                    <div class="fip-line-right">
                        <b>${esc(this._fmt(sub))}</b>
                        <button type="button" class="fip-line-remove" title="Remove"><i class="fa fa-trash"></i></button>
                    </div>
                </div>`;
            }).join("");
        }
        this.el.querySelector(".fip-total").textContent = this._fmt(total);
        const disabled = !lines.length || hasProblem;
        this.el.querySelector(".fip-btn-checkout").disabled = disabled;
        this.el.querySelector(".fip-btn-order").disabled = disabled;
    },
    _onLineQty(ev) {
        const id = ev.currentTarget.closest(".fip-line").dataset.id;
        const line = this.cart[id];
        if (!line) {
            return;
        }
        const delta = parseInt(ev.currentTarget.dataset.delta, 10);
        const q = line.qty + delta;
        if (q <= 0) {
            delete this.cart[id];
        } else if (delta > 0 && line.max !== null && line.max !== undefined && q > line.max) {
            this._toast(`Only ${Math.round(line.max * 100) / 100} ${line.uom} available`, true);
            return;
        } else {
            line.qty = q;
        }
        this._saveCart();
    },
    _onLineRemove(ev) {
        delete this.cart[ev.currentTarget.closest(".fip-line").dataset.id];
        this._saveCart();
    },
    _showCheckout(show) {
        this.el.querySelector(".fip-checkout").classList.toggle("d-none", !show);
        this.el.querySelector(".fip-btn-checkout").classList.toggle("d-none", show);
        this.el.querySelector(".fip-btn-order").classList.toggle("d-none", !show);
        this.el.querySelector(".fip-form-error").classList.add("d-none");
    },
    _onCheckout() {
        this._showCheckout(true);
        this.el.querySelector(".fip-checkout [name=name]").focus();
    },
    _formError(msg) {
        const box = this.el.querySelector(".fip-form-error");
        box.textContent = msg;
        box.classList.remove("d-none");
    },
    async _onOrder(ev) {
        const form = this.el.querySelector(".fip-checkout");
        const val = (n) => form.querySelector(`[name=${n}]`).value.trim();
        const data = { name: val("name"), phone: val("phone"), address: val("address"), note: val("note") };
        if (!data.name || !data.phone || !data.address) {
            this._formError("Please fill in your name, phone and address.");
            return;
        }
        data.lines = Object.values(this.cart).map((l) => ({ product_id: l.id, qty: l.qty }));
        const btn = ev.currentTarget;
        btn.disabled = true;
        btn.classList.add("loading");
        // Open the tab synchronously so popup blockers allow it
        const waWindow = this.el.dataset.whatsapp ? window.open("", "_blank") : null;
        let res;
        try {
            res = await rpc("/fruits/order", data);
        } catch {
            res = { error: "Could not place the order. Please try again." };
        }
        btn.classList.remove("loading");
        if (!res || res.error) {
            waWindow?.close();
            btn.disabled = false;
            this._formError(res ? res.error : "Error");
            if (res && res.stock_error) {
                await this._refreshCartStock();
            }
            return;
        }
        if (res.whatsapp_url) {
            if (waWindow) {
                waWindow.location.href = res.whatsapp_url;
            }
        } else {
            waWindow?.close();
        }
        this.cart = {};
        this._saveCart();
        this._showCheckout(false);
        form.querySelector("[name=note]").value = "";
        const ok = this.el.querySelector(".fip-success");
        ok.innerHTML = `
            <div class="fip-success-icon"><i class="fa fa-check"></i></div>
            <h4>Thank you!</h4>
            <p>Your order <b>${esc(res.order_name)}</b> has been placed.<br/>Total: <b>${esc(res.amount_total)}</b></p>
            ${res.whatsapp_url ? `<a class="btn fip-btn fip-btn-wa" target="_blank" rel="noopener" href="${esc(res.whatsapp_url)}">
                <i class="fa fa-whatsapp me-2"></i>Send order on WhatsApp</a>` : ""}`;
        ok.classList.remove("d-none");
        this.el.querySelector(".fip-cart-lines").innerHTML = "";
    },
});

export default publicWidget.registry.FruitsItemPage;
