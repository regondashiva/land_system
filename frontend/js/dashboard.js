// Dashboard Functions and Data Loading

// Load Dashboard Data
async function loadDashboardData() {
    try {
        // Load statistics
        await loadDashboardStatistics();
        
        // Load recent activity
        await loadRecentActivity();
        
        // Load user's land records
        if (api.hasRole('LAND_OWNER') || api.hasRole('ADMIN')) {
            await loadUserLandRecords();
        }
        
    } catch (error) {
        console.error('Error loading dashboard data:', error);
        handleApiError(error, 'Failed to load dashboard data');
    }
}

// Load Dashboard Statistics (with skeleton automation)
async function loadDashboardStatistics() {
    // Show skeleton loaders during fetch
    const statsIds = ['totalLandRecords', 'verifiedRecords', 'pendingMutations', 'disputedRecords'];
    statsIds.forEach(id => {
        const el = document.getElementById(id);
        if (el) {
            el.innerHTML = '<span class="skeleton" style="display:inline-block;width:2em;height:1.2em;vertical-align:middle"></span>';
        }
    });

    try {
        const stats = await api.getLandRecordStatistics({ silent: true });
        
        const totalLandRecordsEl = document.getElementById('totalLandRecords');
        const verifiedRecordsEl = document.getElementById('verifiedRecords');
        const pendingMutationsEl = document.getElementById('pendingMutations');
        const disputedRecordsEl = document.getElementById('disputedRecords');
        
        if (totalLandRecordsEl) totalLandRecordsEl.textContent = stats.total_records ?? 0;
        if (verifiedRecordsEl) verifiedRecordsEl.textContent = stats.verified_records ?? 0;
        if (pendingMutationsEl) pendingMutationsEl.textContent = stats.pending_mutations ?? 0;
        if (disputedRecordsEl) disputedRecordsEl.textContent = stats.disputed_records ?? 0;
        
    } catch (error) {
        console.error('Error loading statistics:', error);
        const totalLandRecordsEl = document.getElementById('totalLandRecords');
        const verifiedRecordsEl = document.getElementById('verifiedRecords');
        const pendingMutationsEl = document.getElementById('pendingMutations');
        const disputedRecordsEl = document.getElementById('disputedRecords');
        
        if (totalLandRecordsEl) totalLandRecordsEl.textContent = '0';
        if (verifiedRecordsEl) verifiedRecordsEl.textContent = '0';
        if (pendingMutationsEl) pendingMutationsEl.textContent = '0';
        if (disputedRecordsEl) disputedRecordsEl.textContent = '0';
    }
}

// Load Recent Activity (with skeleton automation)
async function loadRecentActivity() {
    const container = document.getElementById('recentActivity');
    if (!container) return;

    // Show skeleton loader
    if (typeof DesignAutomation !== 'undefined' && DesignAutomation.skeletonActivity) {
        container.innerHTML = DesignAutomation.skeletonActivity(5);
    } else {
        container.innerHTML = '<div class="dashboard-empty"><i class="fas fa-spinner fa-spin"></i><br>Loading...</div>';
    }

    try {
        let activities = [];
        
        if (api.hasRole('LAND_OWNER') || api.hasRole('ADMIN')) {
            const landRecords = await api.getLandRecords();
            const records = (Array.isArray(landRecords) ? landRecords : []).slice(0, 5);
            activities = records.map(record => ({
                type: 'land_record',
                title: `Land Record: ${record.survey_number}`,
                description: record.location_description || '',
                date: record.created_at,
                status: record.status
            }));
        } else if (api.hasRole('GOVT_OFFICIAL') || api.hasRole('NOMINEE')) {
            const mutations = await api.getMutations();
            const list = (Array.isArray(mutations) ? mutations : []).slice(0, 5);
            activities = list.map(mutation => ({
                type: 'mutation',
                title: `Mutation: ${mutation.mutation_type || 'Request'}`,
                description: mutation.description || '',
                date: mutation.created_at,
                status: mutation.status
            }));
        }
        
        displayRecentActivity(activities);
        
    } catch (error) {
        console.error('Error loading recent activity:', error);
        container.innerHTML = '<div class="dashboard-empty"><i class="fas fa-exclamation-circle"></i><br>Unable to load activity</div>';
    }
}

