const resourceGroups = [
  {
    title: "Safety",
    items: [
      {
        name: "Department of Public Safety (DPS)",
        text: "Campus police and safety escorts. In a life-threatening emergency, call 911.",
        phone: "314-977-3000",
        phoneLabel: "Emergency",
        link: "https://www.slu.edu/about/safety/contact-dps/index.php",
      },
    ],
  },
  {
    title: "Health and wellbeing",
    items: [
      {
        name: "Student Health Center",
        text: "Medical care, nurse visits and medication delivery for students.",
        link: "https://www.slu.edu/life-at-slu/student-health/index.php",
      },
      {
        name: "University Counseling Center",
        text: "Free counseling for students, with a 24/7 behavioral health nurse line.",
        link: "https://www.slu.edu/life-at-slu/university-counseling/index.php",
      },
    ],
  },
  {
    title: "Academics and career",
    items: [
      {
        name: "Student Success Center",
        text: "Tutoring, academic coaching and writing services.",
        link: "https://www.slu.edu/life-at-slu/student-success-center/index.php",
      },
      {
        name: "Center for Accessibility and Disability Resources",
        text: "Academic accommodations and testing services.",
        link: "https://www.slu.edu/life-at-slu/student-success-center/accessibility-and-disability-resources/index.php",
      },
      {
        name: "Career Services",
        text: "Internships, job search help and resume support.",
        link: "https://www.slu.edu/life-at-slu/career-services/index.php",
      },
    ],
  },
  {
    title: "Everyday needs",
    items: [
      {
        name: "Billiken Bounty Food Pantry",
        text: "Free food and essentials for SLU students.",
        link: "https://www.slu.edu/center-for-social-action/on-campus-opportunities/billiken-bounty.php",
      },
      {
        name: "ITS Service Desk",
        text: "Help with your SLU account, Wi-Fi and campus technology.",
        link: "https://ask.slu.edu/TDClient/30/Portal/KB/ArticleDet?ID=577",
      },
      {
        name: "Current Students Hub",
        text: "Registration, billing, housing, dining and more in one place.",
        link: "https://www.slu.edu/current-students/index.php",
      },
    ],
  },
];

const safetyTips = [
  "Meet in a busy public spot on campus, like a library lobby or student center.",
  "Look at the item before you pay.",
  "Never send money before you see the item, and don't share your SLU password.",
  "If something feels wrong, leave and report the listing.",
];

function ResourcesTab() {
  return (
    <div className="info-page">
      <div className="info-header">
        <h2>Resources at SLU</h2>
        <p>Offices and services that help you on campus.</p>
      </div>

      <div className="tips-box">
        <h3>Buying and selling safely</h3>
        <ul>
          {safetyTips.map((tip) => (
            <li key={tip}>{tip}</li>
          ))}
        </ul>
      </div>

      {resourceGroups.map((group) => (
        <section key={group.title} className="info-group">
          <h3>{group.title}</h3>
          <div className="info-grid">
            {group.items.map((item) => (
              <div key={item.name} className="info-card">
                <h4>{item.name}</h4>
                <p>{item.text}</p>
                {item.phone && (
                  <a className="info-phone" href={`tel:${item.phone}`}>
                    {item.phoneLabel}: {item.phone}
                  </a>
                )}
                <a className="info-link" href={item.link} target="_blank" rel="noreferrer">
                  Visit website ↗
                </a>
              </div>
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

export default ResourcesTab;
