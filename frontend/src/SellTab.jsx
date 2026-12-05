import { useEffect, useState } from "react";
import { callApi } from "./api";
import { mediaUrl, formatPrice, timeAgo } from "./helpers";
import AddItemForm from "./AddItemForm";
import ListingCard from "./ListingCard";

function SellTab({ getToken, onOpen, isBookstore, editing, onDoneEditing }) {
  const [items, setItems] = useState([]);
  const [sales, setSales] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    loadMyItems();
    loadSales();
  }, []);

  async function loadMyItems() {
    try {
      const token = await getToken();
      const data = await callApi("/products/mine", token);
      setItems(data);
    } catch (err) {
      setError(err.message);
    }
  }

  async function loadSales() {
    try {
      const token = await getToken();
      const data = await callApi("/sales", token);
      setSales(data);
    } catch (err) {
      setSales([]);
    }
  }

  function handleAdded() {
    setShowForm(false);
    setMessage("Your item is posted.");
    loadMyItems();
  }

  function handleEdited() {
    setMessage("Your changes are saved.");
    onDoneEditing();
    loadMyItems();
  }

  function openForm() {
    setMessage("");
    setShowForm(true);
  }

  if (editing) {
    return (
      <AddItemForm getToken={getToken} existing={editing} onAdded={handleEdited} onCancel={onDoneEditing} />
    );
  }

  if (showForm) {
    return (
      <AddItemForm getToken={getToken} onAdded={handleAdded} onCancel={() => setShowForm(false)} isBookstore={isBookstore} />
    );
  }

  const activeItems = items.filter((item) => item.status !== "sold");
  const soldItems = items.filter((item) => item.status === "sold");

  return (
    <div>
      <div className="section-header">
        <h2>{isBookstore ? "SLU Bookstore listings" : "Your listings"}</h2>
        <button className="button-yellow" onClick={openForm}>+ Add item</button>
      </div>

      {message && <p className="success-box">{message}</p>}
      {error && <p className="error-box">{error}</p>}

      {activeItems.length === 0 && (
        <div className="empty-state">
          <h3>{items.length === 0 ? "You haven't listed anything yet" : "Nothing for sale right now"}</h3>
          <p>Click "Add item" to sell something to SLU students.</p>
        </div>
      )}

      <div className="listing-grid">
        {activeItems.map((item) => (
          <ListingCard key={item.product_id} item={item} onOpen={onOpen} showStock={true} />
        ))}
      </div>

      {soldItems.length > 0 && (
        <section className="info-group">
          <div className="section-header">
            <h2>Sold items</h2>
            <span className="section-count">Only you can see these</span>
          </div>
          <div className="listing-grid sold-grid">
            {soldItems.map((item) => (
              <ListingCard key={item.product_id} item={item} onOpen={onOpen} showStock={true} />
            ))}
          </div>
        </section>
      )}

      <section className="info-group">
        <div className="section-header">
          <h2>Sales</h2>
          <span className="section-count">{sales.length} {sales.length === 1 ? "sale" : "sales"}</span>
        </div>

        {sales.length === 0 && <p className="empty-text">When someone buys one of your items, it shows up here.</p>}

        <div className="order-list">
          {sales.map((sale) => (
            <div key={sale.order_item_id} className="order-row">
              <div className="order-thumb">
                {sale.cover_photo ? <img src={mediaUrl(sale.cover_photo)} alt="" /> : <span className="no-photo">—</span>}
              </div>
              <div className="order-row-text">
                <strong>{sale.product_name}</strong>
                <span>
                  {sale.quantity} × {formatPrice(sale.unit_price)} · Order #{sale.order_id} · {timeAgo(sale.created_at)}
                </span>
                <span>Buyer: {sale.buyer_email}</span>
                {sale.pickup_note && <span className="order-note">Note: {sale.pickup_note}</span>}
              </div>
              <span className="order-amount">{formatPrice(Number(sale.unit_price) * sale.quantity)}</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

export default SellTab;