// Display Recent Activity (advanced design)
function displayRecentActivity(activities) {
    const container = document.getElementById('recentActivity');
    if (!container) return;
    
    if (activities.length === 0) {
        container.innerHTML = '<div class="dashboard-empty"><i class="fas fa-inbox"></i><br>No recent activity</div>';
        return;
    }
    
    const activityHtml = activities.map(activity => `
        <div class="dashboard-activity-item">
            <div class="activity-title">${escapeHtml(activity.title)}</div>
            <div class="activity-desc">${escapeHtml((activity.description || '').substring(0, 60))}${(activity.description || '').length > 60 ? '...' : ''}</div>
            <div class="activity-meta">
                <span class="status-badge ${getStatusBadgeClass(activity.status)}">${getStatusText(activity.status)}</span>
                <span>${formatDate ? formatDate(activity.date) : new Date(activity.date).toLocaleDateString()}</span>
            </div>
        </div>
    `).join('');
    
    container.innerHTML = activityHtml;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Load User's Land Records
async function loadUserLandRecords() {
    try {
        const records = await api.getLandRecords();
        displayLandRecords(records);
    } catch (error) {
        console.error('Error loading land records:', error);
    }
}

// Display Land Records Grid
function displayLandRecords(records) {
    // This would be used in a dedicated land records page
    console.log('Land records:', records);
}

// Show Add Land Record Modal
function showAddLandRecord() {
    const modalHtml = `
        <div class="modal fade" id="addLandRecordModal" tabindex="-1">
            <div class="modal-dialog modal-xl">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Add New Land Record</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <form id="addLandRecordForm">
                            <div class="row">
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Survey Number *</label>
                                    <input type="text" class="form-control" id="surveyNumber" required>
                                </div>
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Title Deed Number *</label>
                                    <input type="text" class="form-control" id="titleDeedNumber" required>
                                </div>
                            </div>
                            <div class="row">
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Land Type *</label>
                                    <select class="form-select" id="landType" required>
                                        <option value="">Select Land Type</option>
                                        <option value="AGRICULTURAL">Agricultural</option>
                                        <option value="RESIDENTIAL">Residential</option>
                                        <option value="COMMERCIAL">Commercial</option>
                                        <option value="INDUSTRIAL">Industrial</option>
                                        <option value="GOVERNMENT">Government</option>
                                    </select>
                                </div>
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Area (sq meters) *</label>
                                    <input type="number" class="form-control" id="areaSqMeters" step="0.01" required>
                                </div>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Location Description *</label>
                                <textarea class="form-control" id="locationDescription" rows="3" required></textarea>
                            </div>
                            <div class="row">
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Latitude</label>
                                    <input type="number" class="form-control" id="latitude" step="0.00000001">
                                </div>
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Longitude</label>
                                    <input type="number" class="form-control" id="longitude" step="0.00000001">
                                </div>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Market Value</label>
                                <input type="number" class="form-control" id="marketValue" step="0.01">
                            </div>
                            <div class="d-flex gap-2">
                                <button type="submit" class="btn btn-primary">Create Land Record</button>
                                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                            </div>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove existing modal
    const existingModal = document.getElementById('addLandRecordModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Add modal to body
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('addLandRecordModal'));
    modal.show();
    
    // Setup form handler
    setupAddLandRecordFormHandler();
}

// Setup Add Land Record Form Handler
function setupAddLandRecordFormHandler() {
    const form = document.getElementById('addLandRecordForm');
    if (!form) return;
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const formData = {
            survey_number: document.getElementById('surveyNumber').value,
            title_deed_number: document.getElementById('titleDeedNumber').value,
            land_type: document.getElementById('landType').value,
            area_sq_meters: parseFloat(document.getElementById('areaSqMeters').value),
            location_description: document.getElementById('locationDescription').value,
            latitude: document.getElementById('latitude').value || null,
            longitude: document.getElementById('longitude').value || null,
            market_value: document.getElementById('marketValue').value || null
        };
        
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        
        try {
            showLoadingSpinner(submitBtn);
            const response = await api.createLandRecord(formData);
            
            handleApiSuccess('Land record created successfully!');
            bootstrap.Modal.getInstance(document.getElementById('addLandRecordModal')).hide();
            
            // Reload dashboard data
            loadDashboardData();
            
            // Clear form
            document.getElementById('addLandRecordForm').reset();
            
        } catch (error) {
            handleApiError(error, 'Failed to create land record');
        } finally {
            hideLoadingSpinner(submitBtn, originalText);
        }
    });
}

// Show Mutation Request Modal
function showMutationRequest() {
    // First load user's land records
    loadLandRecordsForMutation();
}

// Load Land Records for Mutation
async function loadLandRecordsForMutation() {
    try {
        const records = await api.getLandRecords();
        
        if (records.length === 0) {
            handleApiError(new Error('You need to have land records before requesting mutations'));
            return;
        }
        
        const modalHtml = `
            <div class="modal fade" id="mutationRequestModal" tabindex="-1">
                <div class="modal-dialog modal-xl">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Request Land Mutation</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <form id="mutationRequestForm">
                                <div class="row">
                                    <div class="col-md-6 mb-3">
                                        <label class="form-label">Land Record *</label>
                                        <select class="form-select" id="mutationLandRecord" required>
                                            <option value="">Select Land Record</option>
                                            ${records.map(record => 
                                                `<option value="${record.id}">${record.survey_number} - ${record.location_description}</option>`
                                            ).join('')}
                                        </select>
                                    </div>
                                    <div class="col-md-6 mb-3">
                                        <label class="form-label">Mutation Type *</label>
                                        <select class="form-select" id="mutationType" required>
                                            <option value="">Select Mutation Type</option>
                                            <option value="OWNERSHIP_TRANSFER">Ownership Transfer</option>
                                            <option value="TITLE_CORRECTION">Title Correction</option>
                                            <option value="BOUNDARY_CHANGE">Boundary Change</option>
                                            <option value="LAND_USE_CHANGE">Land Use Change</option>
                                            <option value="NAME_CORRECTION">Name Correction</option>
                                            <option value="OTHER">Other</option>
                                        </select>
                                    </div>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Description *</label>
                                    <textarea class="form-control" id="mutationDescription" rows="4" required></textarea>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Evidence Description</label>
                                    <textarea class="form-control" id="evidenceDescription" rows="3"></textarea>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">New Owner Details (for ownership transfer)</label>
                                    <input type="text" class="form-control" id="newOwnerDetails" placeholder="Name, email, phone of new owner">
                                </div>
                                <div class="d-flex gap-2">
                                    <button type="submit" class="btn btn-primary">Submit Mutation Request</button>
                                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                                </div>
                            </form>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Remove existing modal
        const existingModal = document.getElementById('mutationRequestModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // Add modal to body
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('mutationRequestModal'));
        modal.show();
        
        // Setup form handler
        setupMutationRequestFormHandler();
        
    } catch (error) {
        handleApiError(error, 'Failed to load land records for mutation');
    }
}

