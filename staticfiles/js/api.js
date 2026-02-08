// API Configuration and Base Functions
const API_BASE_URL = 'http://127.0.0.1:8000/api';

// API Client Class
class ApiClient {
    constructor() {
        this.token = localStorage.getItem('authToken');
        this.user = JSON.parse(localStorage.getItem('user') || 'null');
    }

    // Generic API request method
    async request(endpoint, options = {}) {
        const url = `${API_BASE_URL}${endpoint}`;
        
        // Get CSRF token from cookies
        const getCookie = (name) => {
            let cookieValue = null;
            if (document.cookie && document.cookie !== '') {
                const cookies = document.cookie.split(';');
                for (let i = 0; i < cookies.length; i++) {
                    const cookie = cookies[i].trim();
                    if (cookie.substring(0, name.length + 1) === (name + '=')) {
                        cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                        break;
                    }
                }
            }
            return cookieValue;
        };
        
        const csrftoken = getCookie('csrftoken');
        
        const config = {
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrftoken,
                ...options.headers
            },
            credentials: 'include',
            ...options
        };

        if (this.token) {
            config.headers['Authorization'] = `Bearer ${this.token}`;
        }

        try {
            const response = await fetch(url, config);
            
            // Handle non-JSON responses
            const contentType = response.headers.get('content-type');
            let data;
            
            if (contentType && contentType.includes('application/json')) {
                data = await response.json();
            } else {
                const text = await response.text();
                data = { message: text };
            }

            if (!response.ok) {
                const errorMessage = data.detail || data.error || data.message || `HTTP error! status: ${response.status}`;
                throw new Error(errorMessage);
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            console.error('URL:', url);
            console.error('Config:', config);
            console.error('Error details:', error.message || error);
            
            // Don't show toast for every error to avoid spam
            // Only show toast for user-initiated actions, not automatic loading
            if (!config.silent) {
                showToast('API request failed. Please try again.', 'error');
            }
            
            throw error;
        }
    }

    // HTTP Methods
    async get(endpoint, params = {}) {
        const queryString = new URLSearchParams(params).toString();
        const url = queryString ? `${endpoint}?${queryString}` : endpoint;
        return this.request(url);
    }

    async post(endpoint, data = {}) {
        return this.request(endpoint, {
            method: 'POST',
            body: JSON.stringify(data)
        });
    }

    async put(endpoint, data = {}) {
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

    // Authentication methods
    async login(email, password) {
        const response = await this.post('/auth/login/', { email, password });
        if (response.token) {
            this.token = response.token;
            localStorage.setItem('authToken', this.token);
            localStorage.setItem('refreshToken', response.refresh || '');
            
            // Store user details from response
            this.user = response.user;
            localStorage.setItem('user', JSON.stringify(this.user));
            
            return response;
        }
        throw new Error('Login failed');
    }

    async register(userData) {
        return this.post('/auth/register/', userData);
    }

    async logout() {
        if (this.token) {
            try {
                await this.post('/auth/logout/');
            } catch (error) {
                console.error('Logout error:', error);
            }
        }
        
        this.token = null;
        this.user = null;
        localStorage.removeItem('authToken');
        localStorage.removeItem('refreshToken');
        localStorage.removeItem('user');
    }

    async requestOtp(email) {
        return this.post('/auth/request-otp/', { email });
    }

    async verifyOtp(email, otp) {
        return this.post('/auth/verify-otp/', { email, otp });
    }

    // Land Records methods
    async getLandRecords(params = {}) {
        return this.get('/land-records/', params);
    }

    async getLandRecord(id) {
        return this.get(`/land-records/${id}/`);
    }

    async createLandRecord(data) {
        return this.post('/land-records/', data);
    }

    async updateLandRecord(id, data) {
        return this.put(`/land-records/${id}/`, data);
    }

    async verifyLandRecord(id) {
        return this.post(`/land-records/${id}/verify/`);
    }

    async searchLandRecords(params) {
        return this.get('/land-records/search/', params);
    }

    async getLandRecordStatistics() {
        return this.get('/land-records/statistics/');
    }

    // Documents methods
    async getLandDocuments(landRecordId) {
        return this.get(`/land-records/${landRecordId}/documents/`);
    }

    async uploadLandDocument(landRecordId, formData) {
        const url = `${API_BASE_URL}/land-records/${landRecordId}/documents/`;
        const config = {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${this.token}`
            },
            body: formData
        };
        
        const response = await fetch(url, config);
        return response.json();
    }

    // Mutation methods
    async getMutations(params = {}) {
        return this.get('/mutations/', params);
    }

    async getMutation(id) {
        return this.get(`/mutations/${id}/`);
    }

    async createMutation(data) {
        return this.post('/mutations/', data);
    }

    async approveMutation(id, approvalType, comments = '') {
        return this.post(`/mutations/${id}/approve/`, {
            approval_type: approvalType,
            comments
        });
    }

    async rejectMutation(id, rejectionReason) {
        return this.post(`/mutations/${id}/reject/`, {
            rejection_reason: rejectionReason
        });
    }

    async getMutationDocuments(mutationId) {
        return this.get(`/mutations/${mutationId}/documents/`);
    }

    async uploadMutationDocument(mutationId, formData) {
        const url = `${API_BASE_URL}/mutations/${mutationId}/documents/`;
        const config = {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${this.token}`
            },
            body: formData
        };
        
        const response = await fetch(url, config);
        return response.json();
    }

