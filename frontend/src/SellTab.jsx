import { useEffect, useState } from "react";
import { callApi } from "./api";
import AddItemForm from "./AddItemForm";
import ListingCard from "./ListingCard";

function SellTab({ getToken, onOpen }) {
  const [items, setItems] = useState([]);
  const [showForm, setShowForm] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    loadMyItems();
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

  function handleAdded() {
    setShowForm(false);
    setMessage("Your item is posted.");
    loadMyItems();
  }

  function openForm() {
    setMessage("");
    setShowForm(true);
  }

  if (showForm) {
    return <AddItemForm getToken={getToken} onAdded={handleAdded} onCancel={() => setShowForm(false)} />;
  }

  return (
    <div>
      <div className="section-header">
        <h2>Your listings</h2>
        <button className="button-yellow" onClick={openForm}>+ Add item</button>
      </div>

      {message && <p className="success-box">{message}</p>}
      {error && <p className="error-box">{error}</p>}

      {items.length === 0 && (
        <div className="empty-state">
          <h3>You haven't listed anything yet</h3>
          <p>Click "Add item" to sell something to other SLU students.</p>
        </div>
      )}

      <div className="listing-grid">
        {items.map((item) => (
          <ListingCard key={item.product_id} item={item} onOpen={onOpen} />
        ))}
      </div>
    </div>
  );
}

export default SellTab;
