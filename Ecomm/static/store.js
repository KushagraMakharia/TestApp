const state = {products: [], cart: null, requestKey: crypto.randomUUID()};
const $ = (id) => document.getElementById(id);
const escape = (value) => String(value).replace(/[&<>"']/g, (char) => ({'&':'&amp;', '<':'&lt;', '>':'&gt;', '"':'&quot;', "'":'&#39;'}[char]));
const dollars = (value) => new Intl.NumberFormat('en-US', {style:'currency', currency:'USD'}).format(Number(value));
let noticeTimer;
function notify(message) {
  $('notice').textContent = message;
  $('notice').hidden = false;
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(() => { $('notice').hidden = true; }, 6000);
}
async function api(path, options = {}) {
  const response = await fetch(path, {headers: {'Content-Type':'application/json'}, ...options});
  const data = await response.json();
  if (!response.ok) {
    const message = typeof data.detail === 'string' ? data.detail : 'Please check the information and try again.';
    throw new Error(message + (data.reference ? ` Reference: ${data.reference.slice(0, 8)}` : ''));
  }
  return data;
}
function illustration(product) {
  const color = escape(product.color);
  const drawings = {
    bag: `<path d="M112 110 Q104 67 143 67 H177 Q215 67 208 110" fill="none" stroke="#a48a65" stroke-width="11"/><path d="M87 110 L225 110 L243 218 Q165 237 67 218Z" fill="${color}"/><path d="M106 114L96 219M208 114L220 219" stroke="#a68b66" stroke-width="3"/><path d="M132 120H180V165H132Z" fill="#d4ba97"/>`,
    bottle: `<path d="M139 49H181V105Q213 120 213 146V230Q160 241 107 230V146Q107 120 139 105Z" fill="${color}" opacity=".75" stroke="#7fa6b8" stroke-width="3"/><path d="M144 60V108Q120 125 120 150V219" stroke="#d9e9ef" stroke-width="7" fill="none"/><ellipse cx="160" cy="49" rx="21" ry="6" fill="#d9e9ef"/>`,
    cloth: `<path d="M85 86L220 65L241 201L105 225Z" fill="${color}"/><path d="M85 86L105 225L70 207L55 112Z" fill="#95a076"/><path d="M96 93L230 73M98 105L232 85M100 117L234 97M102 129L236 109M104 141L238 121M106 153L240 133M108 165L242 145M110 177L244 157M112 189L246 169M114 201L248 181" stroke="#d5dcb6" opacity=".55" stroke-width="2"/><path d="M90 80L112 218M106 78L128 216M122 76L144 214M138 74L160 212M154 72L176 210M170 70L192 208M186 68L208 206M202 66L224 204" stroke="#899b6b" opacity=".3" stroke-width="2"/>`,
    cup: `<path d="M211 119Q272 109 258 164Q248 193 216 172" fill="none" stroke="${color}" stroke-width="15"/><path d="M93 104H221V179Q213 225 157 225Q101 225 93 179Z" fill="${color}"/><ellipse cx="157" cy="104" rx="64" ry="14" fill="#d5aea5"/><ellipse cx="157" cy="105" rx="53" ry="8" fill="#6f5148"/><path d="M107 128L113 173" stroke="#d8aaa0" stroke-width="7" stroke-linecap="round"/>`
  };
  return `<svg class="product-art" viewBox="0 0 320 280" role="img" aria-label="${escape(product.name)} illustration"><ellipse cx="160" cy="238" rx="95" ry="12" fill="#dce3e9"/>${drawings[product.shape] || ''}</svg>`;
}
function renderProducts() {
  const term = $('search').value.toLowerCase();
  const category = $('category').value;
  const products = state.products.filter((p) => (!category || p.category === category) && `${p.name} ${p.description}`.toLowerCase().includes(term));
  $('product-count').textContent = `${products.length} pieces`;
  $('products').innerHTML = products.length ? products.map((product) => `<article class="product">${illustration(product)}<div class="product-top"><h3>${escape(product.name)}</h3><span>${dollars(product.price)}</span></div><p>${escape(product.description)}</p><div class="product-actions"><select aria-label="${escape(product.name)} option" id="variant-${escape(product.id)}">${product.variants.map((v) => `<option value="${escape(v.sku)}" ${v.stock === 0 ? 'disabled' : ''}>${escape(v.label)}${v.stock === 0 ? ' / Sold out' : ''}</option>`).join('')}</select><button type="button" data-add="${escape(product.id)}" ${product.variants.every((v) => v.stock === 0) ? 'disabled' : ''}>Add to bag</button></div></article>`).join('') : '<p class="empty">No pieces match that search. Try another collection.</p>';
}
async function renderCart(cart) {
  state.cart = cart;
  $('bag-count').textContent = cart.lines.reduce((total, line) => total + Number(line.quantity), 0);
  $('cart-content').innerHTML = cart.lines.length ? cart.lines.map((line) => `<div class="cart-line"><h3>${escape(line.name)}</h3><p>${escape(line.option)}</p><div class="quantity-row"><div class="stepper"><button type="button" data-sku="${escape(line.sku)}" data-quantity="${Number(line.quantity) - 1}" aria-label="Remove one ${escape(line.name)}">−</button><span>${escape(line.quantity)}</span><button type="button" data-sku="${escape(line.sku)}" data-quantity="${Number(line.quantity) + 1}" aria-label="Add one ${escape(line.name)}">+</button></div><span>${dollars(line.amount)}</span></div></div>`).join('') : '<p class="empty">Your next everyday essential is waiting. Add a piece from the collection.</p>';
  $('totals').innerHTML = `<dl><div><dt>Subtotal</dt><dd>${dollars(cart.subtotal)}</dd></div>${Number(cart.discount) ? `<div><dt>Promotion (${escape(cart.coupon)})</dt><dd>−${dollars(cart.discount)}</dd></div>` : ''}<div><dt>Delivery</dt><dd>${Number(cart.shipping) === 0 ? 'Free' : dollars(cart.shipping)}</dd></div><div class="grand-total"><dt>Total</dt><dd>${dollars(cart.total)}</dd></div></dl>`;
  const {shippingMessage} = await import('/static/shipping.js');
  $('shipping-note').textContent = shippingMessage(cart);
  $('checkout').disabled = cart.lines.length === 0;
  $('promotion').value = cart.coupon;
}
async function perform(button, action) {
  if (button) button.disabled = true;
  try { await action(); } catch (error) { notify(error.message); }
  finally { if (button && button.isConnected) button.disabled = false; }
}
$('search').addEventListener('input', renderProducts);
$('category').addEventListener('change', renderProducts);
$('products').addEventListener('click', (event) => {
  const button = event.target.closest('[data-add]');
  if (!button) return;
  perform(button, async () => {
    await renderCart(await api('/api/cart/items', {method:'POST', body:JSON.stringify({product_id:button.dataset.add, sku:$(`variant-${button.dataset.add}`).value, quantity:1})}));
    notify('Added to your bag.');
  });
});
$('cart-content').addEventListener('click', (event) => {
  const button = event.target.closest('[data-sku]');
  if (button) perform(button, async () => renderCart(await api(`/api/cart/items/${encodeURIComponent(button.dataset.sku)}`, {method:'PATCH', body:JSON.stringify({quantity:Number(button.dataset.quantity)})})));
});
$('clear').addEventListener('click', (event) => perform(event.currentTarget, async () => renderCart(await api('/api/cart', {method:'DELETE'}))));
$('promotion-form').addEventListener('submit', (event) => {
  event.preventDefault();
  perform(event.submitter, async () => { await renderCart(await api('/api/cart/promotion', {method:'POST', body:JSON.stringify({code:$('promotion').value})})); notify('Your bag has been updated.'); });
});
$('checkout').addEventListener('click', () => { $('checkout-total').textContent = `Order total: ${dollars(state.cart.total)}`; $('checkout-dialog').showModal(); });
document.querySelectorAll('[data-close]').forEach((button) => button.addEventListener('click', () => $(button.dataset.close).close()));
$('checkout-form').addEventListener('input', () => { state.requestKey = crypto.randomUUID(); });
$('checkout-form').addEventListener('submit', (event) => {
  event.preventDefault();
  perform(event.submitter, async () => {
    const address = Object.fromEntries(new FormData(event.currentTarget));
    const order = await api('/api/orders', {method:'POST', body:JSON.stringify({...address, request_key:state.requestKey})});
    state.requestKey = crypto.randomUUID();
    $('checkout-dialog').close();
    $('receipt').innerHTML = `<p>Order ${escape(order.id)}</p>${order.lines.map((line) => `<div class="receipt-line"><span>${escape(line.name)}<br>${escape(line.option)} × ${escape(line.quantity)}</span><span>${dollars(line.amount)}</span></div>`).join('')}<p>Delivery: ${dollars(order.shipping)}</p><p><strong>Total: ${dollars(order.total)}</strong></p><p>Sending to ${escape(order.address.name)}, ${escape(order.address.city)}.</p>`;
    $('receipt-dialog').showModal();
    await renderCart(await api('/api/cart'));
    const catalog = await api('/api/products'); state.products = catalog.products; renderProducts();
  });
});
async function start() {
  const results = await Promise.allSettled([api('/api/products'), api('/api/cart')]);
  if (results[0].status === 'fulfilled') {
    const catalog = results[0].value; state.products = catalog.products; renderProducts();
    if (catalog.offer) { $('offer').textContent = `A little something for your home: use ${catalog.offer} for 10% off your bag.`; $('offer').hidden = false; }
  } else { $('products').textContent = 'The collection is unavailable right now. Please refresh in a moment.'; }
  if (results[1].status === 'fulfilled') await renderCart(results[1].value);
  else { $('cart-content').textContent = 'We could not open your saved bag. Please try refreshing, or clear your bag to start again.'; notify(results[1].reason.message); }
}
start().catch((error) => notify(error.message));
