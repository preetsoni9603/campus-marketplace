import { useEffect, useState } from "react";
import { callApi } from "./api";
import ListingCard from "./ListingCard";

function SavedPage({ getToken, onOpen }) {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    loadSaved();
  }, []);

  async function loadSaved() {
    try {
      const token = await getToken();
      const data = await callApi("/saved", token);
      setItems(data);
    } catch (err) {
      setError(err.message);
    }
  }

  if (!items) {
    return <p className="empty-text">Loading saved items...</p>;
  }

  return (
    <div>
      <div className="section-header">
        <h2>Saved items</h2>
        <span className="section-count">{items.length} saved</span>
      </div>

      {error && <p className="error-box">{error}</p>}

      {items.length === 0 && (
        <div className="empty-state">
          <h3>Nothing saved yet</h3>
          <p>Tap the heart on any listing to keep it here for later.</p>
        </div>
      )}

      <div className="listing-grid">
        {items.map((item) => (
          <ListingCard key={item.product_id} item={item} onOpen={onOpen} getToken={getToken} showSave={true} />
        ))}
      </div>
    </div>
  );
}

export default SavedPage;
