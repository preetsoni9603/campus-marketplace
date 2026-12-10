export const API_URL = import.meta.env.VITE_API_URL;

export async function callApi(path, token, method = "GET", body = null) {
  const options = {
    method: method,
    headers: {
      Authorization: `Bearer ${token}`,
    },
  };

  if (body instanceof FormData) {
    options.body = body;
  } else if (body) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  const response = await fetch(API_URL + path, options);
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    let message = data.detail || (response.status === 413
      ? "These files are too big to upload together. Try fewer photos or a smaller video."
      : "Something went wrong");
    if (Array.isArray(message)) {
      message = "Please check the form and try again";
    }
    throw new Error(message);
  }

  return data;
}
