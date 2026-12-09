import { useEffect, useState } from "react";
import { callApi } from "./api";
import ListingCard from "./ListingCard";

function RecommendedRow({ title, subtitle, path, getToken, onOpen }) {
  const [items, setItems] = useState([]);

  useEffect(() => {
    loadItems();
  }, [path]);

  async function loadItems() {
    try {
      const token = await getToken();
      const data = await callApi(path, token);
      setItems(data);
    } catch (err) {
      setItems([]);
    }
  }

  if (items.length === 0) {
    return null;
  }

  return (
    <section className="recommended">
      <div className="section-header">
        <div>
          <h2>{title}</h2>
          {subtitle && <p className="section-subtitle">{subtitle}</p>}
        </div>
      </div>
      <div className="recommended-row">
        {items.map((item) => (
          <ListingCard key={item.product_id} item={item} onOpen={onOpen} getToken={getToken} showSave={true} />
        ))}
      </div>
    </section>
  );
}

export default RecommendedRow;
