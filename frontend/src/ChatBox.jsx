import { useEffect, useRef, useState } from "react";
import { callApi } from "./api";
import { shortTime } from "./helpers";

function ChatBox({ getToken, conversationId, onFirstMessage, placeholder }) {
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState(conversationId ? "" : "Hi, is this still available?");
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef(null);

  useEffect(() => {
    if (!conversationId) {
      setMessages([]);
      return;
    }

    loadMessages();
    const timer = setInterval(loadMessages, 3000);
    return () => clearInterval(timer);
  }, [conversationId]);

  useEffect(() => {
    if (bottomRef.current) {
      bottomRef.current.scrollTop = bottomRef.current.scrollHeight;
    }
  }, [messages.length]);

  async function loadMessages() {
    try {
      const token = await getToken();
      const data = await callApi(`/conversations/${conversationId}/messages`, token);
      setMessages(data);
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleSend(event) {
    event.preventDefault();
    if (text.trim() === "") {
      return;
    }

    setSending(true);
    setError("");
    try {
      let id = conversationId;
      if (!id) {
        id = await onFirstMessage();
      }
      const token = await getToken();
      const message = await callApi(`/conversations/${id}/messages`, token, "POST", { body: text });
      setMessages((old) => [...old, message]);
      setText("");
    } catch (err) {
      setError(err.message);
    }
    setSending(false);
  }

  return (
    <div className="chat-box">
      <div className="chat-messages" ref={bottomRef}>
        {messages.length === 0 && <p className="chat-empty">{placeholder}</p>}
        {messages.map((m) => (
          <div key={m.message_id} className={m.is_mine ? "bubble-row mine" : "bubble-row"}>
            <div className="bubble">
              <span>{m.body}</span>
              <span className="bubble-time">{shortTime(m.created_at)}</span>
            </div>
          </div>
        ))}
      </div>

      {error && <p className="error-box">{error}</p>}

      <form className="chat-form" onSubmit={handleSend}>
        <input
          type="text"
          value={text}
          onChange={(e) => setText(e.target.value)}
          maxLength={1000}
          placeholder="Write a message..."
          aria-label="Message"
        />
        <button type="submit" className="button-dark" disabled={sending || text.trim() === ""}>
          Send
        </button>
      </form>
    </div>
  );
}

export default ChatBox;
