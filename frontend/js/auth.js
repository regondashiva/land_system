// Authentication and User Management Functions

// Show/Hide Login Modal
function showLoginModal() {
    const modal = new bootstrap.Modal(document.getElementById('loginModal'));
    modal.show();
}

function hideLoginModal() {
    const modalEl = document.getElementById('loginModal');
    const modal = modalEl ? bootstrap.Modal.getInstance(modalEl) : null;
    if (modal) {
        modal.hide();
        // Clean up Bootstrap 5 backdrop if it remains
        setTimeout(() => {
            document.body.classList.remove('modal-open');
            document.body.style.overflow = '';
            document.body.style.paddingRight = '';
            const backdrops = document.querySelectorAll('.modal-backdrop');
            backdrops.forEach(el => el.remove());
        }, 300);
    }
}

// Show/Hide Register Modal
function showRegisterModal() {
    const modal = new bootstrap.Modal(document.getElementById('registerModal'));
    modal.show();
}

function hideRegisterModal() {
    const modal = bootstrap.Modal.getInstance(document.getElementById('registerModal'));
    if (modal) modal.hide();
}

// Login Form Handler
const loginForm = document.getElementById('loginForm');
if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const email = document.getElementById('loginEmail').value;
        const password = document.getElementById('loginPassword').value;
    const submitBtn = e.target.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    
    try {
        showLoadingSpinner(submitBtn);
        const response = await api.login(email, password);
        
        if (!response || !response.token) {
            throw new Error('Invalid login response');
        }
        
        handleApiSuccess('Login successful! Redirecting to dashboard...');
        hideLoginModal();
        updateAuthUI();
        showDashboard();
        
        // Load dashboard data
        setTimeout(() => {
            if (typeof loadDashboardData === 'function') loadDashboardData();
        }, 500);
        
    } catch (error) {
        console.error('Login error:', error);
        handleApiError(error, error.message || 'Login failed. Check credentials and try again.');
    } finally {
        hideLoadingSpinner(submitBtn, originalText);
    }
    });
}

// Register Form Handler
const registerForm = document.getElementById('registerForm');
if (registerForm) {
    registerForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const formData = {
            first_name: document.getElementById('firstName').value,
            last_name: document.getElementById('lastName').value,
            email: document.getElementById('registerEmail').value,
            phone_number: document.getElementById('phoneNumber').value,
            role: document.getElementById('userRole').value,
            password: document.getElementById('registerPassword').value,
            confirm_password: document.getElementById('confirmPassword').value
        };
    
    const submitBtn = e.target.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    
    // Validation
    if (formData.password !== formData.confirm_password) {
        handleApiError(new Error('Passwords do not match'));
        return;
    }
    
    if (formData.password.length < 8) {
        handleApiError(new Error('Password must be at least 8 characters long'));
        return;
    }
    
    try {
        showLoadingSpinner(submitBtn);
        const response = await api.register(formData);
        
        handleApiSuccess('Registration successful! Please check your email for verification.');
        hideRegisterModal();
        showLoginModal();
        
        // Clear form
        document.getElementById('registerForm').reset();
        
    } catch (error) {
        handleApiError(error, 'Registration failed. Please try again.');
    } finally {
        hideLoadingSpinner(submitBtn, originalText);
    }
    });
}

// Update Auth UI based on login status
function updateAuthUI() {
    const authButtons = document.getElementById('authButtons');
    const userMenu = document.getElementById('userMenu');
    const userName = document.getElementById('userName');
    
    if (api.isAuthenticated()) {
        if (authButtons) authButtons.style.display = 'none';
        if (userMenu) userMenu.style.display = 'flex';
        if (userName) userName.textContent = api.user.first_name || 'User';
        // Show nominee menu for land owners only
        const nomineeMenuItem = document.getElementById('nomineeMenuItem');
        const nomineeActionBtn = document.getElementById('nomineeActionBtn');
        if (nomineeMenuItem) nomineeMenuItem.style.display = api.hasRole('LAND_OWNER') ? 'block' : 'none';
        if (nomineeActionBtn) nomineeActionBtn.style.display = api.hasRole('LAND_OWNER') ? 'inline-flex' : 'none';
        // Load notifications count
        if (typeof loadNotificationBadge === 'function') loadNotificationBadge();
    } else {
        if (authButtons) authButtons.style.display = 'block';
        if (userMenu) userMenu.style.display = 'none';
    }
}

