function Dashboard({ email, role, onLogout }) {
  return (
    <div className="dashboard">
      <header className="nav nav-light">
        <span className="brand">Campus Marketplace</span>
        <div className="nav-buttons">
          <span className="user-info">{email} ({role})</span>
          <button className="button-dark" onClick={onLogout}>Log out</button>
        </div>
      </header>

      <main className="dashboard-main">
        <h1>Campus Marketplace</h1>
      </main>
    </div>
  );
}

export default Dashboard;
