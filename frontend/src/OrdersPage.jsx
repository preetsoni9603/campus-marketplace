import { useEffect, useState } from "react";
import { callApi } from "./api";
import { mediaUrl, formatPrice, timeAgo, sellerName } from "./helpers";

function OrdersPage({ getToken, onOpen, justPlaced }) {
  const [orders, setOrders] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    loadOrders();
  }, []);

  async function loadOrders() {
    try {
      const token = await getToken();
      const data = await callApi("/orders", token);
      setOrders(data);
    } catch (err) {
      setError(err.message);
    }
  }

  if (!orders) {
    return <p className="empty-text">Loading your orders...</p>;
  }

  return (
    <div>
      <div className="section-header">
        <h2>Your orders</h2>
        <span className="section-count">{orders.length} {orders.length === 1 ? "order" : "orders"}</span>
      </div>

      {justPlaced && (
        <p className="success-box">
          {justPlaced.payment
            ? `Payment approved. Order #${justPlaced.order_id} is paid (${justPlaced.payment.card_brand} ending ${justPlaced.payment.card_last4}, ref ${justPlaced.payment.reference}).`
            : `Order #${justPlaced.order_id} is placed. You'll pay the seller at pickup.`}{" "}
          Message the seller from Messages or the item page to arrange pickup.
        </p>
      )}
      {error && <p className="error-box">{error}</p>}

      {orders.length === 0 && (
        <div className="empty-state">
          <h3>No orders yet</h3>
          <p>Items you buy will show up here.</p>
        </div>
      )}

      <div className="order-cards">
        {orders.map((order) => (
          <div key={order.order_id} className="order-card">
            <div className="order-card-top">
              <strong>Order #{order.order_id}</strong>
              <span>{timeAgo(order.created_at)}</span>
              <span className={order.status === "Paid" ? "status-pill status-paid" : "status-pill status-reviewed"}>
                {order.status}
              </span>
              <strong className="order-total">{formatPrice(order.total_amount)}</strong>
            </div>
            <div className="order-list">
              {order.items.map((item) => (
                <div key={item.order_item_id} className="order-row">
                  <button className="order-thumb" onClick={() => onOpen(item.product_id)} aria-label={`Open ${item.product_name}`}>
                    {item.cover_photo ? <img src={mediaUrl(item.cover_photo)} alt="" /> : <span className="no-photo">—</span>}
                  </button>
                  <div className="order-row-text">
                    <strong>{item.product_name}</strong>
                    <span>{item.quantity} × {formatPrice(item.unit_price)} · Sold by {sellerName(item)}</span>
                    <span>{item.seller_email}</span>
                  </div>
                  <span className="order-amount">{formatPrice(Number(item.unit_price) * item.quantity)}</span>
                </div>
              ))}
            </div>
            <p className="order-payment">
              {order.card_last4
                ? `Paid with ${order.card_brand} ending ${order.card_last4} · Ref ${order.reference}`
                : "Pay the seller at pickup"}
            </p>
            {order.meetup_spot && (
              <p className="order-meetup">
                Meetup requested: <strong>{order.meetup_spot}</strong>
                {order.meetup_times && <> · {order.meetup_times}</>}
              </p>
            )}
            {order.pickup_note && <p className="order-note">Your note: {order.pickup_note}</p>}
          </div>
        ))}
      </div>
    </div>
  );
}

export default OrdersPage;
