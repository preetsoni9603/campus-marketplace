const sampleListings = [
  { title: "Calculus textbook", price: "$25", note: "Used one semester", color: "yellow" },
  { title: "Desk lamp", price: "$8", note: "LED, works great", color: "white" },
  { title: "Mini fridge", price: "$60", note: "Pick up near campus", color: "green" },
  { title: "Road bike", price: "$90", note: "New tires", color: "white" },
];

function Landing({ onLogin, onSignup, error }) {
  return (
    <div className="landing">
      <header className="nav">
        <span className="brand">SLU Marketplace</span>
        <div className="nav-buttons">
          <button className="button-ghost" onClick={onLogin}>Log in</button>
          <button className="button-yellow" onClick={onSignup}>Sign up</button>
        </div>
      </header>

      <section className="hero">
        <div className="hero-text">
          <h1>Buy and sell with students at SLU.</h1>
          <p>
            Find used textbooks, dorm furniture and gear from people nearby,
            or list the things you no longer need in a few minutes.
          </p>
          <div className="hero-buttons">
            <button className="button-yellow button-large" onClick={onSignup}>
              Sign up with your SLU email
            </button>
            <button className="button-ghost button-large" onClick={onLogin}>
              I already have an account
            </button>
          </div>
          {error && <p className="error-box">{error}</p>}
        </div>

        <div className="tag-board">
          {sampleListings.map((item, index) => (
            <div key={item.title} className={`price-tag tag-${item.color} tag-${index + 1}`}>
              <span className="tag-hole"></span>
              <span className="tag-price">{item.price}</span>
              <span className="tag-title">{item.title}</span>
              <span className="tag-note">{item.note}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="steps">
        <h2>How it works</h2>
        <div className="step-list">
          <div className="step">
            <span className="step-number">1</span>
            <h3>Sign up</h3>
            <p>Create an account with your @slu.edu email. The marketplace is only for SLU students, staff and the SLU Bookstore.</p>
          </div>
          <div className="step">
            <span className="step-number">2</span>
            <h3>Find what you need</h3>
            <p>Search by keyword, type and price, or browse items recommended for you based on what you view and save.</p>
          </div>
          <div className="step">
            <span className="step-number">3</span>
            <h3>Buy or sell</h3>
            <p>Pay by card in test mode or at pickup, message the seller, and list your own items in a few minutes.</p>
          </div>
        </div>
      </section>

    </div>
  );
}

export default Landing;
