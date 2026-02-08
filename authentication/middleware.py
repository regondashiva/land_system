import logging
from django.utils import timezone
from django.conf import settings
from .models import UserSession, LoginAttempt

logger = logging.getLogger('authentication')

class AuditMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Log user activity for authenticated users
        if hasattr(request, 'user') and request.user.is_authenticated:
            self.log_user_activity(request, response)
            
        return response
    
    def log_user_activity(self, request, response):
        try:
            # Get client IP
            x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
            if x_forwarded_for:
                ip_address = x_forwarded_for.split(',')[0]
            else:
                ip_address = request.META.get('REMOTE_ADDR')
            
            # Log sensitive actions
            sensitive_paths = [
                '/api/auth/login/',
                '/api/auth/logout/',
                '/api/mutations/approve/',
                '/api/mutations/reject/',
                '/api/documents/upload/',
            ]
            
            if request.path in sensitive_paths:
                logger.info(
                    f"Sensitive action: {request.method} {request.path} "
                    f"by user {request.user.email} from IP {ip_address}"
                )
                try:
                    from audit_logs.models import audit_manager
                    action_map = {
                        '/api/auth/login/': 'LOGIN',
                        '/api/auth/logout/': 'LOGOUT',
                        '/api/mutations/approve/': 'MUTATION_APPROVE',
                        '/api/mutations/reject/': 'MUTATION_REJECT',
                        '/api/documents/upload/': 'DOCUMENT_UPLOAD',
                    }
                    audit_manager.log_action(
                        user_id=request.user.id,
                        user_role=request.user.role,
                        action=action_map.get(request.path, 'SENSITIVE_ACTION'),
                        resource_type='API',
                        resource_id=request.path,
                        ip_address=ip_address,
                        user_agent=request.META.get('HTTP_USER_AGENT', ''),
                        status='SUCCESS' if response.status_code < 400 else 'FAILED'
                    )
                except Exception as e:
                    logger.warning(f"Audit log failed: {e}")
                
                # Update user's last login IP
                if request.path == '/api/auth/login/' and response.status_code == 200:
                    request.user.last_login_ip = ip_address
                    request.user.save(update_fields=['last_login_ip'])
                    
        except Exception as e:
            logger.error(f"Error in audit middleware: {str(e)}")

class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Add security headers
        response['X-Content-Type-Options'] = 'nosniff'
        response['X-Frame-Options'] = 'DENY'
        response['X-XSS-Protection'] = '1; mode=block'
        response['Strict-Transport-Security'] = 'max-age=31536000; includeSubDomains'
        response['Content-Security-Policy'] = "default-src 'self'"
        
        return response

class RateLimitMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response
        self.rate_limits = {
            '/api/auth/login/': {'max_requests': 5, 'window_minutes': 15},
            '/api/auth/register/': {'max_requests': 3, 'window_minutes': 60},
            '/api/auth/otp/': {'max_requests': 10, 'window_minutes': 60},
        }
    
    def __call__(self, request):
        # Check rate limiting for specific paths
        if request.path in self.rate_limits:
            if self.is_rate_limited(request):
                from django.http import JsonResponse
                return JsonResponse(
                    {'error': 'Too many requests. Please try again later.'},
                    status=429
                )
        
        return self.get_response(request)
    
    def is_rate_limited(self, request):
        # Get client IP
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip_address = x_forwarded_for.split(',')[0]
        else:
            ip_address = request.META.get('REMOTE_ADDR')
        
        # Check recent login attempts
        window_start = timezone.now() - timezone.timedelta(
            minutes=self.rate_limits[request.path]['window_minutes']
        )
        
        recent_attempts = LoginAttempt.objects.filter(
            ip_address=ip_address,
            timestamp__gte=window_start
        ).count()
        
        return recent_attempts >= self.rate_limits[request.path]['max_requests']
