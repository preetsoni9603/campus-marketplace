import { useEffect, useState } from "react";
import { callApi } from "./api";
import { mediaUrl, formatPrice, timeAgo, nameFromEmail } from "./helpers";
import ChatBox from "./ChatBox";

const FILTERS = [
  { id: "all", label: "All" },
  { id: "selling", label: "Selling" },
  { id: "buying", label: "Buying" },
];

function personName(chat) {
  if (chat.other_type === "bookstore") {
    return "SLU Bookstore";
  }
  return nameFromEmail(chat.other_email);
}

function MessagesPage({ getToken, onOpen, onRead }) {
  const [chats, setChats] = useState(null);
  const [filter, setFilter] = useState("all");
  const [selectedId, setSelectedId] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    loadChats();
    const timer = setInterval(loadChats, 5000);
    return () => clearInterval(timer);
  }, []);

  async function loadChats() {
    try {
      const token = await getToken();
      const data = await callApi("/conversations", token);
      setChats(data);
    } catch (err) {
      setError(err.message);
    }
  }

  function openChat(chat) {
    setSelectedId(chat.conversation_id);
    setChats((old) => old.map((c) => (c.conversation_id === chat.conversation_id ? { ...c, unread: 0 } : c)));
    setTimeout(onRead, 1000);
  }

  if (!chats) {
    return <p className="empty-text">Loading your messages...</p>;
  }

  const shown = chats.filter((c) => filter === "all" || c.role === filter);
  const selected = chats.find((c) => c.conversation_id === selectedId);
  const sellingUnread = chats.filter((c) => c.role === "selling").reduce((sum, c) => sum + Number(c.unread), 0);

  return (
    <div>
      <div className="section-header">
        <h2>Messages</h2>
        {sellingUnread > 0 && (
          <span className="section-count">
            {sellingUnread} new {sellingUnread === 1 ? "message" : "messages"} about your items
          </span>
        )}
      </div>

      {error && <p className="error-box">{error}</p>}

      {chats.length === 0 && (
        <div className="empty-state">
          <h3>No messages yet</h3>
          <p>When someone messages you about an item you're selling, it shows up here.</p>
        </div>
      )}

      {chats.length > 0 && (
        <div className={selected ? "inbox inbox-open" : "inbox"}>
          <div className="inbox-list">
            <div className="inbox-filters">
              {FILTERS.map((f) => (
                <button
                  key={f.id}
                  className={filter === f.id ? "filter-chip active" : "filter-chip"}
                  onClick={() => setFilter(f.id)}
                >
                  {f.label}
                </button>
              ))}
            </div>

            {shown.length === 0 && <p className="empty-text inbox-empty">No chats here.</p>}

            {shown.map((chat) => (
              <button
                key={chat.conversation_id}
                className={chat.conversation_id === selectedId ? "inbox-item active" : "inbox-item"}
                onClick={() => openChat(chat)}
              >
                <span className="inbox-thumb">
                  {chat.cover_photo ? <img src={mediaUrl(chat.cover_photo)} alt="" /> : <span className="no-photo">—</span>}
                </span>
                <span className="inbox-text">
                  <span className="inbox-top">
                    <strong>{personName(chat)}</strong>
                    <span className="inbox-time">{timeAgo(chat.last_message_at)}</span>
                  </span>
                  <span className="inbox-product">
                    {chat.role === "selling" ? "Your item: " : ""}{chat.product_name}
                    {chat.product_status === "sold" && <span className="sold-tag">Sold</span>}
                  </span>
                  <span className={Number(chat.unread) > 0 ? "inbox-preview unread" : "inbox-preview"}>
                    {chat.last_is_mine ? "You: " : ""}{chat.last_message}
                  </span>
                </span>
                {Number(chat.unread) > 0 && <span className="unread-dot">{chat.unread}</span>}
              </button>
            ))}
          </div>

          <div className="inbox-chat">
            {!selected && <p className="chat-empty inbox-placeholder">Pick a chat to read and reply.</p>}

            {selected && (
              <div>
                <button className="back-link inbox-back" onClick={() => setSelectedId(null)}>← All messages</button>
                <div className="inbox-chat-header">
                  <div>
                    <strong>{personName(selected)}</strong>
                    <span>{selected.other_email}</span>
                  </div>
                  <span className="inbox-chat-item">
                    {selected.product_name} · {formatPrice(selected.price)}
                    {(selected.product_status === "active" || selected.role === "selling") && (
                      <button className="inline-link" onClick={() => onOpen(selected.product_id)}>View item</button>
                    )}
                  </span>
                </div>
                <ChatBox
                  key={selected.conversation_id}
                  getToken={getToken}
                  conversationId={selected.conversation_id}
                  placeholder="No messages yet."
                />
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default MessagesPage;
