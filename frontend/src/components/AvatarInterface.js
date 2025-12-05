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
  const [inputMode, setInputMode] = useState('document'); // 'document' or 'text'
  const [docType, setDocType] = useState('pdf');
  const [avatarFile, setAvatarFile] = useState(null);
  const [selectedExample, setSelectedExample] = useState(null);
  const [docFile, setDocFile] = useState(null);
  const [textInput, setTextInput] = useState('');
  const [audioFile, setAudioFile] = useState(null);
  const [videoUrl, setVideoUrl] = useState(null);
  const [loading, setLoading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState('');
  const [anchorEl, setAnchorEl] = useState(null);
  const [uploadGender, setUploadGender] = useState('male');
  const navigate = useNavigate();

  // Example images - you can add as many as you want
  const exampleImages = [
    { id: 1, name: 'Example 1', src: '/assets/examples/example1.jpg', gender: 'female' },
    { id: 2, name: 'Example 2', src: '/assets/examples/example2.jpg', gender: 'male' },
    { id: 3, name: 'Example 3', src: '/assets/examples/example3.jpg', gender: 'male' },
    { id: 4, name: 'Example 4', src: '/assets/examples/example4.jpg', gender: 'female' },
    { id: 5, name: 'Example 5', src: '/assets/examples/example5.jpg', gender: 'male' },
    { id: 6, name: 'Example 6', src: '/assets/examples/example6.jpg', gender: 'female' },
    { id: 7, name: 'Example 7', src: '/assets/examples/example7.jpg', gender: 'male' },
  ];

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
    if (f) {
      setAvatarFile(f);
      setSelectedExample(null); // Clear selected example when uploading custom file
    }
  };

  const handleExampleSelect = (example) => {
    setSelectedExample(example);
    setAvatarFile(null); // Clear uploaded file when selecting example
  };

  const handleDocChange = (f) => {
    if (f) setDocFile(f);
  };

  const handleAudioChange = (f) => {
    if (f) setAudioFile(f);
  };

  const handleGenerate = async () => {
    setError('');
    const hasAvatar = avatarFile || selectedExample;
    const hasInput = inputMode === 'document' ? docFile : inputMode === 'text' ? textInput.trim() : audioFile;

    if (!hasAvatar) {
      setError('Please select or upload an avatar image.');
      return;
    }

    if (!hasInput) {
      setError(inputMode === 'document' ? 'Please upload a document.' : inputMode === 'text' ? 'Please enter text.' : 'Please upload an audio file.');
      return;
    }

    setLoading(true);
    setProgress(8);

    try {
      const fd = new FormData();

      // Handle avatar file (either uploaded or from example)
      if (avatarFile) {
        fd.append('face', avatarFile);
        fd.append('gender', uploadGender);
      } else if (selectedExample) {
        // Fetch the example image and convert to File
        const response = await fetch(selectedExample.src);
        const blob = await response.blob();
        const file = new File([blob], `${selectedExample.name}.jpg`, { type: 'image/jpeg' });
        fd.append('face', file);
        fd.append('gender', selectedExample.gender);
      }

      let endpoint;
      if (inputMode === 'document') {
        if (docType === 'pdf') {
          fd.append('pdf', docFile);
          endpoint = '/pdf-avatar';
        } else {
          fd.append('ppt', docFile);
          endpoint = '/ppt-avatar';
        }
      } else if (inputMode === 'text') {
        fd.append('text', textInput.trim());
        endpoint = '/text-avatar';
      } else if (inputMode === 'voice') {
        fd.append('audio', audioFile);
        endpoint = '/voice-avatar';
      }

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

          {/* Mode Toggle */}
          <Button
            className={`top-btn ${inputMode === 'document' ? 'active' : ''}`}
            onClick={() => {
              setInputMode('document');
              setTextInput('');
              setError('');
            }}
          >
            Document
          </Button>

          <Button
            className={`top-btn ${inputMode === 'text' ? 'active' : ''}`}
            onClick={() => {
              setInputMode('text');
              setDocFile(null);
              setAudioFile(null);
              setError('');
            }}
          >
            Text
          </Button>

          <Button
            className={`top-btn ${inputMode === 'voice' ? 'active' : ''}`}
            onClick={() => {
              setInputMode('voice');
              setDocFile(null);
              setTextInput('');
              setError('');
            }}
          >
            Voice
          </Button>

          {/* Document Type Buttons - only show when in document mode */}
          {inputMode === 'document' && (
            <>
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
            </>
          )}

          {/* Text Input - only show when in text mode */}
          {inputMode === 'text' && (
            <textarea
              placeholder="Enter your text here..."
              value={textInput}
              onChange={(e) => setTextInput(e.target.value)}
              style={{
                width: '300px',
                height: '40px',
                padding: '8px',
                borderRadius: '4px',
                border: '1px solid #ccc',
                resize: 'vertical',
                fontFamily: 'inherit'
              }}
            />
          )}

          {/* Audio Upload - only show when in voice mode */}
          {inputMode === 'voice' && (
            <label className="top-btn upload-label">
              <input
                type="file"
                accept="audio/*"
                onChange={(e) => handleAudioChange(e.target.files?.[0])}
                hidden
              />
              <CloudUploadIcon />

              {audioFile ? (
                <span style={{ color: "white", fontWeight: 600 }}>
                  {audioFile.name}
                </span>
              ) : (
                <span>Upload Audio</span>
              )}
            </label>
          )}
        </Box>

        {error && <Alert severity="error" className="top-error">{error}</Alert>}

        {/* main layout: left stacked boxes + right big video */}
        <Box className="main-grid">
          <Box className="left-column">
            {/* Avatar upload card */}
            <Box className="card avatar-card">
              <Typography className="card-title">Avatar Upload</Typography>
              <Box className="avatar-preview-area">
                {avatarFile ? (
                  <img src={URL.createObjectURL(avatarFile)} alt="avatar" className="avatar-preview" />
                ) : selectedExample ? (
                  <img src={selectedExample.src} alt="selected example" className="avatar-preview" />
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

              {/* Gender selector for uploaded avatars */}
              {avatarFile && (
                <Box sx={{ mt: 2 }}>
                  <Typography variant="subtitle2" sx={{ mb: 1, color: '#00d4ff' }}>
                    Select Gender for Voice:
                  </Typography>
                  <Box sx={{ display: 'flex', gap: 1 }}>
                    <Button
                      variant={uploadGender === 'male' ? 'contained' : 'outlined'}
                      onClick={() => setUploadGender('male')}
                      size="small"
                    >
                      Male
                    </Button>
                    <Button
                      variant={uploadGender === 'female' ? 'contained' : 'outlined'}
                      onClick={() => setUploadGender('female')}
                      size="small"
                    >
                      Female
                    </Button>
                  </Box>
                </Box>
              )}

              {/* Example Images Section */}
              <Box sx={{ mt: 2 }}>
                <Typography variant="subtitle2" sx={{ mb: 1, color: '#00d4ff' }}>
                  Or choose from examples:
                </Typography>
                <Box sx={{ display: 'flex', flexWrap: 'wrap', gap: 1 }}>
                  {exampleImages.map((example) => (
                    <Box
                      key={example.id}
                      onClick={() => handleExampleSelect(example)}
                      sx={{
                        width: 60,
                        height: 60,
                        border: selectedExample?.id === example.id ? '2px solid #00d4ff' : '2px solid transparent',
                        borderRadius: 1,
                        overflow: 'hidden',
                        cursor: 'pointer',
                        transition: 'border-color 0.2s',
                        '&:hover': {
                          borderColor: '#00d4ff',
                        },
                      }}
                    >
                      <img
                        src={example.src}
                        alt={example.name}
                        style={{
                          width: '100%',
                          height: '100%',
                          objectFit: 'cover',
                        }}
                        onError={(e) => {
                          e.target.src = 'data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHZpZXdCb3g9IjAgMCA2MCA2MCIgZmlsbD0ibm9uZSIgeG1sbnM9Imh0dHA6Ly93d3cudzMub3JnLzIwMDAvc3ZnIj4KPHJlY3Qgd2lkdGg9IjYwIiBoZWlnaHQ9IjYwIiBmaWxsPSIjRjNGNEY2Ii8+Cjx0ZXh0IHg9IjMwIiB5PSIzMCIgZm9udC1mYW1pbHk9IkFyaWFsLCBzYW5zLXNlcmlmIiBmb250LXNpemU9IjEyIiBmaWxsPSIjOUI5QkE0IiB0ZXh0LWFuY2hvcj0ibWlkZGxlIiBkeT0iMC4zZW0iPk5vIEltZzwvdGV4dD4KPHN2Zz4=';
                        }}
                      />
                    </Box>
                  ))}
                </Box>
              </Box>
            </Box>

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
                    <Button variant="contained" onClick={handleGenerate} disabled={loading || (!avatarFile && !selectedExample) || (inputMode === 'document' ? !docFile : inputMode === 'text' ? !textInput.trim() : !audioFile)}>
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