    async getMutationHistory(mutationId) {
        return this.get(`/mutations/${mutationId}/history/`);
    }

    async getMutationComments(mutationId) {
        return this.get(`/mutations/${mutationId}/comments/`);
    }

    async addMutationComment(mutationId, comment) {
        return this.post(`/mutations/${mutationId}/comments/`, { comment });
    }

    // User profile methods
    async getProfile() {
        return this.get('/auth/profile/');
    }

    async updateProfile(data) {
        return this.put('/auth/profile/', data);
    }

    async changePassword(oldPassword, newPassword) {
        return this.post('/auth/change-password/', {
            old_password: oldPassword,
            new_password: newPassword
        });
    }

    // Check authentication status
    isAuthenticated() {
        return !!this.token && !!this.user;
    }

    // Get current user role
    getUserRole() {
        return this.user ? this.user.role : null;
    }

    // Check if user has specific permission
    hasRole(role) {
        return this.getUserRole() === role;
    }

    // Check if user can perform action
    canPerformAction(action) {
        const role = this.getUserRole();
        const permissions = {
            'LAND_OWNER': ['view_own_records', 'create_mutation', 'approve_mutation'],
            'NOMINEE': ['view_assigned_records', 'approve_mutation'],
            'GOVT_OFFICIAL': ['view_all_records', 'verify_records', 'approve_mutation'],
            'ADMIN': ['view_all_records', 'manage_users', 'verify_records', 'approve_mutation']
        };
        
        return permissions[role] && permissions[role].includes(action);
    }
}

// Global API client instance
const api = new ApiClient();

// Utility functions
function showLoadingSpinner(element) {
    element.innerHTML = '<div class="loading-spinner"></div>';
}

function hideLoadingSpinner(element, originalContent) {
    element.innerHTML = originalContent;
}

function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function getStatusBadgeClass(status) {
    const statusClasses = {
        'ACTIVE': 'status-active',
        'PENDING': 'status-pending',
        'DISPUTED': 'status-disputed',
        'INACTIVE': 'status-inactive'
    };
    return statusClasses[status] || 'status-pending';
}

function getStatusText(status) {
    const statusTexts = {
        'ACTIVE': 'Active',
        'PENDING': 'Pending',
        'DISPUTED': 'Disputed',
        'INACTIVE': 'Inactive'
    };
    return statusTexts[status] || status;
}

// Error handling
function handleApiError(error, customMessage = '') {
    console.error('API Error:', error);
    const message = customMessage || error.message || 'An error occurred. Please try again.';
    showToast(message, 'error');
}

// Success handling
function handleApiSuccess(message) {
    showToast(message, 'success');
}

// Export for use in other files
window.api = api;
window.handleApiError = handleApiError;
window.handleApiSuccess = handleApiSuccess;
window.formatFileSize = formatFileSize;
window.formatDate = formatDate;
window.getStatusBadgeClass = getStatusBadgeClass;
window.getStatusText = getStatusText;
window.showLoadingSpinner = showLoadingSpinner;
window.hideLoadingSpinner = hideLoadingSpinner;
