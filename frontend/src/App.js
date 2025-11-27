import React, { useState } from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { GoogleOAuthProvider } from '@react-oauth/google';
import Login from './components/Login';
import AvatarInterface from './components/AvatarInterface';

const GOOGLE_CLIENT_ID = '993337035512-2h1psqhbuugd83u8pg0pvi50f4sf1urt.apps.googleusercontent.com';

function App() {
  const [user, setUser] = useState(null);

  const handleLogin = (userData) => {
    setUser(userData);
  };

  const handleLogout = () => {
    setUser(null);
  };

  return (
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
      <Router>
        <Routes>
          <Route path="/" element={<Login onLogin={handleLogin} />} />
          <Route path="/avatar" element={<AvatarInterface user={user} onLogout={handleLogout} />} />
        </Routes>
      </Router>
    </GoogleOAuthProvider>
  );
}

export default App;
