// DOM elements
const uploadArea = document.getElementById('uploadArea');
const fileInput = document.getElementById('fileInput');
const uploadProgress = document.getElementById('uploadProgress');
const progressFill = document.getElementById('progressFill');
const progressText = document.getElementById('progressText');
const uploadResult = document.getElementById('uploadResult');
const errorMessage = document.getElementById('errorMessage');
const errorText = document.getElementById('errorText');
const downloadCleaned = document.getElementById('downloadCleaned');
const downloadZid = document.getElementById('downloadZid');

let currentSessionId = null;

// Initialize event listeners
document.addEventListener('DOMContentLoaded', function() {
    // Upload area click handler
    uploadArea.addEventListener('click', () => {
        fileInput.click();
    });

    // File input change handler
    fileInput.addEventListener('change', handleFileSelect);

    // Drag and drop handlers
    uploadArea.addEventListener('dragover', handleDragOver);
    uploadArea.addEventListener('dragleave', handleDragLeave);
    uploadArea.addEventListener('drop', handleDrop);

    // Browse link click handler
    const browseLink = document.querySelector('.browse-link');
    if (browseLink) {
        browseLink.addEventListener('click', (e) => {
            e.stopPropagation();
            fileInput.click();
        });
    }
});

// Drag and drop handlers
function handleDragOver(e) {
    e.preventDefault();
    uploadArea.classList.add('dragover');
}

function handleDragLeave(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');
}

function handleDrop(e) {
    e.preventDefault();
    uploadArea.classList.remove('dragover');

    const files = e.dataTransfer.files;
    if (files.length > 0) {
        handleFile(files[0]);
    }
}

// File selection handler
function handleFileSelect(e) {
    const file = e.target.files[0];
    if (file) {
        handleFile(file);
    }
}

// Main file handling function
function handleFile(file) {
    // Reset UI state
    hideAllMessages();

    // Validate file type
    if (!file.name.endsWith('.xlsx')) {
        showError('Please select an Excel file (.xlsx)');
        return;
    }

    // Validate file name
    if (file.name !== 'Stock Report.xlsx') {
        showError('File must be named exactly "Stock Report.xlsx"');
        return;
    }

    // Start upload
    uploadFile(file);
}

// Upload file to server
async function uploadFile(file) {
    const formData = new FormData();
    formData.append('file', file);

    try {
        // Show progress
        showProgress('Uploading file...');
        updateProgress(10);

        // Upload file
        const response = await fetch('/api/stock/upload', {
            method: 'POST',
            body: formData
        });

        updateProgress(50);

        const result = await response.json();

        if (!response.ok) {
            throw new Error(result.error || 'Upload failed');
        }

        // Store session ID
        currentSessionId = result.session_id;

        // Update progress
        updateProgress(100);
        progressText.textContent = 'Processing complete!';

        // Show results after a short delay
        setTimeout(() => {
            showResults();
            setupDownloadHandlers();
        }, 1000);

    } catch (error) {
        console.error('Upload error:', error);
        showError(error.message || 'Upload failed. Please try again.');
    }
}

// UI helper functions
function hideAllMessages() {
    uploadProgress.style.display = 'none';
    uploadResult.style.display = 'none';
    errorMessage.style.display = 'none';
}

function showProgress(text) {
    hideAllMessages();
    uploadProgress.style.display = 'block';
    progressText.textContent = text;
    updateProgress(0);
}

function updateProgress(percent) {
    progressFill.style.width = percent + '%';
}

function showResults() {
    hideAllMessages();
    uploadResult.style.display = 'block';
}

function showError(message) {
    hideAllMessages();
    errorMessage.style.display = 'block';
    errorText.textContent = message;
}

// Setup download button handlers
function setupDownloadHandlers() {
    if (!currentSessionId) return;

    downloadCleaned.onclick = () => {
        downloadFile('cleaned_stock_report.xlsx');
    };

    downloadZid.onclick = () => {
        downloadFile('Zid-Products-update.xlsx');
    };
}

// Download file function
function downloadFile(filename) {
    if (!currentSessionId) {
        showError('No session available for download');
        return;
    }

    const downloadUrl = `/api/stock/download/${currentSessionId}/${filename}`;

    // Create temporary link and trigger download
    const link = document.createElement('a');
    link.href = downloadUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
}

// Reset form function (for potential future use)
function resetForm() {
    fileInput.value = '';
    currentSessionId = null;
    hideAllMessages();
}