// Setup Mutation Request Form Handler
function setupMutationRequestFormHandler() {
    const form = document.getElementById('mutationRequestForm');
    if (!form) return;
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const formData = {
            land_record: document.getElementById('mutationLandRecord').value,
            mutation_type: document.getElementById('mutationType').value,
            description: document.getElementById('mutationDescription').value,
            evidence_description: document.getElementById('evidenceDescription').value,
            new_owner_details: document.getElementById('newOwnerDetails').value || null
        };
        
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        
        try {
            showLoadingSpinner(submitBtn);
            const response = await api.createMutation(formData);
            
            handleApiSuccess('Mutation request submitted successfully!');
            bootstrap.Modal.getInstance(document.getElementById('mutationRequestModal')).hide();
            
            // Reload dashboard data
            loadDashboardData();
            
            // Clear form
            document.getElementById('mutationRequestForm').reset();
            
        } catch (error) {
            handleApiError(error, 'Failed to submit mutation request');
        } finally {
            hideLoadingSpinner(submitBtn, originalText);
        }
    });
}

// Show Document Upload Modal
function showDocumentUpload() {
    // First load land records for selection
    loadLandRecordsForDocumentUpload();
}

// Load Land Records for Document Upload
async function loadLandRecordsForDocumentUpload() {
    try {
        const records = await api.getLandRecords();
        
        if (records.length === 0) {
            handleApiError(new Error('You need to have land records before uploading documents'));
            return;
        }
        
        const modalHtml = `
            <div class="modal fade" id="documentUploadModal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Upload Document</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <form id="documentUploadForm">
                                <div class="mb-3">
                                    <label class="form-label">Land Record *</label>
                                    <select class="form-select" id="documentLandRecord" required>
                                        <option value="">Select Land Record</option>
                                        ${records.map(record => 
                                            `<option value="${record.id}">${record.survey_number} - ${record.location_description}</option>`
                                        ).join('')}
                                    </select>
                                </div>
                                <div class="row">
                                    <div class="col-md-6 mb-3">
                                        <label class="form-label">Document Type *</label>
                                        <select class="form-select" id="documentType" required>
                                            <option value="">Select Document Type</option>
                                            <option value="TITLE_DEED">Title Deed</option>
                                            <option value="SURVEY_MAP">Survey Map</option>
                                            <option value="TAX_RECEIPT">Tax Receipt</option>
                                            <option value="IDENTITY_PROOF">Identity Proof</option>
                                            <option value="OTHER">Other</option>
                                        </select>
                                    </div>
                                    <div class="col-md-6 mb-3">
                                        <label class="form-label">Document Title *</label>
                                        <input type="text" class="form-control" id="documentTitle" required>
                                    </div>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Description</label>
                                    <textarea class="form-control" id="documentDescription" rows="3"></textarea>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Document File *</label>
                                    <input type="file" class="form-control" id="documentFile" accept=".pdf,.jpg,.jpeg,.png,.tiff" required>
                                    <div class="form-text">Supported formats: PDF, JPG, PNG, TIFF (Max 10MB)</div>
                                </div>
                                <div class="d-flex gap-2">
                                    <button type="submit" class="btn btn-primary">Upload Document</button>
                                    <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                                </div>
                            </form>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Remove existing modal
        const existingModal = document.getElementById('documentUploadModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // Add modal to body
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('documentUploadModal'));
        modal.show();
        
        // Setup form handler
        setupDocumentUploadFormHandler();
        
    } catch (error) {
        handleApiError(error, 'Failed to load land records for document upload');
    }
}

// Setup Document Upload Form Handler
function setupDocumentUploadFormHandler() {
    const form = document.getElementById('documentUploadForm');
    if (!form) return;
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const fileInput = document.getElementById('documentFile');
        const file = fileInput.files[0];
        
        if (!file) {
            handleApiError(new Error('Please select a file to upload'));
            return;
        }
        
        // File validation
        const maxSize = 10 * 1024 * 1024; // 10MB
        if (file.size > maxSize) {
            handleApiError(new Error('File size must be less than 10MB'));
            return;
        }
        
        const formData = new FormData();
        formData.append('document_type', document.getElementById('documentType').value);
        formData.append('title', document.getElementById('documentTitle').value);
        formData.append('description', document.getElementById('documentDescription').value);
        formData.append('document_file', file);
        
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        
        try {
            showLoadingSpinner(submitBtn);
            const landRecordId = document.getElementById('documentLandRecord').value;
            const response = await api.uploadLandDocument(landRecordId, formData);
            
            handleApiSuccess('Document uploaded successfully!');
            bootstrap.Modal.getInstance(document.getElementById('documentUploadModal')).hide();
            
            // Clear form
            document.getElementById('documentUploadForm').reset();
            
        } catch (error) {
            handleApiError(error, 'Failed to upload document');
        } finally {
            hideLoadingSpinner(submitBtn, originalText);
        }
    });
}

// Show Search Records Modal
function showSearchRecords() {
    const modalHtml = `
        <div class="modal fade" id="searchRecordsModal" tabindex="-1">
            <div class="modal-dialog modal-lg">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Search Land Records</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <form id="searchForm">
                            <div class="row">
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Search Query</label>
                                    <input type="text" class="form-control" id="searchQuery" placeholder="Survey number, title deed, or location">
                                </div>
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Land Type</label>
                                    <select class="form-select" id="searchLandType">
                                        <option value="">All Types</option>
                                        <option value="AGRICULTURAL">Agricultural</option>
                                        <option value="RESIDENTIAL">Residential</option>
                                        <option value="COMMERCIAL">Commercial</option>
                                        <option value="INDUSTRIAL">Industrial</option>
                                        <option value="GOVERNMENT">Government</option>
                                    </select>
                                </div>
                            </div>
                            <div class="row">
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Status</label>
                                    <select class="form-select" id="searchStatus">
                                        <option value="">All Status</option>
                                        <option value="ACTIVE">Active</option>
                                        <option value="INACTIVE">Inactive</option>
                                        <option value="DISPUTED">Disputed</option>
                                    </select>
                                </div>
                                <div class="col-md-6 mb-3">
                                    <label class="form-label">Min Area (sq meters)</label>
                                    <input type="number" class="form-control" id="searchMinArea" step="0.01">
                                </div>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Max Area (sq meters)</label>
                                <input type="number" class="form-control" id="searchMaxArea" step="0.01">
                            </div>
                            <div class="d-flex gap-2">
                                <button type="submit" class="btn btn-primary">Search</button>
                                <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Cancel</button>
                            </div>
                        </form>
                        <div id="searchResults" class="mt-4"></div>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove existing modal
    const existingModal = document.getElementById('searchRecordsModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Add modal to body
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('searchRecordsModal'));
    modal.show();
    
    // Setup form handler
    setupSearchFormHandler();
}

// Setup Search Form Handler
function setupSearchFormHandler() {
    const form = document.getElementById('searchForm');
    if (!form) return;
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const searchParams = {
            q: document.getElementById('searchQuery').value,
            land_type: document.getElementById('searchLandType').value,
            status: document.getElementById('searchStatus').value,
            min_area: document.getElementById('searchMinArea').value || undefined,
            max_area: document.getElementById('searchMaxArea').value || undefined
        };
        
        // Remove empty parameters
        Object.keys(searchParams).forEach(key => {
            if (!searchParams[key]) delete searchParams[key];
        });
        
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        const resultsContainer = document.getElementById('searchResults');
        
        try {
            showLoadingSpinner(submitBtn);
            resultsContainer.innerHTML = '<div class="text-center">Searching...</div>';
            
            const results = await api.searchLandRecords(searchParams);
            displaySearchResults(results);
            
        } catch (error) {
            handleApiError(error, 'Search failed');
            resultsContainer.innerHTML = '<div class="text-danger">Search failed. Please try again.</div>';
        } finally {
            hideLoadingSpinner(submitBtn, originalText);
        }
    });
}

