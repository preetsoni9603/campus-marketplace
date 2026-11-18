import { useEffect, useState } from "react";
import { callApi } from "./api";
import { nameFromEmail, timeAgo } from "./helpers";
import ChatBox from "./ChatBox";

function ProductChat({ product, getToken }) {
  const [conversations, setConversations] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadConversations();
    if (product.is_mine) {
      const timer = setInterval(loadConversations, 5000);
      return () => clearInterval(timer);
    }
  }, [product.product_id]);

  async function loadConversations() {
    try {
      const token = await getToken();
      const data = await callApi(`/products/${product.product_id}/conversations`, token);
      setConversations(data);
      if (!product.is_mine && data.length > 0) {
        setSelectedId(data[0].conversation_id);
      }
    } catch (err) {
      setConversations([]);
    }
    setLoading(false);
  }

  async function startConversation() {
    const token = await getToken();
    const conversation = await callApi(`/products/${product.product_id}/conversations`, token, "POST");
    setSelectedId(conversation.conversation_id);
    return conversation.conversation_id;
  }

  if (loading) {
    return null;
  }

  if (!product.is_mine) {
    return (
      <div className="product-chat">
        <h3>Message the seller</h3>
        <ChatBox
          getToken={getToken}
          conversationId={selectedId}
          onFirstMessage={startConversation}
          placeholder={`Send ${nameFromEmail(product.seller_email)} a message about this item.`}
        />
      </div>
    );
  }

  const selected = conversations.find((c) => c.conversation_id === selectedId);

  return (
    <div className="product-chat">
      <h3>Messages from buyers</h3>

      {conversations.length === 0 && (
        <p className="chat-empty">No messages yet. Buyers who message you about this item will show up here.</p>
      )}

      {!selected && conversations.length > 0 && (
        <div className="chat-list">
          {conversations.map((c) => (
            <button key={c.conversation_id} className="chat-list-item" onClick={() => setSelectedId(c.conversation_id)}>
              <span className="avatar">{nameFromEmail(c.buyer_email).charAt(0).toUpperCase()}</span>
              <span className="chat-list-text">
                <strong>{nameFromEmail(c.buyer_email)}</strong>
                <span>{c.last_message || "No messages yet"}</span>
              </span>
              {c.last_message_at && <span className="chat-list-time">{timeAgo(c.last_message_at)}</span>}
            </button>
          ))}
        </div>
      )}

      {selected && (
        <div>
          <button className="back-link" onClick={() => setSelectedId(null)}>← All messages</button>
          <p className="chat-with">Chat with <strong>{selected.buyer_email}</strong></p>
          <ChatBox getToken={getToken} conversationId={selected.conversation_id} placeholder="No messages yet." />
        </div>
      )}
    </div>
  );
}

export default ProductChat;
