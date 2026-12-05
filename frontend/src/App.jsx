import { useEffect, useState } from "react";
import { useAuth0 } from "@auth0/auth0-react";
import { callApi } from "./api";
import Landing from "./Landing";
import Dashboard from "./Dashboard";

function App() {
  const { isLoading, isAuthenticated, user, error: authError, loginWithRedirect, logout, getAccessTokenSilently } = useAuth0();

  const [profile, setProfile] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (isAuthenticated) {
      loadProfile();
    }
  }, [isAuthenticated]);

  async function loadProfile() {
    try {
      const token = await getAccessTokenSilently();
      const data = await callApi("/me", token);
      setProfile(data);
    } catch (err) {
      setError(err.message);
    }
  }

  function handleLogin() {
    loginWithRedirect();
  }

  function handleSignup() {
    loginWithRedirect({ authorizationParams: { screen_hint: "signup" } });
  }

  function handleLogout() {
    logout({ logoutParams: { returnTo: window.location.origin + import.meta.env.BASE_URL } });
  }

  if (isLoading) {
    return <div className="center-page"><p className="loading-text">Loading...</p></div>;
  }

  if (!isAuthenticated) {
    return <Landing onLogin={handleLogin} onSignup={handleSignup} error={authError?.message} />;
  }

  if (!profile) {
    return (
      <div className="center-page">
        <div className="panel">
          <p>Loading your account...</p>
          {error && <p className="error-box">{error}</p>}
          {error && <button className="button-dark" onClick={handleLogout}>Log out</button>}
        </div>
      </div>
    );
  }

  return <Dashboard email={profile.email} accountType={profile.account_type} onLogout={handleLogout} getToken={getAccessTokenSilently} />;
}

export default App;
