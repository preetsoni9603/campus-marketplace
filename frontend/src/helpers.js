import { API_URL } from "./api";

export function mediaUrl(fileName) {
  return `${API_URL}/uploads/${fileName}`;
}

export function formatPrice(price) {
  const number = Number(price);
  if (number === 0) {
    return "Free";
  }
  return "$" + number.toLocaleString("en-US", { minimumFractionDigits: 0, maximumFractionDigits: 2 });
}

export function timeAgo(dateText) {
  const seconds = Math.floor((Date.now() - new Date(dateText).getTime()) / 1000);

  if (seconds < 60) {
    return "just now";
  }
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) {
    return `${minutes} min ago`;
  }
  const hours = Math.floor(minutes / 60);
  if (hours < 24) {
    return `${hours} hr ago`;
  }
  const days = Math.floor(hours / 24);
  if (days < 30) {
    return days === 1 ? "1 day ago" : `${days} days ago`;
  }
  return new Date(dateText).toLocaleDateString();
}

export function shortTime(dateText) {
  return new Date(dateText).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

export function nameFromEmail(email) {
  return email.split("@")[0];
}

export function sellerName(item) {
  if (item.seller_type === "bookstore") {
    return "SLU Bookstore";
  }
  return nameFromEmail(item.seller_email);
}

const MAX_PHOTO_SIDE = 1400;

export function shrinkPhoto(file) {
  return new Promise((resolve) => {
    const image = new Image();
    const url = URL.createObjectURL(file);
    image.onload = () => {
      URL.revokeObjectURL(url);
      const scale = Math.min(1, MAX_PHOTO_SIDE / Math.max(image.width, image.height));
      if (scale === 1 && file.size < 400 * 1024) {
        resolve(file);
        return;
      }
      const canvas = document.createElement("canvas");
      canvas.width = Math.round(image.width * scale);
      canvas.height = Math.round(image.height * scale);
      canvas.getContext("2d").drawImage(image, 0, 0, canvas.width, canvas.height);
      canvas.toBlob(
        (blob) => {
          const name = file.name.replace(/\.[^.]+$/, "") + ".jpg";
          resolve(blob ? new File([blob], name, { type: "image/jpeg" }) : file);
        },
        "image/jpeg",
        0.82
      );
    };
    image.onerror = () => {
      URL.revokeObjectURL(url);
      resolve(file);
    };
    image.src = url;
  });
}
