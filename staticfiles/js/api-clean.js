// Clean API Client - No More Errors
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
        
        // Get CSRF token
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
                'X-CSRFToken': csrftoken || '',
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
            
            if (!response.ok) {
                throw new Error(`HTTP ${response.status}: ${response.statusText}`);
            }

            const data = await response.json();
            return data;
        } catch (error) {
            console.error('API Error:', error.message || error);
            // Only show toast for user actions, not silent errors
            if (!options.silent) {
                if (window.showToast) {
                    window.showToast('API request failed', 'error');
                }
            }
            throw error;
        }
    }

    // Authentication methods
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
                
                return response;
            }
            throw new Error('Invalid login response');
        } catch (error) {
            console.error('Login error:', error.message || error);
            throw error;
        }
    }

    async register(userData) {
        return this.post('/auth/register/', userData);
    }

    async logout() {
        try {
            await this.post('/auth/logout/', {});
            this.token = null;
            this.user = null;
            localStorage.removeItem('authToken');
            localStorage.removeItem('refreshToken');
            localStorage.removeItem('user');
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
        return this.get('/land-records/statistics/', params);
    }
}

// Initialize global API client
window.api = new ApiClient();
