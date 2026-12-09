import { useState } from "react";
import { callApi } from "./api";

function SaveButton({ item, getToken, large }) {
  const [saved, setSaved] = useState(Boolean(item.is_saved));
  const [busy, setBusy] = useState(false);

  async function toggle(event) {
    event.stopPropagation();
    setBusy(true);
    try {
      const token = await getToken();
      await callApi(`/products/${item.product_id}/save`, token, saved ? "DELETE" : "POST");
      setSaved(!saved);
    } catch (err) {
      setSaved(saved);
    }
    setBusy(false);
  }

  const label = saved ? `Remove ${item.name} from saved` : `Save ${item.name}`;

  if (large) {
    return (
      <button className={saved ? "button-plain saved-button is-saved" : "button-plain saved-button"} onClick={toggle} disabled={busy}>
        {saved ? "♥ Saved" : "♡ Save"}
      </button>
    );
  }

  return (
    <button className={saved ? "card-save is-saved" : "card-save"} onClick={toggle} disabled={busy} aria-label={label} aria-pressed={saved}>
      {saved ? "♥" : "♡"}
    </button>
  );
}

export default SaveButton;
