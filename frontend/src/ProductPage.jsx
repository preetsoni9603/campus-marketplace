import { useEffect, useState } from "react";
import { callApi } from "./api";
import { mediaUrl, formatPrice, timeAgo, nameFromEmail, sellerName } from "./helpers";
import ProductChat from "./ProductChat";
import SaveButton from "./SaveButton";
import RecommendedRow from "./RecommendedRow";
import AiSummary from "./AiSummary";

function ProductPage({ productId, getToken, onBack, onOpen, onReport, onEdit, onDeleted, onCartChange, onOpenCart }) {
  const [product, setProduct] = useState(null);
  const [current, setCurrent] = useState(0);
  const [error, setError] = useState("");
  const [quantity, setQuantity] = useState(1);
  const [cartMessage, setCartMessage] = useState("");
  const [cartError, setCartError] = useState("");
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [showSoldForm, setShowSoldForm] = useState(false);
  const [soldQuantity, setSoldQuantity] = useState(1);
  const [soldTo, setSoldTo] = useState("");
  const [relistQuantity, setRelistQuantity] = useState("1");
  const [ownerMessage, setOwnerMessage] = useState("");

  useEffect(() => {
    window.scrollTo(0, 0);
    loadProduct();
  }, [productId]);

  async function loadProduct() {
    try {
      const token = await getToken();
      const data = await callApi(`/products/${productId}`, token);
      setProduct(data);
    } catch (err) {
      setError(err.message);
    }
  }

  async function addToCart() {
    setCartMessage("");
    setCartError("");
    try {
      const token = await getToken();
      await callApi("/cart", token, "POST", { product_id: product.product_id, quantity: quantity });
      setCartMessage("Added to your cart.");
      onCartChange();
    } catch (err) {
      setCartError(err.message);
    }
  }

  async function deleteListing() {
    try {
      const token = await getToken();
      await callApi(`/products/${product.product_id}`, token, "DELETE");
      onDeleted();
    } catch (err) {
      setCartError(err.message);
    }
  }

  async function markSold(event) {
    event.preventDefault();
    setCartError("");
    setOwnerMessage("");
    try {
      const token = await getToken();
      const result = await callApi(`/products/${product.product_id}/sold`, token, "POST", {
        quantity: Number(soldQuantity),
        sold_to: soldTo,
      });
      const left = result.product.stock_quantity;
      setOwnerMessage(
        `Marked ${soldQuantity} sold to ${soldTo.trim()}. ` +
          (left > 0 ? `${left} left for sale.` : "This item is now sold out and hidden from buyers.")
      );
      setShowSoldForm(false);
      setSoldQuantity(1);
      setSoldTo("");
      loadProduct();
    } catch (err) {
      setCartError(err.message);
    }
  }

  async function relist() {
    setCartError("");
    setOwnerMessage("");
    try {
      const token = await getToken();
      await callApi(`/products/${product.product_id}/relist`, token, "POST", { quantity: Number(relistQuantity) });
      setOwnerMessage("Your item is back on sale.");
      loadProduct();
    } catch (err) {
      setCartError(err.message);
    }
  }

  if (error) {
    return (
      <div>
        <button className="back-link" onClick={onBack}>← Back</button>
        <p className="error-box">{error}</p>
      </div>
    );
  }

  if (!product) {
    return <p className="empty-text">Loading...</p>;
  }

  const stock = Number(product.stock_quantity);
  const isSold = product.status === "sold";
  const slides = product.photos.map((p) => ({ type: "photo", file: p }));
  if (product.video) {
    slides.push({ type: "video", file: product.video });
  }
  const slide = slides[current];

  function showPrevious() {
    setCurrent((current - 1 + slides.length) % slides.length);
  }

  function showNext() {
    setCurrent((current + 1) % slides.length);
  }

  return (
    <div>
      <button className="back-link" onClick={onBack}>← Back</button>

      <div className="product-page">
        <div className="gallery">
          <div className="gallery-main">
            {!slide && <span className="no-photo">No photo</span>}
            {slide && slide.type === "photo" && <img src={mediaUrl(slide.file)} alt={product.name} />}
            {slide && slide.type === "video" && <video src={mediaUrl(slide.file)} controls />}
            {slides.length > 1 && (
              <>
                <button className="gallery-arrow left" onClick={showPrevious} aria-label="Previous">‹</button>
                <button className="gallery-arrow right" onClick={showNext} aria-label="Next">›</button>
                <span className="gallery-count">{current + 1} / {slides.length}</span>
              </>
            )}
          </div>

          {slides.length > 1 && (
            <div className="gallery-thumbs">
              {slides.map((s, index) => (
                <button
                  key={s.file}
                  className={index === current ? "gallery-thumb active" : "gallery-thumb"}
                  onClick={() => setCurrent(index)}
                  aria-label={s.type === "video" ? "Show video" : `Show photo ${index + 1}`}
                >
                  {s.type === "photo" ? <img src={mediaUrl(s.file)} alt="" /> : <span className="thumb-video">▶</span>}
                </button>
              ))}
            </div>
          )}
        </div>

        <div className="product-about">
          <h3>Description</h3>
          <p className="product-description">{product.description}</p>
          <AiSummary productId={product.product_id} getToken={getToken} isMine={product.is_mine} />
        </div>

        <div className="product-details">
          <h1>{product.name}</h1>
          <p className="product-price">{formatPrice(product.price)}</p>
          <p className="product-posted">Listed {timeAgo(product.created_at)}</p>

          <div className="detail-chips">
            {product.seller_type === "bookstore" && <span className="chip chip-bookstore">Official SLU Bookstore</span>}
            <span className="chip">{product.condition}</span>
            <span className="chip">{product.category}</span>
          </div>

          {isSold ? (
            <p className="sold-banner">Sold out {timeAgo(product.sold_at)}. Only you can see this listing.</p>
          ) : (
            <p className={stock > 0 ? "stock-line" : "stock-line sold-out"}>
              {stock > 0 ? (stock === 1 ? "1 left" : `${stock} left`) : "Sold out"}
            </p>
          )}

          {!product.is_mine && stock > 0 && (
            <div className="buy-box">
              <label className="qty-label">
                Qty
                <select value={quantity} onChange={(e) => setQuantity(Number(e.target.value))}>
                  {Array.from({ length: Math.min(stock, 10) }, (_, i) => i + 1).map((n) => (
                    <option key={n} value={n}>{n}</option>
                  ))}
                </select>
              </label>
              <button className="button-yellow" onClick={addToCart}>Add to cart</button>
              <SaveButton item={product} getToken={getToken} large={true} />
            </div>
          )}

          {!product.is_mine && stock === 0 && <SaveButton item={product} getToken={getToken} large={true} />}

          {cartMessage && (
            <p className="success-box">
              {cartMessage} <button className="inline-link" onClick={onOpenCart}>View cart</button>
            </p>
          )}
          {cartError && <p className="error-box">{cartError}</p>}

          {ownerMessage && <p className="success-box">{ownerMessage}</p>}

          {product.is_mine && isSold && (
            <div className="owner-box">
              <label className="qty-label">
                Quantity
                <input
                  className="qty-input"
                  type="number"
                  min="1"
                  value={relistQuantity}
                  onChange={(e) => setRelistQuantity(e.target.value)}
                />
              </label>
              <button className="button-plain" onClick={relist}>Put it back on sale</button>
            </div>
          )}

          {product.is_mine && !isSold && showSoldForm && (
            <form className="sold-form" onSubmit={markSold}>
              <h3>Mark as sold</h3>
              <div className="sold-form-row">
                <label>
                  Quantity sold
                  <select value={soldQuantity} onChange={(e) => setSoldQuantity(e.target.value)}>
                    {Array.from({ length: Math.min(stock, 50) }, (_, i) => i + 1).map((n) => (
                      <option key={n} value={n}>{n}</option>
                    ))}
                  </select>
                </label>
                <label>
                  Sold to
                  <input
                    type="text"
                    value={soldTo}
                    maxLength={100}
                    onChange={(e) => setSoldTo(e.target.value)}
                    placeholder="Buyer's name or email"
                    required
                  />
                </label>
              </div>
              <p className="form-hint">
                {stock - soldQuantity > 0
                  ? `${stock - soldQuantity} will stay for sale.`
                  : "This sells the last one, so the item will be hidden from buyers."}
              </p>
              <div className="owner-box">
                <button type="submit" className="button-yellow">Save sale</button>
                <button type="button" className="button-plain" onClick={() => setShowSoldForm(false)}>Cancel</button>
              </div>
            </form>
          )}

          {product.is_mine && !isSold && !showSoldForm && (
            <div className="owner-box">
              <button className="button-yellow" onClick={() => setShowSoldForm(true)}>Mark as sold</button>
              <button className="button-dark" onClick={() => onEdit(product)}>Edit listing</button>
              {!confirmDelete && (
                <button className="button-plain danger" onClick={() => setConfirmDelete(true)}>Delete</button>
              )}
              {confirmDelete && (
                <div className="confirm-box">
                  <span>Delete this listing? Buyers won't see it anymore.</span>
                  <button className="button-plain danger" onClick={deleteListing}>Yes, delete</button>
                  <button className="button-plain" onClick={() => setConfirmDelete(false)}>Keep it</button>
                </div>
              )}
            </div>
          )}

          <div className="seller-card">
            <span className={product.seller_type === "bookstore" ? "avatar avatar-bookstore" : "avatar"}>
              {product.seller_type === "bookstore" ? "B" : nameFromEmail(product.seller_email).charAt(0).toUpperCase()}
            </span>
            <div>
              <strong>{product.is_mine ? "You" : sellerName(product)}</strong>
              <span>{product.seller_email}</span>
            </div>
          </div>

          <ProductChat product={product} getToken={getToken} />

          {!product.is_mine && (
            <button className="report-link" onClick={() => onReport(product)}>
              Report this listing
            </button>
          )}
        </div>
      </div>

      <RecommendedRow
        title="Similar items"
        subtitle="Same type and similar words"
        path={`/products/${productId}/similar`}
        getToken={getToken}
        onOpen={onOpen}
      />
    </div>
  );
}

export default ProductPage;