// Display Search Results
function displaySearchResults(results) {
    const container = document.getElementById('searchResults');
    
    if (results.length === 0) {
        container.innerHTML = '<div class="text-center text-muted">No records found</div>';
        return;
    }
    
    const resultsHtml = `
        <h6>Found ${results.length} records:</h6>
        <div class="row">
            ${results.map(record => `
                <div class="col-md-6 mb-3">
                    <div class="land-record-card">
                        <div class="land-record-title">${record.survey_number}</div>
                        <div class="land-record-meta">
                            ${record.location_description}<br>
                            Area: ${record.area_sq_meters} sq meters<br>
                            Status: <span class="status-badge ${getStatusBadgeClass(record.status)}">${getStatusText(record.status)}</span>
                        </div>
                        <button class="btn btn-sm btn-primary mt-2" onclick="viewLandRecord('${record.id}')">
                            View Details
                        </button>
                    </div>
                </div>
            `).join('')}
        </div>
    `;
    
    container.innerHTML = resultsHtml;
}

// Load notification badge count
async function loadNotificationBadge() {
    try {
        const count = await api.getUnreadNotificationCount();
        const badge = document.getElementById('notificationBadge');
        const list = document.getElementById('notificationList');
        if (badge) {
            badge.textContent = count > 99 ? '99+' : count;
            badge.style.display = count > 0 ? 'inline' : 'none';
        }
        if (list && document.getElementById('notificationsDropdown')?.classList.contains('show')) {
            loadNotificationDropdown();
        }
    } catch (e) {
        console.warn('Notification count load failed:', e);
    }
}

