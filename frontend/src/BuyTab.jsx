import { useEffect, useState } from "react";
import { callApi } from "./api";
import ListingCard from "./ListingCard";

function BuyTab({ getToken, onOpen, onReport, myEmail }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadItems();
  }, []);

  async function loadItems() {
    try {
      const token = await getToken();
      const data = await callApi("/products", token);
      setItems(data);
    } catch (err) {
      setError(err.message);
    }
    setLoading(false);
  }

  if (loading) {
    return <p className="empty-text">Loading listings...</p>;
  }

  return (
    <div>
      <div className="section-header">
        <h2>Today's picks</h2>
        <span className="section-count">{items.length} {items.length === 1 ? "listing" : "listings"}</span>
      </div>
      {error && <p className="error-box">{error}</p>}
      {items.length === 0 && !error && (
        <div className="empty-state">
          <h3>No listings yet</h3>
          <p>Items posted by SLU students will show up here.</p>
        </div>
      )}
      <div className="listing-grid">
        {items.map((item) => (
          <ListingCard
            key={item.product_id}
            item={item}
            onOpen={onOpen}
            onReport={item.seller_email === myEmail ? null : onReport}
          />
        ))}
      </div>
    </div>
  );
}

export default BuyTab;
