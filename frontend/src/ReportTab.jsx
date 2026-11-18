import { useEffect, useState } from "react";
import { callApi } from "./api";
import { timeAgo } from "./helpers";

const REPORT_CATEGORIES = [
  "Scam or suspicious listing",
  "Prohibited or unsafe item",
  "Harassment or abusive messages",
  "Something isn't working",
  "Other",
];

function ReportTab({ getToken, listing, onClearListing }) {
  const [category, setCategory] = useState(listing ? "Scam or suspicious listing" : "");
  const [details, setDetails] = useState("");
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [sending, setSending] = useState(false);
  const [myReports, setMyReports] = useState([]);

  useEffect(() => {
    loadMyReports();
  }, []);

  useEffect(() => {
    if (listing) {
      setCategory("Scam or suspicious listing");
    }
  }, [listing]);

  async function loadMyReports() {
    try {
      const token = await getToken();
      const data = await callApi("/reports/mine", token);
      setMyReports(data);
    } catch (err) {
      setMyReports([]);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    setSending(true);

    const report = {
      category: category,
      details: details,
      product_id: listing ? listing.product_id : null,
    };

    try {
      const token = await getToken();
      const saved = await callApi("/reports", token, "POST", report);
      setMessage(`Thanks. Report #${saved.report_id} was sent to the SLU Marketplace team.`);
      setCategory("");
      setDetails("");
      onClearListing();
      loadMyReports();
    } catch (err) {
      setError(err.message);
    }
    setSending(false);
  }

  return (
    <div className="info-page">
      <div className="info-header">
        <h2>Report an Issue</h2>
        <p>Tell us about a suspicious listing, an unsafe item, a problem with another user, or something on the site that isn't working.</p>
      </div>

      <p className="emergency-note">
        If you are in danger, call 911 or SLU DPS at <a href="tel:314-977-3000">314-977-3000</a>.
      </p>

      {message && <p className="success-box">{message}</p>}

      <form className="item-form report-form" onSubmit={handleSubmit}>
        <section className="form-section">
          {listing && (
            <div className="report-listing">
              <span>Reporting listing: <strong>{listing.name}</strong></span>
              <button type="button" className="button-plain" onClick={onClearListing}>Remove</button>
            </div>
          )}

          <fieldset>
            <legend>What's the problem?</legend>
            <div className="condition-options">
              {REPORT_CATEGORIES.map((c) => (
                <label key={c} className={category === c ? "condition-pill selected" : "condition-pill"}>
                  <input type="radio" name="category" value={c} checked={category === c} onChange={(e) => setCategory(e.target.value)} required />
                  {c}
                </label>
              ))}
            </div>
          </fieldset>

          <label>
            Details
            <textarea
              value={details}
              onChange={(e) => setDetails(e.target.value)}
              rows={5}
              minLength={10}
              maxLength={2000}
              placeholder="What happened? Include the listing name or the person's email if it helps."
              required
            />
          </label>

          {error && <p className="error-box">{error}</p>}

          <div className="form-buttons">
            <button type="submit" className="button-yellow" disabled={sending}>
              {sending ? "Sending..." : "Send report"}
            </button>
          </div>
        </section>
      </form>

      {myReports.length > 0 && (
        <section className="info-group">
          <h3>Your reports</h3>
          <div className="report-list">
            {myReports.map((r) => (
              <div key={r.report_id} className="report-item">
                <div className="report-item-top">
                  <strong>#{r.report_id} · {r.category}</strong>
                  <span className={`status-pill status-${r.status.toLowerCase()}`}>{r.status}</span>
                </div>
                {r.product_name && <span className="report-meta">Listing: {r.product_name}</span>}
                <p>{r.details}</p>
                <span className="report-meta">Sent {timeAgo(r.created_at)}</span>
              </div>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

export default ReportTab;
