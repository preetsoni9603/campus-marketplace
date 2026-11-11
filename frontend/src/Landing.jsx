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
        <span className="brand">Campus Marketplace</span>
        <div className="nav-buttons">
          <button className="button-ghost" onClick={onLogin}>Log in</button>
          <button className="button-yellow" onClick={onSignup}>Sign up</button>
        </div>
      </header>

      <section className="hero">
        <div className="hero-text">
          <h1>Buy and sell with students on your campus.</h1>
          <p>
            Find used textbooks, dorm furniture and gear from people nearby,
            or list the things you no longer need in a few minutes.
          </p>
          <div className="hero-buttons">
            <button className="button-yellow button-large" onClick={onSignup}>
              Create a free account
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
            <p>Create an account and choose whether you want to buy or sell.</p>
          </div>
          <div className="step">
            <span className="step-number">2</span>
            <h3>List or search</h3>
            <p>Sellers post items with a price and stock. Buyers search by keyword, category and price.</p>
          </div>
          <div className="step">
            <span className="step-number">3</span>
            <h3>Check out</h3>
            <p>Add items to your cart and place an order. Stock updates right away, so nothing is sold twice.</p>
          </div>
        </div>
      </section>

      <footer className="footer">
        <span>Campus Marketplace</span>
        <span>A student project for CSCI 5360 Web Technologies, Saint Louis University</span>
      </footer>
    </div>
  );
}

export default Landing;
