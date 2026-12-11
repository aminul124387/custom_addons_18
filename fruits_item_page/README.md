# Fruits Item Page (Odoo 18)

A one-page online shop for fruits and vegetables. It shows live stock and prices,
saves every order as a Sales Order in Odoo, and sends the order to your WhatsApp number.

Requires: `website`, `sale_stock` (Sales and Inventory are installed automatically).

---

## 1. Install

1. Copy the `fruits_item_page` folder into a folder on your Odoo 18 `addons_path`.
2. Restart Odoo, then **Apps → Update Apps List**.
3. Search **Fruits Item Page** and click **Activate**.

The page is at `/fruits`. It also becomes the website homepage (`/`), unless the website
already had a custom homepage (see *Website → Configuration → Settings → Homepage URL*).

Upgrading after replacing the files (also needed for CSS/JS changes to show):

```
./odoo-bin -c /etc/odoo18.conf -d <your_db> -u fruits_item_page --stop-after-init
```

then restart the Odoo service.

## 2. First-time setup (admin)

Open the new **Fruits Page** app in the main menu.

1. **Configuration → Settings**
   - **WhatsApp Order Number**: the shop number that receives orders, in international format
     with country code, digits only. Example for Bangladesh: `8801712345678`
     (not `01712345678`). Without this number no WhatsApp icons are shown.
   - **Auto-confirm Orders**: on = the order is confirmed straight away (stock is reserved and a
     delivery is created). Off = the order stays a Quotation until you confirm it.
   - **Page Title / Subtitle / Top Bar Note**: texts shown at the top of the page.
   - **WhatsApp Cloud API**: optional, see section 6.
2. **Configuration → Categories**: create categories such as Fruits and Vegetables, drag them to set
   their order, and optionally add an image. A category only appears on the page when it has products.

## 3. Add products

**Fruits Page → Products → New** (or open any product → tab **Fruits Page**):

| Field | What to enter |
|---|---|
| Product name, Sales Price | as usual; the page shows the price **including taxes** |
| Product Type = Goods, **Track Inventory** ticked | needed to show stock and "Out of stock" |
| Unit of Measure | e.g. kg; customers order in this unit |
| Image | the product photo |
| **Show on Fruits Page** | tick it to show the product |
| **Fruits Page Category** | e.g. Fruits |
| **Sale Unit Label** | text under the name, e.g. `1 kg`, `Box (5 kg)` |
| **Old Price** | optional; if higher than the price, it is shown struck through with a `-xx%` badge |
| **Fruits Page Description** | short text shown in the product popup |

**Stock**: set quantities with *Inventory → Products → (product) → Update Quantity*, or with
purchase receipts. When the quantity on hand is 0, the page shows **Out of stock** and the product
cannot be added to the cart. Products that do not track inventory are always shown as in stock.

## 4. How customers use the page

1. Browse or search products; filter with the category buttons; change the sorting.
2. **Click a product** to see its live price and stock ("In stock: 25 kg available" or "Out of stock").
3. Add it to the cart with **+** (on the card) or **Add to cart** (in the popup, with quantity).
4. Open the cart (basket button, bottom right), change quantities, click **Checkout**.
5. Enter name, phone and delivery address and click **Confirm Order**.
   - The order is saved in Odoo, and stock is checked again before saving.
   - WhatsApp opens with the full order (order number, items, total, address) addressed to
     the shop number. **The customer must press Send in WhatsApp** for the message to arrive.
     A **Send order on WhatsApp** button is also shown on the thank-you screen in case the
     browser blocked the new tab.

### WhatsApp icons

| Icon | Where | Message it prepares |
|---|---|---|
| Green WhatsApp circle | on every product card | "Hello! I want to order: *product (unit)*, Price: …" |
| **Order on WhatsApp** / **Ask on WhatsApp** | in the product popup | same as above (Ask for out-of-stock items) |
| **Chat with us** floating button | bottom right of the page | "Hello! I would like to order fresh fruits & vegetables." |
| Confirm Order / Send order on WhatsApp | cart | full order details with order number |

The icon messages only start a chat. They do **not** create an order in Odoo. Only
**Confirm Order** in the cart saves an order.

## 5. Handle orders (staff)

**Fruits Page → Orders** lists every website order (newest first). In each order:

- the customer is found by phone and name, or created as a new contact;
- the **Web Order** tab shows the delivery address, the WhatsApp message and how it was sent;
- the chatter has a copy of the message;
- with auto-confirm on, the order is in **Sales Order** state and the delivery is ready in Inventory.
  Validate the delivery when the goods leave, then create the invoice as usual.

Orders can also be found in *Sales → Orders* with the **Fruits Page Orders** filter.

## 6. Optional: automatic WhatsApp sending (Cloud API)

Normally the customer sends the WhatsApp message themselves. To have Odoo send it to your number
automatically, without the customer pressing Send:

1. Create a WhatsApp Business **Cloud API** app at developers.facebook.com and get the
   **Phone Number ID** and a permanent **Access Token**.
2. In Settings, tick **Send via WhatsApp Cloud API** and enter both values.

Notes: Meta may only deliver free-form messages inside a 24-hour customer-service window, and
may require an approved message template otherwise. If the API call fails, the order is still
saved, the order shows the status *WhatsApp API failed*, and the customer gets the normal
WhatsApp link instead.

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| No WhatsApp icons | Set **WhatsApp Order Number** in Settings |
| WhatsApp opens the wrong / an invalid number | Use country code and digits only, e.g. `8801712345678` |
| Product not on the page | Tick **Show on Fruits Page** and **Sales** (can be sold); check it is active and in the website's company |
| Always "Out of stock" | Tick **Track Inventory** and add quantity in Inventory |
| Never "Out of stock" | The product does not track inventory; tick **Track Inventory** |
| Page total differs from the order | Prices include the product's sales taxes; check the taxes on the product |
| Design/JS changes not visible | Upgrade the module (`-u fruits_item_page`) and restart Odoo; hard-refresh the browser |
| Homepage is not the fruits page | Website → Settings → Homepage URL = `/fruits` |

## 8. Tests

```
./odoo-bin -c /etc/odoo18.conf -d <test_db> -i fruits_item_page --test-tags=/fruits_item_page --stop-after-init
```

Run the tests on a test database, not on production. They create sample products and orders.