// Logout Function
async function logout() {
    if (confirm('Are you sure you want to logout?')) {
        try {
            await api.logout();
            handleApiSuccess('Logged out successfully');
            updateAuthUI();
            showHeroSection();
            hideDashboard();
        } catch (error) {
            handleApiError(error, 'Logout failed');
        }
    }
}

// Show Profile Modal
async function showProfile() {
    try {
        const profile = await api.getProfile();
        
        // Create profile modal dynamically
        const profileHtml = `
            <div class="modal fade" id="profileModal" tabindex="-1">
                <div class="modal-dialog modal-lg">
                    <div class="modal-content">
                        <div class="modal-header">
                            <h5 class="modal-title">User Profile</h5>
                            <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                        </div>
                        <div class="modal-body">
                            <form id="profileForm">
                                <div class="row">
                                    <div class="col-md-6 mb-3">
                                        <label class="form-label">First Name</label>
                                        <input type="text" class="form-control" id="profileFirstName" value="${profile.first_name}" required>
                                    </div>
                                    <div class="col-md-6 mb-3">
                                        <label class="form-label">Last Name</label>
                                        <input type="text" class="form-control" id="profileLastName" value="${profile.last_name}" required>
                                    </div>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Email</label>
                                    <input type="email" class="form-control" value="${profile.email}" readonly>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Phone Number</label>
                                    <input type="tel" class="form-control" id="profilePhone" value="${profile.phone_number || ''}">
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Role</label>
                                    <input type="text" class="form-control" value="${profile.role}" readonly>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Government ID</label>
                                    <input type="text" class="form-control" value="${profile.government_id || ''}" readonly>
                                </div>
                                <div class="mb-3">
                                    <label class="form-label">Verification Status</label>
                                    <div>
                                        <span class="badge ${profile.is_verified ? 'bg-success' : 'bg-warning'}">
                                            ${profile.is_verified ? 'Verified' : 'Not Verified'}
                                        </span>
                                    </div>
                                </div>
                                <div class="d-flex gap-2">
                                    <button type="submit" class="btn btn-primary">Update Profile</button>
                                    <button type="button" class="btn btn-secondary" onclick="showChangePasswordModal()">Change Password</button>
                                </div>
                            </form>
                        </div>
                    </div>
                </div>
            </div>
        `;
        
        // Remove existing profile modal if any
        const existingModal = document.getElementById('profileModal');
        if (existingModal) {
            existingModal.remove();
        }
        
        // Add modal to body
        document.body.insertAdjacentHTML('beforeend', profileHtml);
        
        // Show modal
        const modal = new bootstrap.Modal(document.getElementById('profileModal'));
        modal.show();
        
        // Setup form handler
        setupProfileFormHandler();
        
    } catch (error) {
        handleApiError(error, 'Failed to load profile');
    }
}

// Setup Profile Form Handler
function setupProfileFormHandler() {
    const form = document.getElementById('profileForm');
    if (!form) return;
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const formData = {
            first_name: document.getElementById('profileFirstName').value,
            last_name: document.getElementById('profileLastName').value,
            phone_number: document.getElementById('profilePhone').value
        };
        
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        
        try {
            showLoadingSpinner(submitBtn);
            const response = await api.updateProfile(formData);
            
            // Update local user data
            api.user = { ...api.user, ...formData };
            localStorage.setItem('user', JSON.stringify(api.user));
            
            handleApiSuccess('Profile updated successfully');
            bootstrap.Modal.getInstance(document.getElementById('profileModal')).hide();
            updateAuthUI();
            
        } catch (error) {
            handleApiError(error, 'Failed to update profile');
        } finally {
            hideLoadingSpinner(submitBtn, originalText);
        }
    });
}

