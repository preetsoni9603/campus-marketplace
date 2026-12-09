import { useEffect, useState } from "react";
import { callApi } from "./api";

function AiSummary({ productId, getToken, isMine }) {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadSummary();
  }, [productId]);

  async function loadSummary() {
    setLoading(true);
    try {
      const token = await getToken();
      const data = await callApi(`/products/${productId}/ai-summary`, token);
      setResult(data);
    } catch (err) {
      setResult(null);
    }
    setLoading(false);
  }

  if (loading) {
    return (
      <div className="ai-summary">
        <h3>✨ AI overview</h3>
        <p className="ai-loading">AI is looking at the photos and reading the listing...</p>
      </div>
    );
  }

  if (!result || !result.summary) {
    if (isMine && result && result.source === "off") {
      return (
        <div className="ai-summary ai-summary-off">
          <h3>✨ AI overview</h3>
          <p>An AI overview of your photos and description will show here once the Claude API key is added.</p>
        </div>
      );
    }
    return null;
  }

  return (
    <div className="ai-summary">
      <h3>✨ AI overview</h3>
      <p>{result.summary}</p>
      <span className="ai-note">Written by AI from the photos and description. It can make mistakes.</span>
    </div>
  );
}

export default AiSummary;
