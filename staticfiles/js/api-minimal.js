// Minimal API Client - Zero Automatic Calls
const API_BASE_URL = 'http://127.0.0.1:8000/api';

class ApiClient {
    constructor() {
        this.token = localStorage.getItem('authToken');
        this.user = null;
        try {
            this.user = JSON.parse(localStorage.getItem('user') || 'null');
        } catch (e) {
            this.user = null;
        }
    }

    async request(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        
        // For API endpoints, we don't need CSRF token for POST requests
        // Django's SessionAuthentication handles this for API calls
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            credentials: 'same-origin',
            ...options
        };

        if (this.token) {
            config.headers['Authorization'] = `Bearer ${this.token}`;
        }

        try {
            const response = await fetch(url, config);
            
            if (!response.ok) {
                let errorMessage = `HTTP ${response.status}: ${response.statusText}`;
                try {
                    const errorData = await response.json();
                    if (errorData.detail) {
                        errorMessage = errorData.detail;
                    } else if (errorData.error) {
                        errorMessage = errorData.error;
                    }
                } catch (e) {
                    // Keep default error message
                }
                throw new Error(errorMessage);
            }

            const data = await response.json();
            return data;
        } catch (error) {
            console.error('API Error:', error.message || error);
            console.error('API Error Details:', {
                message: error.message,
                stack: error.stack,
                url: url,
                config: config,
                timestamp: new Date().toISOString()
            });
            // NEVER show automatic toasts - only user-initiated
            throw error;
        }
    }

    // Authentication methods - ONLY when called by user
    async login(email, password) {
        try {
            const response = await this.post('/auth/login/', { email, password });
            if (response.token) {
                this.token = response.token;
                localStorage.setItem('authToken', this.token);
                localStorage.setItem('refreshToken', response.refresh || '');
                
                // Store user details
                this.user = response.user;
                localStorage.setItem('user', JSON.stringify(this.user));
                
                // Show success message
                if (window.showToast) {
                    window.showToast('Login successful!', 'success');
                }
                
                return response;
            }
            throw new Error('Invalid login response');
        } catch (error) {
            console.error('Login error:', error.message || error);
            // Show error message
            if (window.showToast) {
                window.showToast('Login failed: ' + (error.message || error), 'error');
            }
            throw error;
        }
    }

    async register(userData) {
        try {
            const response = await this.post('/auth/register/', userData);
            if (window.showToast) {
                window.showToast('Registration successful!', 'success');
            }
            return response;
        } catch (error) {
            console.error('Register error:', error.message || error);
            if (window.showToast) {
                window.showToast('Registration failed: ' + (error.message || error), 'error');
            }
            throw error;
        }
    }

    async logout() {
        try {
            await this.post('/auth/logout/', {});
            this.token = null;
            this.user = null;
            localStorage.removeItem('authToken');
            localStorage.removeItem('refreshToken');
            localStorage.removeItem('user');
            
            if (window.showToast) {
                window.showToast('Logged out successfully!', 'success');
            }
        } catch (error) {
            console.error('Logout error:', error.message || error);
        }
    }

    // HTTP Methods
    async get(endpoint, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = queryString ? `${endpoint}?${queryString}` : endpoint;
        return this.request(url);
    }

    async post(endpoint, data) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    async put(endpoint, data) {
        return this.request(endpoint, {
            method: 'PUT',
            body: JSON.stringify(data)
        });
    }

    async delete(endpoint) {
        return this.request(endpoint, {
            method: 'DELETE'
        });
    }

    // Utility methods
    isAuthenticated() {
        return !!this.token && !!this.user;
    }

    getUserRole() {
        return this.user && this.user.role ? this.user.role : null;
    }

    hasRole(role) {
        const userRole = this.getUserRole();
        return userRole ? userRole === role : false;
    }

    getLandRecordStatistics(params = {}) {
        return this.get('/land-records/statistics/', { ...params, silent: true });
    }
}

// Initialize global API client
window.api = new ApiClient();

// Utility functions needed by auth.js
window.showLoadingSpinner = function(button, originalText) {
    if (button) {
        button.disabled = true;
        button.innerHTML = '<i class="fas fa-spinner fa-spin me-2"></i>Loading...';
    }
};

window.hideLoadingSpinner = function(button, originalText) {
    if (button) {
        button.disabled = false;
        button.innerHTML = originalText;
    }
};

window.showToast = function(message, type = 'info') {
    const toastEl = document.getElementById('toast');
    const toastMessage = document.getElementById('toastMessage');
    
    if (toastEl && toastMessage) {
        toastMessage.textContent = message;
        toastEl.className = 'toast align-items-center text-white bg-' + (type === 'error' ? 'danger' : type === 'success' ? 'success' : 'primary');
        
        const toast = new bootstrap.Toast(toastEl);
        toast.show();
    }
};

window.handleApiError = function(error, message = 'An error occurred') {
    console.error('API Error:', error);
    showToast(message + ': ' + (error.message || error), 'error');
};

window.handleApiSuccess = function(message) {
    showToast(message, 'success');
};

// Dashboard functions needed by frontend
window.loadDashboardData = function() {
    console.log('Dashboard data loading...');
    // Load statistics if user is authenticated
    if (window.api.isAuthenticated()) {
        window.api.getLandRecordStatistics()
            .then(data => {
                console.log('Dashboard data loaded:', data);
                // Update dashboard elements if they exist
                const totalEl = document.getElementById('totalLandRecords');
                const verifiedEl = document.getElementById('verifiedRecords');
                const pendingEl = document.getElementById('pendingMutations');
                const disputedEl = document.getElementById('disputedRecords');
                
                if (totalEl) totalEl.textContent = data.total_records || 0;
                if (verifiedEl) verifiedEl.textContent = data.verified_records || 0;
                if (pendingEl) pendingEl.textContent = data.pending_mutations || 0;
                if (disputedEl) disputedEl.textContent = data.disputed_records || 0;
            })
            .catch(error => {
                console.error('Dashboard load error:', error);
            });
    }
};

// Document upload function
window.showDocumentUpload = function() {
    console.log('Document upload modal');
    showToast('Document upload feature coming soon!', 'info');
};

// Add land record function
window.showAddLandRecord = function() {
    console.log('Add land record modal');
    showToast('Add land record feature coming soon!', 'info');
};

// Show/hide functions
window.showDashboard = function() {
    const heroSection = document.querySelector('.hero-section');
    const featuresSection = document.getElementById('features');
    const dashboardSection = document.getElementById('dashboardSection');
    
    if (heroSection) heroSection.style.display = 'none';
    if (featuresSection) featuresSection.style.display = 'none';
    if (dashboardSection) dashboardSection.style.display = 'block';
};

window.showHeroSection = function() {
    const heroSection = document.querySelector('.hero-section');
    const featuresSection = document.getElementById('features');
    const dashboardSection = document.getElementById('dashboardSection');
    
    if (heroSection) heroSection.style.display = 'block';
    if (featuresSection) featuresSection.style.display = 'block';
    if (dashboardSection) dashboardSection.style.display = 'none';
};

window.hideDashboard = function() {
    const dashboardSection = document.getElementById('dashboardSection');
    if (dashboardSection) dashboardSection.style.display = 'none';
};
