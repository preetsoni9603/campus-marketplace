function RoleChooser({ onChoose, error }) {
  return (
    <div className="center-page">
      <div className="panel">
        <h1>How will you use Campus Marketplace?</h1>
        <p>You can choose one role for your account.</p>
        <div className="role-options">
          <button className="role-card" onClick={() => onChoose("buyer")}>
            <span className="role-title">I want to buy</span>
            <span className="role-text">Search listings and order from other students.</span>
          </button>
          <button className="role-card" onClick={() => onChoose("seller")}>
            <span className="role-title">I want to sell</span>
            <span className="role-text">Post items and manage your stock.</span>
          </button>
        </div>
        {error && <p className="error-box">{error}</p>}
      </div>
    </div>
  );
}

export default RoleChooser;
