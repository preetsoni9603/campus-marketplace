import { useEffect, useState } from "react";
import { callApi } from "./api";
import { mediaUrl, formatPrice, sellerName } from "./helpers";
import { MEETUP_SPOTS } from "./options";

const TEST_CARDS = [
  { number: "4242 4242 4242 4242", result: "Approved (Visa)" },
  { number: "5555 5555 5555 4444", result: "Approved (Mastercard)" },
  { number: "4000 0000 0000 0002", result: "Declined" },
  { number: "4000 0000 0000 9995", result: "Insufficient funds" },
];

const EMPTY_CARD = { name_on_card: "", number: "", expiry: "", cvc: "" };

function formatCardNumber(text) {
  const digits = text.replace(/\D/g, "").slice(0, 19);
  return digits.replace(/(\d{4})(?=\d)/g, "$1 ");
}

function formatExpiry(text) {
  const digits = text.replace(/\D/g, "").slice(0, 4);
  return digits.length > 2 ? `${digits.slice(0, 2)}/${digits.slice(2)}` : digits;
}

function CartPage({ getToken, onOpen, onCartChange, onOrderPlaced }) {
  const [cart, setCart] = useState(null);
  const [pickupNote, setPickupNote] = useState("");
  const [meetupSpot, setMeetupSpot] = useState("");
  const [meetupTimes, setMeetupTimes] = useState("");
  const [error, setError] = useState("");
  const [placing, setPlacing] = useState(false);
  const [paymentMethod, setPaymentMethod] = useState("card");
  const [card, setCard] = useState(EMPTY_CARD);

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

  function changeCard(field, value) {
    setCard({ ...card, [field]: value });
  }

  async function placeOrder(event) {
    event.preventDefault();
    setError("");
    setPlacing(true);
    try {
      const token = await getToken();
      const body = { pickup_note: pickupNote, payment_method: paymentMethod };
      if (needsMeetup) {
        body.meetup_spot = meetupSpot;
        body.meetup_times = meetupTimes;
      }
      if (paymentMethod === "card") {
        body.card = card;
      }
      const order = await callApi("/checkout", token, "POST", body);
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
  const needsMeetup = cart.items.some((item) => item.seller_type !== "bookstore");

  return (
    <div>
      <div className="section-header">
        <h2>Your cart</h2>
        <span className="section-count">{cart.count} {cart.count === 1 ? "item" : "items"}</span>
      </div>

      {error && cart.items.length === 0 && <p className="error-box">{error}</p>}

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

          <form className="checkout-card" onSubmit={placeOrder}>
            <h3>Order summary</h3>
            <div className="summary-line">
              <span>Total</span>
              <strong>{formatPrice(cart.total)}</strong>
            </div>
            {needsMeetup && (
              <fieldset className="meetup-box">
                <legend>Request a meetup</legend>
                <p className="form-hint">For items from students. SLU Bookstore items are picked up at the bookstore.</p>
                <div className="meetup-spots">
                  {MEETUP_SPOTS.map((spot) => (
                    <label key={spot} className={meetupSpot === spot ? "pay-option active" : "pay-option"}>
                      <input
                        type="radio"
                        name="meetup"
                        checked={meetupSpot === spot}
                        onChange={() => setMeetupSpot(spot)}
                        required
                      />
                      {spot}
                    </label>
                  ))}
                </div>
                <label className="note-label">
                  Times that work for you
                  <input
                    type="text"
                    className="meetup-times"
                    value={meetupTimes}
                    onChange={(e) => setMeetupTimes(e.target.value)}
                    maxLength={200}
                    placeholder="e.g. Mon or Wed after 3pm"
                    required
                  />
                </label>
              </fieldset>
            )}

            <label className="note-label">
              Pickup note for the seller (optional)
              <textarea
                value={pickupNote}
                onChange={(e) => setPickupNote(e.target.value)}
                rows={3}
                maxLength={500}
                placeholder="e.g. I will be wearing a red SLU hoodie"
              />
            </label>

            <fieldset className="pay-methods">
              <legend>Payment</legend>
              <label className={paymentMethod === "card" ? "pay-option active" : "pay-option"}>
                <input type="radio" name="pay" checked={paymentMethod === "card"} onChange={() => setPaymentMethod("card")} />
                Pay now with card
              </label>
              <label className={paymentMethod === "cash" ? "pay-option active" : "pay-option"}>
                <input type="radio" name="pay" checked={paymentMethod === "cash"} onChange={() => setPaymentMethod("cash")} />
                Pay the seller at pickup
              </label>
            </fieldset>

            {paymentMethod === "card" && (
              <div className="card-form">
                <p className="test-banner">TEST MODE · no real money is charged. Do not enter a real card.</p>
                <label>
                  Name on card
                  <input
                    type="text"
                    value={card.name_on_card}
                    onChange={(e) => changeCard("name_on_card", e.target.value)}
                    autoComplete="off"
                    required
                  />
                </label>
                <label>
                  Card number
                  <input
                    type="text"
                    inputMode="numeric"
                    value={card.number}
                    onChange={(e) => changeCard("number", formatCardNumber(e.target.value))}
                    placeholder="4242 4242 4242 4242"
                    autoComplete="off"
                    required
                  />
                </label>
                <div className="card-form-row">
                  <label>
                    Expiry
                    <input
                      type="text"
                      inputMode="numeric"
                      value={card.expiry}
                      onChange={(e) => changeCard("expiry", formatExpiry(e.target.value))}
                      placeholder="MM/YY"
                      autoComplete="off"
                      required
                    />
                  </label>
                  <label>
                    CVC
                    <input
                      type="text"
                      inputMode="numeric"
                      maxLength={4}
                      value={card.cvc}
                      onChange={(e) => changeCard("cvc", e.target.value.replace(/\D/g, ""))}
                      placeholder="123"
                      autoComplete="off"
                      required
                    />
                  </label>
                </div>
                <details className="test-cards">
                  <summary>Test card numbers</summary>
                  <ul>
                    {TEST_CARDS.map((t) => (
                      <li key={t.number}>
                        <button type="button" className="inline-link" onClick={() => changeCard("number", t.number)}>
                          {t.number}
                        </button>
                        <span>{t.result}</span>
                      </li>
                    ))}
                  </ul>
                  <p>Use any future expiry date and any 3-digit CVC.</p>
                </details>
              </div>
            )}

            {paymentMethod === "cash" && (
              <p className="form-hint">You pay the seller in person when you pick up your items.</p>
            )}

            <button type="submit" className="button-yellow full-width" disabled={placing || hasUnavailable}>
              {placing
                ? "Processing..."
                : paymentMethod === "card"
                ? `Pay ${formatPrice(cart.total)}`
                : "Place order"}
            </button>
            {error && <p className="error-box">{error}</p>}
            {hasUnavailable && <p className="order-warning">Remove or update the items marked above to continue.</p>}
          </form>
        </div>
      )}
    </div>
  );
}

export default CartPage;
