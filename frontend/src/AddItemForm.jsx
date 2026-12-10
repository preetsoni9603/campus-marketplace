import { useState } from "react";
import { callApi } from "./api";
import { CATEGORIES, CONDITIONS } from "./options";
import { shrinkPhoto } from "./helpers";

const MAX_PHOTOS = 10;
const MAX_VIDEO_MB = Number(import.meta.env.VITE_MAX_VIDEO_MB || 50);

function AddItemForm({ getToken, onAdded, onCancel, existing, isBookstore }) {
  const editing = Boolean(existing);
  const [name, setName] = useState(existing ? existing.name : "");
  const [description, setDescription] = useState(existing ? existing.description : "");
  const [category, setCategory] = useState(existing ? existing.category : isBookstore ? "Books" : "");
  const [price, setPrice] = useState(existing ? String(Number(existing.price)) : "");
  const [condition, setCondition] = useState(existing ? existing.condition : isBookstore ? "New" : "");
  const [stock, setStock] = useState(existing ? String(existing.stock_quantity) : "1");
  const [photos, setPhotos] = useState([]);
  const [video, setVideo] = useState(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [notes, setNotes] = useState("");
  const [writing, setWriting] = useState(false);
  const [aiMessage, setAiMessage] = useState("");
  const [aiSource, setAiSource] = useState("");

  async function writeWithAi() {
    setError("");
    setAiMessage("");
    if (name.trim().length < 3 || !category || !condition) {
      setError("Add a name, type and condition first, then the AI can write the description.");
      return;
    }
    const form = new FormData();
    form.append("name", name);
    form.append("category", category);
    form.append("condition", condition);
    form.append("notes", notes);
    if (photos.length > 0) {
      form.append("photo", await shrinkPhoto(photos[0].file));
    }
    setWriting(true);
    try {
      const token = await getToken();
      const result = await callApi("/ai/describe", token, "POST", form);
      setDescription(result.description);
      setAiSource(result.source);
      setAiMessage(result.message);
    } catch (err) {
      setError(err.message);
    }
    setWriting(false);
  }

  function addPhotos(event) {
    const chosen = Array.from(event.target.files);
    const room = MAX_PHOTOS - photos.length;
    const newPhotos = chosen.slice(0, room).map((file) => ({ file: file, preview: URL.createObjectURL(file) }));
    setPhotos([...photos, ...newPhotos]);
    if (chosen.length > room) {
      setError(`You can add up to ${MAX_PHOTOS} photos.`);
    }
    event.target.value = "";
  }

  function removePhoto(index) {
    URL.revokeObjectURL(photos[index].preview);
    setPhotos(photos.filter((_, i) => i !== index));
  }

  function removeVideo() {
    URL.revokeObjectURL(video.preview);
    setVideo(null);
  }

  function chooseVideo(event) {
    const file = event.target.files[0];
    if (file && file.size > MAX_VIDEO_MB * 1024 * 1024) {
      setError(`Video must be ${MAX_VIDEO_MB} MB or smaller.`);
    } else if (file) {
      setVideo({ file: file, preview: URL.createObjectURL(file) });
    }
    event.target.value = "";
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

    if (editing) {
      setSaving(true);
      try {
        const token = await getToken();
        await callApi(`/products/${existing.product_id}`, token, "PUT", {
          name: name,
          description: description,
          category: category,
          price: Number(price),
          condition: condition,
          stock_quantity: Number(stock),
        });
        onAdded();
      } catch (err) {
        setError(err.message);
        setSaving(false);
      }
      return;
    }

    if (photos.length === 0) {
      setError("Please add at least one photo.");
      return;
    }

    const form = new FormData();
    form.append("name", name);
    form.append("description", description);
    form.append("category", category);
    form.append("price", price);
    form.append("condition", condition);
    form.append("stock_quantity", stock);
    for (const p of photos) {
      form.append("photos", await shrinkPhoto(p.file));
    }
    if (video) {
      form.append("video", video.file);
    }

    setSaving(true);
    try {
      const token = await getToken();
      await callApi("/products", token, "POST", form);
      onAdded();
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <form className="item-form" onSubmit={handleSubmit}>
      <div className="form-top">
        <button type="button" className="back-link" onClick={onCancel}>← Back</button>
        <h2>{editing ? "Edit item" : "Add item"}</h2>
        {editing && <p className="form-hint">Photos and video stay the same. You can change the details and quantity.</p>}
      </div>

      {!editing && (
        <>
      <section className="form-section">
        <div className="form-section-title">
          <h3>Photos</h3>
          <span>{photos.length}/{MAX_PHOTOS} · The first photo is the cover</span>
        </div>
        <div className="photo-picker">
          {photos.map((p, index) => (
            <div key={p.preview} className="photo-thumb">
              <img src={p.preview} alt={`Photo ${index + 1}`} />
              {index === 0 && <span className="cover-label">Cover</span>}
              <button type="button" className="remove-button" onClick={() => removePhoto(index)} aria-label="Remove photo">
                ×
              </button>
            </div>
          ))}
          {photos.length < MAX_PHOTOS && (
            <label className="add-media">
              <input type="file" accept="image/jpeg,image/png,image/webp" multiple onChange={addPhotos} />
              <span className="add-icon">+</span>
              <span>Add photos</span>
            </label>
          )}
        </div>
      </section>

      <section className="form-section">
        <div className="form-section-title">
          <h3>Video</h3>
          <span>Optional · MP4, WEBM or MOV, up to {MAX_VIDEO_MB} MB</span>
        </div>
        {video ? (
          <div className="video-preview">
            <video src={video.preview} controls />
            <button type="button" className="button-plain" onClick={removeVideo}>Remove video</button>
          </div>
        ) : (
          <label className="add-media add-video">
            <input type="file" accept="video/mp4,video/webm,video/quicktime" onChange={chooseVideo} />
            <span className="add-icon">▶</span>
            <span>Add a video</span>
          </label>
        )}
      </section>

        </>
      )}

      <section className="form-section">
        <h3>Details</h3>
        <label>
          Name
          <input type="text" value={name} onChange={(e) => setName(e.target.value)} maxLength={100} placeholder="Calculus textbook" required />
        </label>

        <div className="form-row">
          <label>
            Type
            <select value={category} onChange={(e) => setCategory(e.target.value)} required>
              <option value="">Choose a type</option>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </label>

          <label>
            Price ($)
            <input type="number" value={price} onChange={(e) => setPrice(e.target.value)} min="0" step="0.01" placeholder="25.00" required />
          </label>

          <label>
            Quantity available
            <input type="number" value={stock} onChange={(e) => setStock(e.target.value)} min={editing ? "0" : "1"} max="1000" step="1" required />
          </label>
        </div>

        <fieldset>
          <legend>Condition</legend>
          <div className="condition-options">
            {CONDITIONS.map((c) => (
              <label key={c} className={condition === c ? "condition-pill selected" : "condition-pill"}>
                <input type="radio" name="condition" value={c} checked={condition === c} onChange={(e) => setCondition(e.target.value)} required />
                {c}
              </label>
            ))}
          </div>
        </fieldset>

        <div className="description-field">
          <div className="description-top">
            <label htmlFor="item-description">Description</label>
            <button type="button" className="ai-button" onClick={writeWithAi} disabled={writing}>
              {writing ? "Writing..." : "✨ Write with AI"}
            </button>
          </div>
          <input
            type="text"
            className="ai-notes"
            aria-label="Details for the AI (optional)"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            maxLength={300}
            placeholder="Optional details for the AI: edition, size, what is included"
          />
          <textarea
            id="item-description"
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            rows={5}
            placeholder="Describe the item, or click Write with AI"
            required
          />
          {aiMessage && <p className={aiSource === "ai" ? "form-hint ai-hint" : "form-hint"}>{aiMessage}</p>}
        </div>
      </section>

      {error && <p className="error-box">{error}</p>}

      <div className="form-buttons">
        <button type="submit" className="button-yellow" disabled={saving}>
          {saving ? "Saving..." : editing ? "Save changes" : "Post item"}
        </button>
        <button type="button" className="button-plain" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

export default AddItemForm;
