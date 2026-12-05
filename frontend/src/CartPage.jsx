import { useEffect, useState } from "react";
import { callApi } from "./api";
import { mediaUrl, formatPrice, sellerName } from "./helpers";

function CartPage({ getToken, onOpen, onCartChange, onOrderPlaced }) {
  const [cart, setCart] = useState(null);
  const [pickupNote, setPickupNote] = useState("");
  const [error, setError] = useState("");
  const [placing, setPlacing] = useState(false);

  useEffect(() => {
    loadCart();
  }, []);

  async function loadCart() {
    try {
      const token = await getToken();
      const data = await callApi("/cart", token);
      setCart(data);
    } catch (err) {
      setError(err.message);
    }
  }

  async function changeQuantity(productId, quantity) {
    setError("");
    try {
      const token = await getToken();
      await callApi(`/cart/${productId}`, token, "PATCH", { quantity: quantity });
    } catch (err) {
      setError(err.message);
    }
    loadCart();
    onCartChange();
  }

  async function removeItem(productId) {
    setError("");
    const token = await getToken();
    await callApi(`/cart/${productId}`, token, "DELETE");
    loadCart();
    onCartChange();
  }

  async function placeOrder() {
    setError("");
    setPlacing(true);
    try {
      const token = await getToken();
      const order = await callApi("/checkout", token, "POST", { pickup_note: pickupNote });
      onCartChange();
      onOrderPlaced(order);
    } catch (err) {
      setError(err.message);
      loadCart();
    }
    setPlacing(false);
  }

  if (!cart) {
    return <p className="empty-text">Loading your cart...</p>;
  }

  const hasUnavailable = cart.items.some((item) => !item.available);

  return (
    <div>
      <div className="section-header">
        <h2>Your cart</h2>
        <span className="section-count">{cart.count} {cart.count === 1 ? "item" : "items"}</span>
      </div>

      {error && <p className="error-box">{error}</p>}

      {cart.items.length === 0 && (
        <div className="empty-state">
          <h3>Your cart is empty</h3>
          <p>Find something on the Buy tab and click "Add to cart".</p>
        </div>
      )}

      {cart.items.length > 0 && (
        <div className="cart-layout">
          <div className="order-list">
            {cart.items.map((item) => (
              <div key={item.product_id} className={item.available ? "order-row" : "order-row unavailable"}>
                <button className="order-thumb" onClick={() => onOpen(item.product_id)} aria-label={`Open ${item.name}`}>
                  {item.cover_photo ? <img src={mediaUrl(item.cover_photo)} alt="" /> : <span className="no-photo">—</span>}
                </button>
                <div className="order-row-text">
                  <strong>{item.name}</strong>
                  <span>{formatPrice(item.price)} · Sold by {sellerName(item)}</span>
                  {!item.available && (
                    <span className="order-warning">
                      {item.status !== "active" || item.stock_quantity === 0 ? "No longer available" : `Only ${item.stock_quantity} left`}
                    </span>
                  )}
                  <div className="cart-controls">
                    {item.status === "active" && item.stock_quantity > 0 && (
                      <label className="qty-label">
                        Qty
                        <select value={Math.min(item.quantity, item.stock_quantity)} onChange={(e) => changeQuantity(item.product_id, Number(e.target.value))}>
                          {Array.from({ length: Math.min(item.stock_quantity, 10) }, (_, i) => i + 1).map((n) => (
                            <option key={n} value={n}>{n}</option>
                          ))}
                        </select>
                      </label>
                    )}
                    <button className="inline-link" onClick={() => removeItem(item.product_id)}>Remove</button>
                  </div>
                </div>
                <span className="order-amount">{formatPrice(item.line_total)}</span>
              </div>
            ))}
          </div>

          <div className="checkout-card">
            <h3>Order summary</h3>
            <div className="summary-line">
              <span>Total</span>
              <strong>{formatPrice(cart.total)}</strong>
            </div>
            <label className="note-label">
              Pickup note for the seller (optional)
              <textarea
                value={pickupNote}
                onChange={(e) => setPickupNote(e.target.value)}
                rows={3}
                maxLength={500}
                placeholder="e.g. I can meet at Pius Library after 3pm"
              />
            </label>
            <p className="form-hint">This is a simulated checkout. No real payment is taken. You pay the seller when you meet.</p>
            <button className="button-yellow full-width" onClick={placeOrder} disabled={placing || hasUnavailable}>
              {placing ? "Placing order..." : "Place order"}
            </button>
            {hasUnavailable && <p className="order-warning">Remove or update the items marked above to continue.</p>}
          </div>
        </div>
      )}
    </div>
  );
}

export default CartPage;
