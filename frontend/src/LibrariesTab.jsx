const libraries = [
  {
    name: "Pius XII Memorial Library",
    text: "SLU's main library on the North Campus, with study spaces, books and research help.",
    address: "3650 Lindell Blvd., St. Louis, MO 63108",
    phone: "314-977-3580",
    link: "https://www.slu.edu/library/",
  },
  {
    name: "Medical Center Library",
    text: "Health sciences library serving the medical campus.",
    address: "1402 S. Grand Blvd., St. Louis, MO 63104",
    phone: "314-977-8800",
    link: "https://www.slu.edu/library/medical-center-library/about",
  },
  {
    name: "Vincent C. Immel Law Library",
    text: "The School of Law library, located downtown.",
    address: "100 N. Tucker Blvd., Fifth and Sixth Floors, St. Louis, MO 63101",
    phone: "314-977-3081",
    link: "https://www.slu.edu/law/library/",
  },
  {
    name: "Madrid Library",
    text: "The library for SLU's Madrid campus in Spain.",
    address: "Avda. del Valle, 34, 28003 Madrid, Spain",
    phone: "+34 91 554 4987",
    email: "library-madrid@slu.edu",
    link: "https://www.slu.edu/library/contact/",
  },
];

function mapLink(address) {
  return "https://www.google.com/maps/search/?api=1&query=" + encodeURIComponent(address);
}

function LibrariesTab() {
  return (
    <div className="info-page">
      <div className="info-header">
        <h2>Libraries at SLU</h2>
        <p>Hours change during breaks and finals, so check the library website before you go.</p>
      </div>

      <div className="library-list">
        {libraries.map((library) => (
          <div key={library.name} className="library-card">
            <div className="library-main">
              <h3>{library.name}</h3>
              <p>{library.text}</p>
            </div>
            <div className="library-contact">
              <span>{library.address}</span>
              <a href={`tel:${library.phone}`}>{library.phone}</a>
              {library.email && <a href={`mailto:${library.email}`}>{library.email}</a>}
              <div className="library-links">
                <a className="info-link" href={mapLink(library.address)} target="_blank" rel="noreferrer">
                  Directions ↗
                </a>
                <a className="info-link" href={library.link} target="_blank" rel="noreferrer">
                  Website ↗
                </a>
              </div>
            </div>
          </div>
        ))}
      </div>

      <p className="info-footnote">
        Need help finding a book or article? <a href="https://www.slu.edu/library/contact/" target="_blank" rel="noreferrer">Contact the library</a>.
      </p>
    </div>
  );
}

export default LibrariesTab;