// Load notification dropdown content
async function loadNotificationDropdown() {
    const list = document.getElementById('notificationList');
    if (!list) return;
    try {
        const notifications = await api.getNotifications();
        const items = Array.isArray(notifications) ? notifications : (notifications.results || []);
        if (items.length === 0) {
            list.innerHTML = '<div class="text-muted small">No notifications</div>';
        } else {
            list.innerHTML = items.slice(0, 5).map(n => `
                <div class="py-2 border-bottom">
                    <div class="fw-medium small">${escapeHtml(n.title)}</div>
                    <div class="text-muted" style="font-size: 0.85em;">${escapeHtml((n.message || '').substring(0, 60))}${(n.message || '').length > 60 ? '...' : ''}</div>
                    <div class="text-muted" style="font-size: 0.75em;">${formatDate ? formatDate(n.created_at) : new Date(n.created_at).toLocaleDateString()}</div>
                </div>
            `).join('');
        }
    } catch (e) {
        list.innerHTML = '<div class="text-muted small">Unable to load</div>';
    }
}

// Show notifications panel modal
async function showNotificationsPanel() {
    try {
        const notifications = await api.getNotifications();
        const items = Array.isArray(notifications) ? notifications : (notifications.results || []);
        const modalHtml = `
            <div class="modal fade" id="notificationsPanelModal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header d-flex justify-content-between align-items-center">
                            <h5 class="modal-title">Notifications</h5>
                            <button type="button" class="btn btn-sm btn-outline-primary" onclick="api.markAllNotificationsRead().then(()=>{loadNotificationBadge(); showNotificationsPanel();})">Mark all read</button>
                        </div>
                        <div class="modal-body" style="max-height: 400px; overflow-y: auto;">
                            ${items.length === 0 ? '<p class="text-muted">No notifications</p>' : items.map(n => `
                                <div class="card mb-2">
                                    <div class="card-body py-2">
                                        <div class="d-flex justify-content-between">
                                            <h6 class="card-title mb-1">${escapeHtml(n.title)}</h6>
                                            <small class="text-muted">${formatDate ? formatDate(n.created_at) : new Date(n.created_at).toLocaleDateString()}</small>
                                        </div>
                                        <p class="card-text small mb-0">${escapeHtml(n.message)}</p>
                                    </div>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                </div>
            </div>
        `;
        const existing = document.getElementById('notificationsPanelModal');
        if (existing) existing.remove();
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        const modal = new bootstrap.Modal(document.getElementById('notificationsPanelModal'));
        modal.show();
    } catch (error) {
        handleApiError(error, 'Failed to load notifications');
    }
}

function showAllNotifications() {
    showNotificationsPanel();
}

// Show mutations list with approve/reject
async function showMutationsList() {
    try {
        const mutations = await api.getMutations();
        const list = Array.isArray(mutations) ? mutations : (mutations.results || []);
        const canApprove = api.canPerformAction('approve_mutation') || api.hasRole('LAND_OWNER') || api.hasRole('NOMINEE');
        const modalHtml = `
            <div class="modal fade" id="mutationsListModal" tabindex="-1">
                <div class="modal-dialog modal-xl">
                    <div class="modal-content">
                        <div class="modal-header"><h5 class="modal-title">Mutations</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                        <div class="modal-body" style="max-height: 500px; overflow-y: auto;">
                            ${list.length === 0 ? '<p class="text-muted">No mutations</p>' : list.map(m => {
                                const ownerId = m.current_owner?.id || m.current_owner;
                                const needsOwnerApproval = m.status === 'PENDING' && ownerId === api.user?.id && !m.owner_approval;
                                const needsNomineeApproval = m.status === 'PENDING' && api.hasRole('NOMINEE') && m.owner_approval && !m.nominee_approval;
                                const canAct = canApprove && (needsOwnerApproval || needsNomineeApproval);
                                const approvalType = needsOwnerApproval ? 'OWNER' : (needsNomineeApproval ? 'NOMINEE' : null);
                                return `
                                <div class="card mb-2">
                                    <div class="card-body">
                                        <div class="d-flex justify-content-between align-items-start">
                                            <div>
                                                <h6>${m.mutation_type || 'Mutation'} - ${m.land_record?.survey_number || 'N/A'}</h6>
                                                <p class="small text-muted mb-1">${(m.description || '').substring(0, 100)}...</p>
                                                <span class="badge bg-${m.status === 'REJECTED' ? 'danger' : m.status === 'DUAL_APPROVED' ? 'success' : 'warning'}">${m.status}</span>
                                            </div>
                                            ${canAct ? `
                                                <div class="btn-group">
                                                    <button class="btn btn-sm btn-success" onclick="showApproveMutationModal('${m.id}', '${approvalType}')">Approve</button>
                                                    <button class="btn btn-sm btn-danger" onclick="showRejectMutationModal('${m.id}')">Reject</button>
                                                </div>
                                            ` : ''}
                                        </div>
                                    </div>
                                </div>
                            `}).join('')}
                        </div>
                    </div>
                </div>
            </div>
        `;
        const existing = document.getElementById('mutationsListModal');
        if (existing) existing.remove();
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        new bootstrap.Modal(document.getElementById('mutationsListModal')).show();
    } catch (error) {
        handleApiError(error, 'Failed to load mutations');
    }
}

function showApproveMutationModal(mutationId, approvalType) {
    const otpHtml = `
        <div class="mb-3">
            <label class="form-label">OTP (if required)</label>
            <input type="text" class="form-control" id="approvalOtp" placeholder="Enter OTP from email" maxlength="6">
            <button type="button" class="btn btn-sm btn-outline-secondary mt-1" onclick="api.requestApprovalOtp('${mutationId}', '${approvalType}').then(()=>showToast('OTP sent to your email')).catch(e=>handleApiError(e))">Send OTP</button>
        </div>`;
    const modalHtml = `
        <div class="modal fade" id="approveMutationModal" tabindex="-1">
            <div class="modal-dialog">
                <div class="modal-content">
                    <div class="modal-header"><h5>Approve Mutation</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                    <div class="modal-body">
                        <div class="mb-3">
                            <label class="form-label">Comments</label>
                            <textarea class="form-control" id="approvalComments" rows="2"></textarea>
                        </div>
                        ${otpHtml}
                        <button type="button" class="btn btn-primary" onclick="doApproveMutation('${mutationId}', '${approvalType}')">Confirm Approve</button>
                    </div>
                </div>
            </div>
        </div>`;
    const existing = document.getElementById('approveMutationModal');
    if (existing) existing.remove();
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    new bootstrap.Modal(document.getElementById('approveMutationModal')).show();
}

function doApproveMutation(mutationId, approvalType) {
    const comments = document.getElementById('approvalComments')?.value || '';
    const otp = document.getElementById('approvalOtp')?.value || '';
    api.approveMutation(mutationId, approvalType, comments, otp).then(() => {
        handleApiSuccess('Mutation approved');
        bootstrap.Modal.getInstance(document.getElementById('approveMutationModal')).hide();
        showMutationsList();
        loadDashboardData();
        loadNotificationBadge();
    }).catch(handleApiError);
}

function showRejectMutationModal(mutationId) {
    const modalHtml = `
        <div class="modal fade" id="rejectMutationModal" tabindex="-1">
            <div class="modal-dialog">
                <div class="modal-content">
                    <div class="modal-header"><h5>Reject Mutation</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                    <div class="modal-body">
                        <div class="mb-3">
                            <label class="form-label">Rejection Reason *</label>
                            <textarea class="form-control" id="rejectionReason" rows="3" required></textarea>
                        </div>
                        <button type="button" class="btn btn-danger" onclick="doRejectMutation('${mutationId}')">Confirm Reject</button>
                    </div>
                </div>
            </div>
        </div>`;
    const existing = document.getElementById('rejectMutationModal');
    if (existing) existing.remove();
    document.body.insertAdjacentHTML('beforeend', modalHtml);
    new bootstrap.Modal(document.getElementById('rejectMutationModal')).show();
}

function doRejectMutation(mutationId) {
    const reason = document.getElementById('rejectionReason')?.value;
    if (!reason) {
        showToast('Please enter rejection reason', 'error');
        return;
    }
    api.rejectMutation(mutationId, reason).then(() => {
        handleApiSuccess('Mutation rejected');
        bootstrap.Modal.getInstance(document.getElementById('rejectMutationModal')).hide();
        showMutationsList();
        loadDashboardData();
        loadNotificationBadge();
    }).catch(handleApiError);
}

// Nominee management (LAND_OWNER only)
async function showNomineeManagement() {
    try {
        const nominees = await api.getNominees();
        const list = Array.isArray(nominees) ? nominees : (nominees.results || nominees.nominees || []);
        const modalHtml = `
            <div class="modal fade" id="nomineeManagementModal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header"><h5 class="modal-title">Manage Nominees</h5><button type="button" class="btn-close" data-bs-dismiss="modal"></button></div>
                        <div class="modal-body">
                            <form id="addNomineeForm" class="mb-4">
                                <div class="input-group">
                                    <input type="email" class="form-control" id="newNomineeEmail" placeholder="Nominee email address" required>
                                    <button type="submit" class="btn btn-primary">Add Nominee</button>
                                </div>
                            </form>
                            <h6>Current Nominees</h6>
                            ${list.length === 0 ? '<p class="text-muted">No nominees assigned</p>' : list.map(n => `
                                <div class="d-flex justify-content-between align-items-center py-2 border-bottom">
                                    <span>${n.nominee_details?.email || n.nominee_email || 'N/A'}</span>
                                    <button class="btn btn-sm btn-outline-danger" onclick="api.removeNominee('${n.id}').then(()=>showNomineeManagement())">Remove</button>
                                </div>
                            `).join('')}
                        </div>
                    </div>
                </div>
            </div>`;
        const existing = document.getElementById('nomineeManagementModal');
        if (existing) existing.remove();
        document.body.insertAdjacentHTML('beforeend', modalHtml);
        const modal = new bootstrap.Modal(document.getElementById('nomineeManagementModal'));
        modal.show();
        document.getElementById('addNomineeForm')?.addEventListener('submit', async (e) => {
            e.preventDefault();
            const email = document.getElementById('newNomineeEmail').value;
            try {
                await api.addNominee(email);
                handleApiSuccess('Nominee added');
                showNomineeManagement();
            } catch (err) {
                handleApiError(err);
            }
        });
    } catch (error) {
        handleApiError(error, 'Failed to load nominees');
    }
}

// Wire notifications dropdown to load on show
document.addEventListener('DOMContentLoaded', () => {
    const dd = document.getElementById('notificationsDropdown');
    if (dd) {
        dd.addEventListener('show.bs.dropdown', () => loadNotificationDropdown());
    }
});

// View Land Record Details
async function viewLandRecord(recordId) {
    try {
        const record = await api.getLandRecord(recordId);
        
        // Create detail modal
        const detailHtml = `
            <div class="modal fade" id="landRecordDetailModal" tabindex="-1">
                <div class="modal-dialog modal-xl">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">Land Record Details</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <div class="row">
                                <div class="col-md-6">
                                    <h6>Basic Information</h6>
                                    <table class="table table-sm">
                                        <tr><td>Survey Number:</td><td><strong>${record.survey_number}</strong></td></tr>
                                        <tr><td>Title Deed Number:</td><td><strong>${record.title_deed_number}</strong></td></tr>
                                        <tr><td>Land Type:</td><td>${record.land_type}</td></tr>
                                        <tr><td>Area:</td><td>${record.area_sq_meters} sq meters</td></tr>
                                        <tr><td>Location:</td><td>${record.location_description}</td></tr>
                                        <tr><td>Status:</td><td><span class="status-badge ${getStatusBadgeClass(record.status)}">${getStatusText(record.status)}</span></td></tr>
                                    </table>
                                </div>
                                <div class="col-md-6">
                                    <h6>Ownership & Value</h6>
                                    <table class="table table-sm">
                                        <tr><td>Current Owner:</td><td>${record.owner_details?.full_name || 'N/A'}</td></tr>
                                        <tr><td>Ownership:</td><td>${record.ownership_percentage}%</td></tr>
                                        <tr><td>Market Value:</td><td>$${record.market_value || 'N/A'}</td></tr>
                                        <tr><td>Verified:</td><td>${record.is_verified ? 'Yes' : 'No'}</td></tr>
                                        <tr><td>Created:</td><td>${formatDate(record.created_at)}</td></tr>
                                    </table>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Remove existing modal
        const existingModal = document.getElementById('landRecordDetailModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // Add modal to body
        document.body.insertAdjacentHTML('beforeend', detailHtml);
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('landRecordDetailModal'));
        modal.show();
        
    } catch (error) {
        handleApiError(error, 'Failed to load land record details');
    }
}
