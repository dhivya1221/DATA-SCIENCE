/**
 * Handles file uploads and dataset management for the Water Quality Dashboard
 */

document.addEventListener('DOMContentLoaded', function() {
    const uploadForm = document.getElementById('uploadForm');
    const uploadModal = document.getElementById('uploadModal');
    
    if (uploadForm) {
        // Handle form submission
        uploadForm.addEventListener('submit', handleFileUpload);
    }
    
    // Handle load dataset buttons
    document.addEventListener('click', function(e) {
        if (e.target.closest('.load-dataset')) {
            const button = e.target.closest('.load-dataset');
            const filename = button.dataset.filename;
            loadDataset(filename);
        }
    });
    
    // No longer need this event listener as we're handling the reload after upload
    // in the handleFileUpload function
});

/**
 * Handle file upload form submission
 */
async function handleFileUpload(e) {
    e.preventDefault();
    
    const form = e.target;
    const formData = new FormData(form);
    const submitButton = form.querySelector('button[type="submit"]');
    const spinner = document.getElementById('uploadSpinner');
    const buttonText = document.getElementById('uploadButtonText');
    const alertBox = document.getElementById('uploadAlert');
    
    // Show loading state
    submitButton.disabled = true;
    spinner.classList.remove('d-none');
    buttonText.innerHTML = 'Uploading...';
    
    // Hide any previous alerts
    alertBox.classList.add('d-none');
    
    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (result.success) {
            // Show success message
            showAlert('File uploaded and processed successfully!', 'success');
            
            // Update the current dataset info
            updateDatasetInfo(result.dataset);
            
            // Reset the form
            form.reset();
            
            // Close the modal and refresh the page
            const modal = bootstrap.Modal.getInstance(document.getElementById('uploadModal'));
            if (modal) {
                modal.hide();
                // Small delay to let the modal close before refreshing
                setTimeout(() => {
                    window.location.reload();
                }, 300);
            } else {
                // Fallback in case we can't get the modal instance
                window.location.reload();
            }
        } else {
            throw new Error(result.error || 'Failed to upload file');
        }
    } catch (error) {
        console.error('Upload failed:', error);
        showAlert(`Error: ${error.message}`, 'danger');
    } finally {
        // Reset button state
        submitButton.disabled = false;
        spinner.classList.add('d-none');
        buttonText.innerHTML = '<i class="fas fa-upload me-1"></i> Upload Data';
    }
}

/**
 * Load a dataset by filename
 */
async function loadDataset(filename) {
    const alertBox = document.getElementById('uploadAlert');
    const loadButtons = document.querySelectorAll('.load-dataset');
    
    try {
        // Show loading state on the clicked button
        loadButtons.forEach(btn => {
            if (btn.dataset.filename === filename) {
                const spinner = document.createElement('span');
                spinner.className = 'spinner-border spinner-border-sm me-1';
                spinner.role = 'status';
                
                const originalContent = btn.innerHTML;
                btn.disabled = true;
                btn.innerHTML = '';
                btn.appendChild(spinner);
                btn.innerHTML += ' Loading...';
                
                // Store original content for later restoration
                btn.dataset.originalContent = originalContent;
            } else {
                btn.disabled = true;
            }
        });
        
        // In a real app, you would make an API call to load the dataset
        // For now, we'll just simulate a delay and refresh the page
        setTimeout(() => {
            // Set a flag to indicate a successful dataset load
            sessionStorage.setItem('datasetLoaded', 'true');
            window.location.reload();
        }, 1000);
        
    } catch (error) {
        console.error('Failed to load dataset:', error);
        showAlert(`Error loading dataset: ${error.message}`, 'danger');
        
        // Reset button states
        loadButtons.forEach(btn => {
            if (btn.dataset.originalContent) {
                btn.innerHTML = btn.dataset.originalContent;
                delete btn.dataset.originalContent;
            }
            btn.disabled = false;
        });
    }
}

/**
 * Show an alert message in the upload modal
 */
function showAlert(message, type = 'info') {
    const alertBox = document.getElementById('uploadAlert');
    if (!alertBox) return;
    
    alertBox.textContent = message;
    alertBox.className = `alert alert-${type} alert-dismissible fade show`;
    alertBox.classList.remove('d-none');
    
    // Auto-hide after 5 seconds
    setTimeout(() => {
        alertBox.classList.add('fade');
        setTimeout(() => {
            alertBox.classList.add('d-none');
            alertBox.classList.remove('fade');
        }, 150);
    }, 5000);
}

/**
 * Update the dataset information in the UI
 */
function updateDatasetInfo(dataset) {
    if (!dataset) return;
    
    // Update the current dataset section
    const datasetElement = document.querySelector('.current-dataset .card-body');
    if (datasetElement) {
        datasetElement.innerHTML = `
            <div class="d-flex justify-content-between align-items-center mb-2">
                <span class="fw-bold">${dataset.filename}</span>
                <span class="badge bg-${dataset.source_type === 'default' ? 'success' : 'primary'}">
                    ${dataset.source_type.charAt(0).toUpperCase() + dataset.source_type.slice(1)}
                </span>
            </div>
            <div class="d-flex justify-content-between text-muted small">
                <span>${dataset.rows} rows</span>
                <span>${dataset.columns} columns</span>
                <span>Uploaded: ${dataset.upload_date || 'Just now'}</span>
            </div>
        `;
    }
    
    // Update the stats cards
    const statsCards = document.querySelectorAll('.stats-card');
    if (statsCards.length > 0) {
        const safeCount = dataset.rows - (dataset.unsafe_count || 0);
        const safetyRate = Math.round((safeCount / dataset.rows) * 100);
        
        // Update samples analyzed
        const samplesCard = statsCards[0].querySelector('.stats-value');
        if (samplesCard) samplesCard.textContent = dataset.rows;
        
        // Update safe samples
        const safeCard = statsCards[1].querySelector('.stats-value');
        if (safeCard) safeCard.textContent = safeCount;
        
        // Update unsafe samples
        const unsafeCard = statsCards[2].querySelector('.stats-value');
        if (unsafeCard) unsafeCard.textContent = dataset.unsafe_count || 0;
        
        // Update safety rate
        const rateCard = statsCards[3].querySelector('.stats-value');
        if (rateCard) rateCard.textContent = `${safetyRate}%`;
    }
}

// Check if we need to show a success message after page load
document.addEventListener('DOMContentLoaded', function() {
    if (sessionStorage.getItem('datasetLoaded') === 'true') {
        showAlert('Dataset loaded successfully!', 'success');
        sessionStorage.removeItem('datasetLoaded');
    }
});
