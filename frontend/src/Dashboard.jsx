import { useState } from "react";
import BuyTab from "./BuyTab";
import SellTab from "./SellTab";
import ProductPage from "./ProductPage";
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

function Dashboard({ email, onLogout, getToken }) {
  const [tab, setTab] = useState("buy");
  const [openProductId, setOpenProductId] = useState(null);
  const [reportListing, setReportListing] = useState(null);

  function changeTab(newTab) {
    setTab(newTab);
    setOpenProductId(null);
    if (newTab !== "report") {
      setReportListing(null);
    }
  }

  function reportProduct(product) {
    setReportListing(product);
    setOpenProductId(null);
    setTab("report");
  }

  return (
    <div className="dashboard">
      <header className="nav nav-light">
        <span className="brand">SLU Marketplace</span>
        <div className="nav-buttons">
          <span className="user-info">{email}</span>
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
            productId={openProductId}
            getToken={getToken}
            onBack={() => setOpenProductId(null)}
            onReport={reportProduct}
          />
        )}
        {!openProductId && tab === "buy" && (
          <BuyTab getToken={getToken} onOpen={setOpenProductId} onReport={reportProduct} myEmail={email} />
        )}
        {!openProductId && tab === "sell" && <SellTab getToken={getToken} onOpen={setOpenProductId} />}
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
    </div>
  );
}

export default Dashboard;
