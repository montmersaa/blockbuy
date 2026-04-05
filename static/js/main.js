/* BlockBuy — main.js */

// ── Cart quantity controls ────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {

  // Plus/minus buttons on cart page
  document.querySelectorAll('.bb-qty-plus').forEach(btn => {
    btn.addEventListener('click', () => {
      const id  = btn.dataset.itemId;
      const max = parseInt(btn.dataset.max || 999);
      const span = document.getElementById('qty-' + id);
      let val = parseInt(span.textContent);
      if (val < max) { span.textContent = ++val; updateCartItem(id, val); }
    });
  });

  document.querySelectorAll('.bb-qty-minus').forEach(btn => {
    btn.addEventListener('click', () => {
      const id = btn.dataset.itemId;
      const span = document.getElementById('qty-' + id);
      let val = parseInt(span.textContent);
      if (val > 1) { span.textContent = --val; updateCartItem(id, val); }
    });
  });

  // Remove item buttons
  document.querySelectorAll('.bb-remove-item').forEach(btn => {
    btn.addEventListener('click', () => {
      const id = btn.dataset.itemId;
      removeCartItem(id);
    });
  });

});

function updateCartItem(itemId, quantity) {
  fetch(`/cart/update/${itemId}/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-CSRFToken': getCookie('csrftoken')
    },
    body: JSON.stringify({ quantity })
  })
  .then(r => r.json())
  .then(data => {
    if (data.item_subtotal) document.getElementById('item-subtotal-' + itemId).textContent = 'KES ' + Math.round(data.item_subtotal).toLocaleString();
    if (data.cart_total)    document.getElementById('cart-total').textContent = 'KES ' + Math.round(data.cart_total).toLocaleString();
    if (data.cart_total)    document.getElementById('cart-grand-total').textContent = 'KES ' + Math.round(data.cart_total).toLocaleString();
  })
  .catch(console.error);
}

function removeCartItem(itemId) {
  fetch(`/cart/remove/${itemId}/`, {
    method: 'POST',
    headers: { 'X-CSRFToken': getCookie('csrftoken') }
  })
  .then(r => r.json())
  .then(data => {
    const row = document.getElementById('cart-row-' + itemId);
    if (row) {
      row.style.transition = 'opacity .3s';
      row.style.opacity = '0';
      setTimeout(() => { row.remove(); if (data.cart_total !== undefined) location.reload(); }, 300);
    }
  })
  .catch(console.error);
}

function getCookie(name) {
  let v = null;
  document.cookie.split(';').forEach(c => {
    c = c.trim();
    if (c.startsWith(name + '=')) v = decodeURIComponent(c.slice(name.length + 1));
  });
  return v;
}

// ── Auto-dismiss alerts ───────────────────────────────────
setTimeout(() => {
  document.querySelectorAll('.bb-alert').forEach(el => {
    el.style.transition = 'opacity .5s';
    el.style.opacity = '0';
    setTimeout(() => el.remove(), 500);
  });
}, 4000);
