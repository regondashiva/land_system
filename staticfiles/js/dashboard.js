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

// Load Dashboard Statistics
async function loadDashboardStatistics() {
    try {
        const stats = await api.getLandRecordStatistics({}, { silent: true });
        
        const totalLandRecordsEl = document.getElementById('totalLandRecords');
        const verifiedRecordsEl = document.getElementById('verifiedRecords');
        const pendingMutationsEl = document.getElementById('pendingMutations');
        
        if (totalLandRecordsEl) totalLandRecordsEl.textContent = stats.total_records || 0;
        if (verifiedRecordsEl) verifiedRecordsEl.textContent = stats.verified_records || 0;
        if (pendingMutationsEl) pendingMutationsEl.textContent = stats.pending_mutations || 0;
        
        const disputedRecordsEl = document.getElementById('disputedRecords');
        if (disputedRecordsEl) disputedRecordsEl.textContent = stats.disputed_records || 0;
        
    } catch (error) {
        console.error('Error loading statistics:', error);
        // Set default values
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

// Load Recent Activity
async function loadRecentActivity() {
    try {
        let activities = [];
        
        if (api.hasRole('LAND_OWNER')) {
            // Load user's land records
            const landRecords = await api.getLandRecords({ limit: 5 });
            activities = landRecords.map(record => ({
                type: 'land_record',
                title: `Land Record: ${record.survey_number}`,
                description: record.location_description,
                date: record.created_at,
                status: record.status
            }));
        } else if (api.hasRole('GOVT_OFFICIAL')) {
            // Load recent mutations
            const mutations = await api.getMutations({ limit: 5 });
            activities = mutations.map(mutation => ({
                type: 'mutation',
                title: `Mutation: ${mutation.mutation_type}`,
                description: mutation.description,
                date: mutation.created_at,
                status: mutation.status
            }));
        }
        
        displayRecentActivity(activities);
        
    } catch (error) {
        console.error('Error loading recent activity:', error);
        document.getElementById('recentActivity').innerHTML = 
            '<div class="text-muted">Unable to load recent activity</div>';
    }
}

// Display Recent Activity
function displayRecentActivity(activities) {
    const container = document.getElementById('recentActivity');
    
    if (activities.length === 0) {
        container.innerHTML = '<div class="text-muted">No recent activity</div>';
        return;
    }
    
    const activityHtml = activities.map(activity => `
        <div class="activity-item">
            <div class="d-flex justify-content-between align-items-start">
                <div>
                    <div class="fw-bold">${activity.title}</div>
                    <div class="small">${activity.description}</div>
                </div>
                <div class="text-end">
                    <span class="status-badge ${getStatusBadgeClass(activity.status)}">
                        ${getStatusText(activity.status)}
                    </span>
                    <div class="small">${formatDate(activity.date)}</div>
                </div>
            </div>
        </div>
    `).join('');
    
    container.innerHTML = activityHtml;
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
                                            <option value="SALE_AGREEMENT">Sale Agreement</option>
                                            <option value="IDENTITY_PROOF">Identity Proof</option>
                                            <option value="ADDRESS_PROOF">Address Proof</option>
                                            <option value="TAX_RECEIPT">Tax Receipt</option>
                                            <option value="NOC">No Objection Certificate</option>
                                            <option value="COURT_ORDER">Court Order</option>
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
