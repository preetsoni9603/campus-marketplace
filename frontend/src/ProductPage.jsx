import { useEffect, useState } from "react";
import { callApi } from "./api";
import { mediaUrl, formatPrice, timeAgo, nameFromEmail } from "./helpers";
import ProductChat from "./ProductChat";

function ProductPage({ productId, getToken, onBack, onReport }) {
  const [product, setProduct] = useState(null);
  const [current, setCurrent] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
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

        <div className="product-details">
          <h1>{product.name}</h1>
          <p className="product-price">{formatPrice(product.price)}</p>
          <p className="product-posted">Listed {timeAgo(product.created_at)}</p>

          <div className="detail-chips">
            <span className="chip">{product.condition}</span>
            <span className="chip">{product.category}</span>
          </div>

          <h3>Description</h3>
          <p className="product-description">{product.description}</p>

          <div className="seller-card">
            <span className="avatar">{nameFromEmail(product.seller_email).charAt(0).toUpperCase()}</span>
            <div>
              <strong>{product.is_mine ? "You" : nameFromEmail(product.seller_email)}</strong>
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
    </div>
  );
}

export default ProductPage;
