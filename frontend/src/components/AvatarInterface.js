import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Box,
  Button,
  Typography,
  Alert,
  LinearProgress,
  AppBar,
  Toolbar,
  Avatar,
  Menu,
  MenuItem,
  IconButton,
} from '@mui/material';
import CloudUploadIcon from '@mui/icons-material/CloudUpload';
import DescriptionIcon from '@mui/icons-material/Description';
import SlideshowIcon from '@mui/icons-material/Slideshow';
import MoreVertIcon from '@mui/icons-material/MoreVert';
import DownloadIcon from '@mui/icons-material/Download';
import './AvatarInterface.css';

export default function AvatarInterface({ user, onLogout }) {
  const [docType, setDocType] = useState('pdf');
  const [avatarFile, setAvatarFile] = useState(null);
  const [docFile, setDocFile] = useState(null);
  const [videoUrl, setVideoUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [anchorEl, setAnchorEl] = useState(null);
  const navigate = useNavigate();

  const handleMenuOpen = (e) => setAnchorEl(e.currentTarget);
  const handleMenuClose = () => setAnchorEl(null);

  const handleLogout = () => {
    localStorage.removeItem('user');
    if (onLogout) onLogout();
    navigate('/');
  };

  const handleDocTypeChange = (type) => {
    setDocType(type);
    setDocFile(null);
    setError('');
  };

  const handleAvatarChange = (f) => {
    if (f) setAvatarFile(f);
  };

  const handleDocChange = (f) => {
    if (f) setDocFile(f);
  };

  const handleGenerate = async () => {
    setError('');
    if (!avatarFile || !docFile) {
      setError('Please upload both avatar image and document.');
      return;
    }

    setLoading(true);
    setProgress(8);

    try {
      const fd = new FormData();
      fd.append('face', avatarFile);
      if (docType === 'pdf') {
        fd.append('pdf', docFile);
      } else {
        fd.append('ppt', docFile);
      }

      const endpoint = docType === 'pdf' ? '/pdf-avatar' : '/ppt-avatar';
      setProgress(25);

      const res = await fetch(`http://localhost:5000${endpoint}`, { method: 'POST', body: fd });
      setProgress(70);

      if (!res.ok) throw new Error(res.statusText || 'Server error');

      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      setVideoUrl(url);
      setProgress(100);
    } catch (err) {
      setError(err.message || 'Generation failed');
      setProgress(0);
    } finally {
      setLoading(false);
      setTimeout(() => setProgress(0), 800);
    }
  };

  const handleDownload = () => {
    if (!videoUrl) return;
    const a = document.createElement('a');
    a.href = videoUrl;
    a.download = `avatar_${Date.now()}.mp4`;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  return (
    <Box className="avatar-interface-root">
      <AppBar position="static" className="avatar-appbar">
        <Toolbar>
          <Typography variant="h6" sx={{ flexGrow: 1, fontWeight: 700 }}>
            Intelliavatar
          </Typography>

          <Avatar sx={{ bgcolor: '#00d4ff', color: '#51b1e1ff', mr: 1 }}>
            {user?.username?.[0]?.toUpperCase() || 'U'}
          </Avatar>
          <IconButton color="inherit" onClick={handleMenuOpen} size="large">
            <MoreVertIcon />
          </IconButton>
          <Menu anchorEl={anchorEl} open={Boolean(anchorEl)} onClose={handleMenuClose}>
            <MenuItem disabled>{user?.username || 'User'}</MenuItem>
            <MenuItem onClick={handleLogout}>Logout</MenuItem>
          </Menu>
        </Toolbar>
      </AppBar>

      <Box className="avatar-container">
        {/* top nav - centered */}

        <Box className="top-nav">
          <label className="top-btn upload-label">
            <input
              type="file"
              accept="image/*"
              onChange={(e) => handleAvatarChange(e.target.files?.[0])}
              hidden
            />
            <CloudUploadIcon />

            {avatarFile ? (
              <span style={{ color: "white", fontWeight: 600 }}>
                {avatarFile.name}
              </span>
            ) : (
              <span>Upload face/video</span>
            )}
          </label>
          <Button
            className={`top-btn ${docType === 'ppt' ? 'active' : ''}`}
            onClick={() => handleDocTypeChange('ppt')}
            startIcon={<SlideshowIcon />}
          >
            PPT
          </Button>

          <Button
            className={`top-btn ${docType === 'pdf' ? 'active' : ''}`}
            onClick={() => handleDocTypeChange('pdf')}
            startIcon={<DescriptionIcon />}
          >
            PDF
          </Button>



          <label className="top-btn upload-label">
            <input
              type="file"
              id="doc-upload-main"
              accept={docType === "pdf" ? ".pdf" : ".ppt,.pptx"}
              onChange={(e) => handleDocChange(e.target.files?.[0])}
              hidden
            />

            <CloudUploadIcon />

            {docFile ? (
              <span style={{ color: "white", fontWeight: 600 }}>
               {docFile.name}
              </span>
            ) : (
              <span>Upload {docType.toUpperCase()}</span>
            )}
          </label>


        </Box>

        {error && <Alert severity="error" className="top-error">{error}</Alert>}

        {/* main layout: left stacked boxes + right big video */}
        <Box className="main-grid">
          <Box className="left-column">
            {/* Avatar upload card */}
            {/* <Box className="card avatar-card">
              <Typography className="card-title">Avatar Upload</Typography>
              <Box className="avatar-preview-area">
                {avatarFile ? (
                  <img src={URL.createObjectURL(avatarFile)} alt="avatar" className="avatar-preview" />
                ) : (
                  <Box className="avatar-empty">
                    <CloudUploadIcon sx={{ fontSize: 44, color: 'rgba(0,212,255,0.5)' }} />
                    <Typography className="muted">No avatar yet</Typography>
                    <label className="small-upload">
                      <input type="file" accept="image/*" onChange={(e) => handleAvatarChange(e.target.files?.[0])} hidden />
                      <Button variant="outlined" size="small">Upload</Button>
                    </label>
                  </Box>
                )}
              </Box>
            </Box> */}

            {/* Summary / Logs card */}
            <Box className="card logs-card">
              <Typography className="card-title">Summary / Logs</Typography>
              <Box className="logs-content">
                <Typography className="muted">No logs yet. Status and summary will show here after generation.</Typography>
                {loading && <LinearProgress variant="determinate" value={progress} sx={{ mt: 2 }} />}
              </Box>
            </Box>
          </Box>

          <Box className="right-column">
            <Box className="card video-card">
              <Typography className="card-title">Generated Video</Typography>

              {videoUrl ? (
                <>
                  <video className="generated-video" controls src={videoUrl} />
                  <Box className="video-actions">
                    <Button startIcon={<DownloadIcon />} variant="contained" onClick={handleDownload}>Download</Button>
                  </Box>
                </>
              ) : (
                <Box className="video-placeholder">
                  <CloudUploadIcon sx={{ fontSize: 56, color: 'rgba(0,212,255,0.25)' }} />
                  <Typography className="muted">Generated video will appear here</Typography>
                  <Typography sx={{ mt: 2 }}>
                    <Button variant="contained" onClick={handleGenerate} disabled={loading || !avatarFile || !docFile}>
                      {loading ? 'Generating...' : 'Generate Video'}
                    </Button>
                  </Typography>

                </Box>
              )}
            </Box>
          </Box>
        </Box>
      </Box>
    </Box>
  );
}
