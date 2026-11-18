import { mediaUrl, formatPrice, timeAgo } from "./helpers";

function ListingCard({ item, onOpen, onReport }) {
  return (
    <div className="listing-card">
      <button className="listing-open" onClick={() => onOpen(item.product_id)}>
        <div className="listing-photo">
          {item.cover_photo ? (
            <img src={mediaUrl(item.cover_photo)} alt={item.name} loading="lazy" />
          ) : (
            <span className="no-photo">No photo</span>
          )}
          {Number(item.chat_count) > 0 && (
            <span className="chat-badge">
              {item.chat_count} {Number(item.chat_count) === 1 ? "chat" : "chats"}
            </span>
          )}
        </div>
        <div className="listing-info">
          <span className="listing-price">{formatPrice(item.price)}</span>
          <span className="listing-name">{item.name}</span>
          <span className="listing-meta">
            {item.category} · {item.condition}
          </span>
          <span className="listing-time">{timeAgo(item.created_at)}</span>
        </div>
      </button>

      {onReport && (
        <button className="card-report" onClick={() => onReport(item)} aria-label={`Report ${item.name}`}>
          ⚑ Report
        </button>
      )}
    </div>
  );
}

export default ListingCard;
