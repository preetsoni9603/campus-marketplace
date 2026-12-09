import { useEffect, useState } from "react";
import { callApi } from "./api";
import BuyTab from "./BuyTab";
import SellTab from "./SellTab";
import ProductPage from "./ProductPage";
import CartPage from "./CartPage";
import OrdersPage from "./OrdersPage";
import SavedPage from "./SavedPage";
import MessagesPage from "./MessagesPage";
import ResourcesTab from "./ResourcesTab";
import LibrariesTab from "./LibrariesTab";
import ReportTab from "./ReportTab";

const TABS = [
  { id: "buy", label: "Buy" },
  { id: "sell", label: "Sell" },
  { id: "resources", label: "Resources at SLU" },
  { id: "libraries", label: "Libraries at SLU" },
  { id: "report", label: "Report an Issue" },
];

function Dashboard({ email, accountType, onLogout, getToken }) {
  const [tab, setTab] = useState("buy");
  const [openProductId, setOpenProductId] = useState(null);
  const [reportListing, setReportListing] = useState(null);
  const [editingProduct, setEditingProduct] = useState(null);
  const [cartCount, setCartCount] = useState(0);
  const [lastOrder, setLastOrder] = useState(null);
  const [unread, setUnread] = useState(0);

  const isBookstore = accountType === "bookstore";

  useEffect(() => {
    refreshCart();
    refreshUnread();
    const timer = setInterval(refreshUnread, 10000);
    return () => clearInterval(timer);
  }, []);

  async function refreshUnread() {
    try {
      const token = await getToken();
      const data = await callApi("/conversations/unread", token);
      setUnread(data.unread);
    } catch (err) {
      setUnread(0);
    }
  }

  async function refreshCart() {
    try {
      const token = await getToken();
      const data = await callApi("/cart", token);
      setCartCount(data.count);
    } catch (err) {
      setCartCount(0);
    }
  }

  function changeTab(newTab) {
    setTab(newTab);
    setOpenProductId(null);
    setEditingProduct(null);
    setLastOrder(null);
    if (newTab !== "report") {
      setReportListing(null);
    }
  }

  function reportProduct(product) {
    setReportListing(product);
    setOpenProductId(null);
    setTab("report");
  }

  function editProduct(product) {
    setEditingProduct(product);
    setOpenProductId(null);
    setTab("sell");
  }

  function productDeleted() {
    setOpenProductId(null);
    setTab("sell");
  }

  function orderPlaced(order) {
    setLastOrder(order);
    setTab("orders");
  }

  return (
    <div className="dashboard">
      <header className="nav nav-light">
        <button className="brand brand-button" onClick={() => changeTab("buy")}>
          <span className="brand-mark" aria-hidden="true">S</span>
          SLU Marketplace
        </button>
        <div className="nav-buttons">
          <button className={tab === "messages" ? "nav-link active" : "nav-link"} onClick={() => changeTab("messages")}>
            Messages{unread > 0 && <span className="cart-count">{unread}</span>}
          </button>
          <button className={tab === "saved" ? "nav-link active" : "nav-link"} onClick={() => changeTab("saved")}>
            ♡ Saved
          </button>
          <button className={tab === "orders" ? "nav-link active" : "nav-link"} onClick={() => changeTab("orders")}>
            Orders
          </button>
          <button className={tab === "cart" ? "nav-link active" : "nav-link"} onClick={() => changeTab("cart")}>
            Cart{cartCount > 0 && <span className="cart-count">{cartCount}</span>}
          </button>
          <span className="user-info">
            {isBookstore && <span className="account-label">SLU Bookstore account</span>}
            {email}
          </span>
          <button className="button-dark" onClick={onLogout}>Log out</button>
        </div>
      </header>

      <nav className="tabs" aria-label="Sections">
        {TABS.map((t) => (
          <button key={t.id} className={tab === t.id ? "tab active" : "tab"} onClick={() => changeTab(t.id)}>
            {t.label}
          </button>
        ))}
      </nav>

      <main className="dashboard-main">
        {openProductId && (
          <ProductPage
            key={openProductId}
            productId={openProductId}
            getToken={getToken}
            onBack={() => setOpenProductId(null)}
            onOpen={setOpenProductId}
            onReport={reportProduct}
            onEdit={editProduct}
            onDeleted={productDeleted}
            onCartChange={refreshCart}
            onOpenCart={() => changeTab("cart")}
          />
        )}
        {!openProductId && tab === "buy" && (
          <BuyTab getToken={getToken} onOpen={setOpenProductId} onReport={reportProduct} myEmail={email} />
        )}
        {!openProductId && tab === "sell" && (
          <SellTab
            getToken={getToken}
            onOpen={setOpenProductId}
            isBookstore={isBookstore}
            editing={editingProduct}
            onDoneEditing={() => setEditingProduct(null)}
          />
        )}
        {!openProductId && tab === "cart" && (
          <CartPage getToken={getToken} onOpen={setOpenProductId} onCartChange={refreshCart} onOrderPlaced={orderPlaced} />
        )}
        {!openProductId && tab === "orders" && (
          <OrdersPage getToken={getToken} onOpen={setOpenProductId} justPlaced={lastOrder} />
        )}
        {!openProductId && tab === "messages" && (
          <MessagesPage getToken={getToken} onOpen={setOpenProductId} onRead={refreshUnread} />
        )}
        {!openProductId && tab === "saved" && <SavedPage getToken={getToken} onOpen={setOpenProductId} />}
        {!openProductId && tab === "resources" && <ResourcesTab />}
        {!openProductId && tab === "libraries" && <LibrariesTab />}
        {!openProductId && tab === "report" && (
          <ReportTab
            getToken={getToken}
            listing={reportListing}
            onClearListing={() => setReportListing(null)}
          />
        )}
      </main>

      <footer className="site-footer">
        <span>SLU Marketplace · Buy and sell with the Saint Louis University community</span>
        <button className="inline-link" onClick={() => changeTab("report")}>Report an issue</button>
      </footer>
    </div>
  );
}

export default Dashboard;
