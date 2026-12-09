import { useEffect, useState } from "react";
import { callApi } from "./api";
import { CATEGORIES, CONDITIONS } from "./options";
import ListingCard from "./ListingCard";
import RecommendedRow from "./RecommendedRow";

const SORTS = [
  { value: "", label: "Best match" },
  { value: "newest", label: "Newest" },
  { value: "price_low", label: "Price: low to high" },
  { value: "price_high", label: "Price: high to low" },
];

const EMPTY_FILTERS = { seller: "", category: "", condition: "", minPrice: "", maxPrice: "", sort: "" };

function BuyTab({ getToken, onOpen, onReport, myEmail }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [searchText, setSearchText] = useState("");
  const [searchedFor, setSearchedFor] = useState("");
  const [filters, setFilters] = useState(EMPTY_FILTERS);

  useEffect(() => {
    loadItems(searchedFor, filters);
  }, [filters]);

  async function loadItems(text, chosen) {
    const params = new URLSearchParams();
    if (text.trim() !== "") params.set("q", text.trim());
    if (chosen.seller) params.set("seller", chosen.seller);
    if (chosen.category) params.set("category", chosen.category);
    if (chosen.condition) params.set("condition", chosen.condition);
    if (chosen.minPrice !== "") params.set("min_price", chosen.minPrice);
    if (chosen.maxPrice !== "") params.set("max_price", chosen.maxPrice);
    if (chosen.sort) params.set("sort", chosen.sort);

    setLoading(true);
    setError("");
    try {
      const token = await getToken();
      const data = await callApi("/products?" + params.toString(), token);
      setItems(data);
    } catch (err) {
      setError(err.message);
      setItems([]);
    }
    setLoading(false);
  }

  function handleSearch(event) {
    event.preventDefault();
    setSearchedFor(searchText);
    loadItems(searchText, filters);
  }

  function changeFilter(name, value) {
    setFilters({ ...filters, [name]: value });
  }

  function clearAll() {
    setSearchText("");
    setSearchedFor("");
    setFilters({ ...EMPTY_FILTERS });
  }

  const hasFilters = searchedFor !== "" || JSON.stringify(filters) !== JSON.stringify(EMPTY_FILTERS);

  let heading = "Today's picks";
  if (filters.seller === "bookstore" && searchedFor.trim() === "") {
    heading = "SLU Bookstore";
  } else if (searchedFor.trim() !== "") {
    heading = `Results for "${searchedFor.trim()}"`;
  } else if (hasFilters) {
    heading = "Filtered listings";
  }

  return (
    <div>
      <div className="search-panel">
        <form className="search-bar" onSubmit={handleSearch} role="search">
          <input
            type="search"
            value={searchText}
            onChange={(e) => setSearchText(e.target.value)}
            placeholder="Search textbooks, furniture, electronics..."
            aria-label="Search listings"
          />
          <button type="submit" className="button-dark">Search</button>
        </form>

        <div className="filter-row">
          <select value={filters.seller} onChange={(e) => changeFilter("seller", e.target.value)} aria-label="Seller">
            <option value="">All sellers</option>
            <option value="students">Students</option>
            <option value="bookstore">SLU Bookstore</option>
          </select>

          <select value={filters.category} onChange={(e) => changeFilter("category", e.target.value)} aria-label="Type">
            <option value="">All types</option>
            {CATEGORIES.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          <select value={filters.condition} onChange={(e) => changeFilter("condition", e.target.value)} aria-label="Condition">
            <option value="">Any condition</option>
            {CONDITIONS.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          <div className="price-range">
            <input
              type="number"
              min="0"
              value={filters.minPrice}
              onChange={(e) => changeFilter("minPrice", e.target.value)}
              placeholder="Min $"
              aria-label="Minimum price"
            />
            <span>to</span>
            <input
              type="number"
              min="0"
              value={filters.maxPrice}
              onChange={(e) => changeFilter("maxPrice", e.target.value)}
              placeholder="Max $"
              aria-label="Maximum price"
            />
          </div>

          <select value={filters.sort} onChange={(e) => changeFilter("sort", e.target.value)} aria-label="Sort by">
            {SORTS.map((s) => (
              <option key={s.value} value={s.value}>{s.label}</option>
            ))}
          </select>

          {hasFilters && (
            <button type="button" className="button-plain clear-button" onClick={clearAll}>
              Clear all
            </button>
          )}
        </div>
      </div>

      {!hasFilters && (
        <RecommendedRow
          title="Recommended for you"
          subtitle="Based on what you view, save and buy"
          path="/recommendations"
          getToken={getToken}
          onOpen={onOpen}
        />
      )}

      <div className="section-header">
        <h2>{heading}</h2>
        <span className="section-count">
          {loading ? "Searching..." : `${items.length} ${items.length === 1 ? "listing" : "listings"}`}
        </span>
      </div>

      {error && <p className="error-box">{error}</p>}

      {!loading && items.length === 0 && !error && (
        <div className="empty-state">
          {hasFilters ? (
            <>
              <h3>No listings match</h3>
              <p>Try a different word, or clear the filters.</p>
            </>
          ) : (
            <>
              <h3>No listings yet</h3>
              <p>Items posted by SLU students will show up here.</p>
            </>
          )}
        </div>
      )}

      <div className="listing-grid">
        {items.map((item) => (
          <ListingCard
            key={item.product_id}
            item={item}
            onOpen={onOpen}
            onReport={item.seller_email === myEmail ? null : onReport}
            getToken={getToken}
            showSave={item.seller_email !== myEmail}
          />
        ))}
      </div>
    </div>
  );
}

export default BuyTab;