// Change Password Modal
function showChangePasswordModal() {
    const passwordHtml = `
        <div class="modal fade" id="changePasswordModal" tabindex="-1">
            <div class="modal-dialog">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">Change Password</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        <form id="changePasswordForm">
                            <div class="mb-3">
                                <label class="form-label">Current Password</label>
                                <input type="password" class="form-control" id="currentPassword" required>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">New Password</label>
                                <input type="password" class="form-control" id="newPassword" required>
                            </div>
                            <div class="mb-3">
                                <label class="form-label">Confirm New Password</label>
                                <input type="password" class="form-control" id="confirmNewPassword" required>
                            </div>
                            <button type="submit" class="btn btn-primary w-100">Change Password</button>
                        </form>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Remove existing modal if any
    const existingModal = document.getElementById('changePasswordModal');
    if (existingModal) {
        existingModal.remove();
    }
    
    // Add modal to body
    document.body.insertAdjacentHTML('beforeend', passwordHtml);
    
    // Show modal
    const modal = new bootstrap.Modal(document.getElementById('changePasswordModal'));
    modal.show();
    
    // Setup form handler
    setupChangePasswordFormHandler();
}

// Setup Change Password Form Handler
function setupChangePasswordFormHandler() {
    const form = document.getElementById('changePasswordForm');
    if (!form) return;
    
    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        const currentPassword = document.getElementById('currentPassword').value;
        const newPassword = document.getElementById('newPassword').value;
        const confirmNewPassword = document.getElementById('confirmNewPassword').value;
        
        // Validation
        if (newPassword !== confirmNewPassword) {
            handleApiError(new Error('New passwords do not match'));
            return;
        }
        
        if (newPassword.length < 8) {
            handleApiError(new Error('New password must be at least 8 characters long'));
            return;
        }
        
        const submitBtn = e.target.querySelector('button[type="submit"]');
        const originalText = submitBtn.innerHTML;
        
        try {
            showLoadingSpinner(submitBtn);
            const response = await api.changePassword(currentPassword, newPassword);
            
            handleApiSuccess('Password changed successfully');
            bootstrap.Modal.getInstance(document.getElementById('changePasswordModal')).hide();
            
            // Clear form
            document.getElementById('changePasswordForm').reset();
            
        } catch (error) {
            handleApiError(error, 'Failed to change password');
        } finally {
            hideLoadingSpinner(submitBtn, originalText);
        }
    });
}

// Check authentication on page load
document.addEventListener('DOMContentLoaded', () => {
    updateAuthUI();
    
    // Only load dashboard if user is properly authenticated
    if (api.isAuthenticated() && api.user && api.user.email) {
        showDashboard();
        loadDashboardData();
    } else {
        showHeroSection();
    }
});

// Show/Hide different sections
function showHeroSection() {
    document.querySelector('.hero-section').style.display = 'block';
    document.getElementById('features').style.display = 'block';
    document.getElementById('dashboardSection').style.display = 'none';
}

function showDashboard() {
    const heroSection = document.querySelector('.hero-section');
    const featuresSection = document.getElementById('features');
    const dashboardSection = document.getElementById('dashboardSection');
    if (heroSection) heroSection.style.display = 'none';
    if (featuresSection) featuresSection.style.display = 'none';
    if (dashboardSection) {
        dashboardSection.style.display = 'block';
        // Scroll dashboard into view so user sees it
        setTimeout(() => dashboardSection.scrollIntoView({ behavior: 'smooth', block: 'start' }), 100);
    }
    // Update dashboard welcome with user name
    const userNameEl = document.getElementById('dashboardUserName');
    if (userNameEl && typeof api !== 'undefined' && api.user) {
        userNameEl.textContent = api.user.first_name || api.user.email || 'User';
    }
}

function hideDashboard() {
    document.getElementById('dashboardSection').style.display = 'none';
}

// Scroll to features
function scrollToFeatures() {
    document.getElementById('features').scrollIntoView({ behavior: 'smooth' });
}
