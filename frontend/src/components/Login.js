import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Container,
  Box,
  TextField,
  Button,
  Typography,
  Alert,
  CircularProgress,
  Divider,
} from "@mui/material";
import { GoogleLogin } from "@react-oauth/google";
import "./Login.css";

const DEFAULT_USERNAME = "admin";
const DEFAULT_PASSWORD = "password";

export default function Login({ onLogin }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const handleLogin = (e) => {
    e.preventDefault();
    setError("");
    setLoading(true);

    if (!username || !password) {
      setError("Please enter both username and password");
      setLoading(false);
      return;
    }

    setTimeout(() => {
      if (username === DEFAULT_USERNAME && password === DEFAULT_PASSWORD) {
        const userData = { username };
        localStorage.setItem("user", JSON.stringify(userData));
        onLogin(userData);
        navigate("/avatar");
      } else {
        setError("Invalid credentials. Try admin/password");
      }
      setLoading(false);
    }, 500);
  };

  const handleGoogleLoginSuccess = (credentialResponse) => {
    const token = credentialResponse.credential;
    const userData = { username: "GoogleUser", token };
    localStorage.setItem("user", JSON.stringify(userData));
    onLogin(userData);
    navigate("/avatar");
  };

  const handleGoogleLoginError = () => {
    setError("Google login failed. Please try again.");
  };

  return (
    <>
      {/* ⭐ Top-left Logo */}
      {/* <div className="top-left-logo">
        <img src="/assets/logo.png" alt="App Logo" />
      </div> */}

<div className="top-right-logo">
        <img src="/assets/logo.png" alt="App Logo" />
      </div>
      <Box className="login-container">
        <Container maxWidth="sm" className="login-content">
          {/* Avatar Animation */}
          <Box className="avatar-section">
            <img
              src="/robot-avatar.png"
              alt="AI Avatar"
              className="floating-avatar"
            />
          </Box>

          {/* Header */}
          <Box className="login-header">
            <Typography variant="h2" className="login-title">
              Intelliavatar
            </Typography>

            <Typography variant="body2" className="login-subtitle">
              Powered by AIonOS
            </Typography>
          </Box>

          {/* Login Form */}
          <Box component="form" onSubmit={handleLogin} noValidate>
            {error && (
              <Alert severity="error" sx={{ mb: 2, borderRadius: 2 }}>
                {error}
              </Alert>
            )}

            <TextField
              fullWidth
              label="Email address"
              type="email"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              variant="outlined"
              placeholder="Enter your email"
              disabled={loading}
              sx={{
                mb: 2,
                "& .MuiOutlinedInput-notchedOutline": { borderColor: "white" },
                "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: "white" },
                "& .Mui-focused .MuiOutlinedInput-notchedOutline": {
                  borderColor: "white",
                },
                "& .MuiInputLabel-root": { color: "white" },
                "& .MuiInputBase-input": { color: "white" },
              }}
            />

            <TextField
              fullWidth
              label="Password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              variant="outlined"
              placeholder="Enter your password"
              disabled={loading}
              sx={{
                mb: 3,
                "& .MuiOutlinedInput-notchedOutline": { borderColor: "white" },
                "&:hover .MuiOutlinedInput-notchedOutline": { borderColor: "white" },
                "& .Mui-focused .MuiOutlinedInput-notchedOutline": {
                  borderColor: "white",
                },
                "& .MuiInputLabel-root": { color: "white" },
                "& .MuiInputBase-input": { color: "white" },
              }}
            />

            <Button
              fullWidth
              variant="contained"
              size="large"
              type="submit"
              disabled={loading}
              sx={{
                mb: 2,
                background: "linear-gradient(135deg, #00d4ff 0%, #00a8e8 100%)",
                borderRadius: "50px",
              }}
            >
              {loading ? (
                <CircularProgress size={24} color="inherit" />
              ) : (
                "Log in"
              )}
            </Button>
          </Box>

          <Divider sx={{ my: 2.5 }}>
            <Typography variant="caption" sx={{ color: "white" }}>
              or continue with
            </Typography>
          </Divider>

          {/* Social Login */}
          <Box className="social-buttons">
            <GoogleLogin
              className="social-btn google-btn"
              onSuccess={handleGoogleLoginSuccess}
              onError={handleGoogleLoginError}
            />
          </Box>

          <Typography
            variant="caption"
            sx={{
              display: "block",
              mt: 3,
              textAlign: "center",
              opacity: 0.6,
              color: "white",
            }}
          >
            By clicking Log in you agree to our{" "}
            <span style={{ color: "#00d4ff", textDecoration: "underline" }}>
              Terms of Use
            </span>{" "}
            and{" "}
            <span style={{ color: "#00d4ff", textDecoration: "underline" }}>
              Privacy policy
            </span>
          </Typography>
        </Container>
      </Box>
    </>
  );
}
