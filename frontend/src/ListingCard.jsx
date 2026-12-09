import { mediaUrl, formatPrice, timeAgo } from "./helpers";
import SaveButton from "./SaveButton";

function ListingCard({ item, onOpen, onReport, getToken, showSave, showStock }) {
  const stock = Number(item.stock_quantity);
  const isSold = item.status === "sold";

  return (
    <div className="listing-card">
      <button className="listing-open" onClick={() => onOpen(item.product_id)}>
        <div className="listing-photo">
          {item.cover_photo ? (
            <img src={mediaUrl(item.cover_photo)} alt="" loading="lazy" onError={(e) => e.target.classList.add("photo-missing")} />
          ) : (
            <span className="no-photo">No photo</span>
          )}
          {Number(item.chat_count) > 0 && (
            <span className="chat-badge">
              {item.chat_count} {Number(item.chat_count) === 1 ? "chat" : "chats"}
            </span>
          )}
          {item.seller_type === "bookstore" && <span className="bookstore-badge">SLU Bookstore</span>}
          {isSold && <span className="soldout-badge sold-badge">Sold</span>}
          {showStock && !isSold && stock === 0 && <span className="soldout-badge">Sold out</span>}
        </div>
        <div className="listing-info">
          <span className="listing-price">{formatPrice(item.price)}</span>
          <span className="listing-name">{item.name}</span>
          {item.reason && <span className="listing-reason">{item.reason}</span>}
          <span className="listing-meta">
            {item.category} · {item.condition}
          </span>
          {isSold ? (
            <span className="listing-time">Sold {timeAgo(item.sold_at)}</span>
          ) : showStock ? (
            <span className="listing-time">
              <span className="stock-pill">{stock} left</span>
              {Number(item.sold_count) > 0 ? ` ${item.sold_count} sold` : ""}
            </span>
          ) : (
            <span className="listing-time">
              {stock > 1 ? `${stock} available · ` : ""}{timeAgo(item.created_at)}
            </span>
          )}
        </div>
      </button>

      {onReport && (
        <button className="card-report" onClick={() => onReport(item)} aria-label={`Report ${item.name}`} title="Report this listing">
          ⚑
        </button>
      )}

      {showSave && <SaveButton item={item} getToken={getToken} />}
    </div>
  );
}

export default ListingCard;
