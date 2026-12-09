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
