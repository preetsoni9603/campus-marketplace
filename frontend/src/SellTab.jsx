import { useEffect, useState } from "react";
import { callApi } from "./api";
import { mediaUrl, formatPrice } from "./helpers";
import AddItemForm from "./AddItemForm";
import ListingCard from "./ListingCard";

const VIEWS = [
  { id: "listings", label: "For sale" },
  { id: "sold", label: "Sold items" },
  { id: "soldTo", label: "Sold to" },
];

function saleMethod(sale) {
  if (sale.sale_type === "in_person") {
    return "Marked sold";
  }
  return sale.payment_method === "card" ? "Online · paid by card" : "Online · pay at pickup";
}

function SellTab({ getToken, onOpen, isBookstore, editing, onDoneEditing }) {
  const [items, setItems] = useState([]);
  const [sales, setSales] = useState([]);
  const [view, setView] = useState("listings");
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
  const unitsLeft = activeItems.reduce((sum, item) => sum + Number(item.stock_quantity), 0);
  const unitsSold = sales.reduce((sum, sale) => sum + Number(sale.quantity), 0);
  const earned = sales.reduce((sum, sale) => sum + Number(sale.unit_price) * Number(sale.quantity), 0);
  const counts = { listings: activeItems.length, sold: soldItems.length, soldTo: sales.length };

  return (
    <div>
      <div className="section-header">
        <h2>{isBookstore ? "SLU Bookstore inventory" : "Your listings"}</h2>
        <button className="button-yellow" onClick={openForm}>+ Add item</button>
      </div>

      <div className="stat-row">
        <div className="stat">
          <span className="stat-value">{activeItems.length}</span>
          <span className="stat-label">Items for sale</span>
        </div>
        <div className="stat">
          <span className="stat-value">{unitsLeft}</span>
          <span className="stat-label">Units in stock</span>
        </div>
        <div className="stat">
          <span className="stat-value">{unitsSold}</span>
          <span className="stat-label">Units sold</span>
        </div>
        <div className="stat">
          <span className="stat-value">{formatPrice(earned)}</span>
          <span className="stat-label">Total sales</span>
        </div>
      </div>

      <div className="sub-tabs" role="tablist">
        {VIEWS.map((v) => (
          <button
            key={v.id}
            role="tab"
            aria-selected={view === v.id}
            className={view === v.id ? "filter-chip active" : "filter-chip"}
            onClick={() => setView(v.id)}
          >
            {v.label} <span className="chip-count">{counts[v.id]}</span>
          </button>
        ))}
      </div>

      {message && <p className="success-box">{message}</p>}
      {error && <p className="error-box">{error}</p>}

      {view === "listings" && (
        <>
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
        </>
      )}

      {view === "sold" && (
        <>
          {soldItems.length === 0 && (
            <div className="empty-state">
              <h3>No sold out items</h3>
              <p>When every unit of an item is sold, it moves here. Only you can see these.</p>
            </div>
          )}
          <div className="listing-grid sold-grid">
            {soldItems.map((item) => (
              <ListingCard key={item.product_id} item={item} onOpen={onOpen} showStock={true} />
            ))}
          </div>
        </>
      )}

      {view === "soldTo" && (
        <>
          {sales.length === 0 && (
            <div className="empty-state">
              <h3>No sales yet</h3>
              <p>Online orders and items you mark as sold show up here with the buyer and quantity.</p>
            </div>
          )}

          {sales.length > 0 && (
            <div className="table-card">
              <table className="sales-table">
                <thead>
                  <tr>
                    <th>Item</th>
                    <th>Sold to</th>
                    <th>Qty</th>
                    <th>Total</th>
                    <th>How</th>
                    <th>Date</th>
                  </tr>
                </thead>
                <tbody>
                  {sales.map((sale) => (
                    <tr key={sale.sale_key}>
                      <td data-label="Item">
                        <button className="table-item" onClick={() => onOpen(sale.product_id)}>
                          <span className="table-thumb">
                            {sale.cover_photo ? <img src={mediaUrl(sale.cover_photo)} alt="" /> : null}
                          </span>
                          {sale.product_name}
                        </button>
                      </td>
                      <td data-label="Sold to">
                        {sale.sold_to}
                        {sale.meetup_spot && (
                          <span className="table-note">
                            Meetup: {sale.meetup_spot}{sale.meetup_times ? ` · ${sale.meetup_times}` : ""}
                          </span>
                        )}
                        {sale.pickup_note && <span className="table-note">Note: {sale.pickup_note}</span>}
                      </td>
                      <td data-label="Qty">{sale.quantity}</td>
                      <td data-label="Total">{formatPrice(Number(sale.unit_price) * sale.quantity)}</td>
                      <td data-label="How">
                        <span className={sale.sale_type === "in_person" ? "how-pill" : "how-pill how-online"}>
                          {saleMethod(sale)}
                        </span>
                      </td>
                      <td data-label="Date">{new Date(sale.sold_at).toLocaleDateString()}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export default SellTab;
