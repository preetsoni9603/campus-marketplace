import { useState } from "react";
import { callApi } from "./api";
import { CATEGORIES, CONDITIONS } from "./options";

const MAX_PHOTOS = 10;

function AddItemForm({ getToken, onAdded, onCancel }) {
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("");
  const [price, setPrice] = useState("");
  const [condition, setCondition] = useState("");
  const [photos, setPhotos] = useState([]);
  const [video, setVideo] = useState(null);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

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
    if (file) {
      setVideo({ file: file, preview: URL.createObjectURL(file) });
    }
    event.target.value = "";
  }

  async function handleSubmit(event) {
    event.preventDefault();
    setError("");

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
    photos.forEach((p) => form.append("photos", p.file));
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
        <button type="button" className="back-link" onClick={onCancel}>← Back to your listings</button>
        <h2>Add item</h2>
      </div>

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
          <span>Optional · MP4, WEBM or MOV, up to 50 MB</span>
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

      <section className="form-section">
        <h3>Details</h3>
        <label>
          Name
          <input type="text" value={name} onChange={(e) => setName(e.target.value)} maxLength={100} placeholder="Calculus textbook" required />
        </label>

        <label>
          Description
          <textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} placeholder="Edition, size, pickup location..." required />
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
      </section>

      {error && <p className="error-box">{error}</p>}

      <div className="form-buttons">
        <button type="submit" className="button-yellow" disabled={saving}>
          {saving ? "Posting..." : "Post item"}
        </button>
        <button type="button" className="button-plain" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

export default AddItemForm;
