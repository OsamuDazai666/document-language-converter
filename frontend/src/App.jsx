import { useState, useCallback, useRef } from 'react';
import './index.css';

const SUPPORTED_LANGUAGES = [
  "English", "Spanish", "French", "German", "Urdu", 
  "Arabic", "Chinese", "Japanese", "Russian", "Hindi"
];

function App() {
  const [file, setFile] = useState(null);
  const [fromLang, setFromLang] = useState('English');
  const [toLang, setToLang] = useState('Urdu');
  const [isDragging, setIsDragging] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [error, setError] = useState(null);
  const [success, setSuccess] = useState(false);
  const fileInputRef = useRef(null);

  const handleDrag = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setIsDragging(true);
    } else if (e.type === 'dragleave') {
      setIsDragging(false);
    }
  }, []);

  const handleDrop = useCallback((e) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      const droppedFile = e.dataTransfer.files[0];
      validateAndSetFile(droppedFile);
    }
  }, []);

  const handleFileSelect = (e) => {
    if (e.target.files && e.target.files[0]) {
      validateAndSetFile(e.target.files[0]);
    }
  };

  const validateAndSetFile = (selectedFile) => {
    setError(null);
    setSuccess(false);
    
    const isValidType = selectedFile.name.endsWith('.pdf') || selectedFile.name.endsWith('.pptx');
    if (!isValidType) {
      setError('Please upload a .pdf or .pptx file.');
      return;
    }
    
    setFile(selectedFile);
  };

  const handleUpload = async () => {
    if (!file) return;

    setIsProcessing(true);
    setError(null);
    setSuccess(false);

    const formData = new FormData();
    formData.append('file', file);
    formData.append('from_lang', fromLang);
    formData.append('to_lang', toLang);

    try {
      const response = await fetch('http://localhost:8000/api/convert', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Failed to convert document');
      }

      // Handle file download
      const blob = await response.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `translated_${file.name.replace(/\.[^/.]+$/, "")}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);

      setSuccess(true);
    } catch (err) {
      setError(err.message || 'An error occurred during conversion.');
    } finally {
      setIsProcessing(false);
    }
  };

  return (
    <div className="app-container">
      <header className="header">
        <h1>LinguaDoc</h1>
        <p>Seamlessly translate your PDF and PPTX documents</p>
      </header>

      <main className="glass-panel">
        <div className="settings-group">
          <div className="input-field">
            <label htmlFor="fromLang">Source Language</label>
            <div className="select-wrapper">
              <select 
                id="fromLang"
                value={fromLang} 
                onChange={(e) => setFromLang(e.target.value)}
              >
                {SUPPORTED_LANGUAGES.map(lang => (
                  <option key={`from-${lang}`} value={lang}>{lang}</option>
                ))}
              </select>
            </div>
          </div>

          <div className="input-field">
            <label htmlFor="toLang">Target Language</label>
            <div className="select-wrapper">
              <select 
                id="toLang"
                value={toLang} 
                onChange={(e) => setToLang(e.target.value)}
              >
                {SUPPORTED_LANGUAGES.map(lang => (
                  <option key={`to-${lang}`} value={lang}>{lang}</option>
                ))}
              </select>
            </div>
          </div>
        </div>

        <div 
          className={`dropzone ${isDragging ? 'active' : ''} ${file ? 'has-file' : ''}`}
          onDragEnter={handleDrag}
          onDragLeave={handleDrag}
          onDragOver={handleDrag}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
        >
          <input 
            type="file" 
            ref={fileInputRef} 
            onChange={handleFileSelect} 
            accept=".pdf,.pptx" 
            style={{ display: 'none' }} 
          />
          
          {file ? (
            <div className="file-info">
              <span className="upload-icon">📄</span>
              <div>
                <div className="dropzone-text">{file.name}</div>
                <div className="dropzone-subtext">{(file.size / 1024 / 1024).toFixed(2)} MB • Ready to translate</div>
              </div>
            </div>
          ) : (
            <>
              <div className="upload-icon">☁️</div>
              <div className="dropzone-text">Drag & drop your document here</div>
              <div className="dropzone-subtext">Supports .PDF and .PPTX</div>
            </>
          )}
        </div>

        {error && <div className="status-message error">{error}</div>}
        {success && <div className="status-message success">Translation complete! Your file is downloading.</div>}

        <button 
          className="action-btn"
          onClick={handleUpload}
          disabled={!file || isProcessing}
        >
          {isProcessing ? (
            <><span className="loader"></span> Translating Document...</>
          ) : (
            'Translate Document'
          )}
        </button>
      </main>
    </div>
  );
}

export default App;
