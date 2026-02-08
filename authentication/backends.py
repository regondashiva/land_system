import jwt
from django.conf import settings
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import authentication, exceptions
from rest_framework.authentication import BaseAuthentication
from .models import UserSession

User = get_user_model()

class JWTAuthentication(BaseAuthentication):
    def authenticate(self, request):
        auth_header = authentication.get_authorization_header(request).split()
        
        if not auth_header or auth_header[0].lower() != b'bearer':
            return None
            
        if len(auth_header) == 1:
            raise exceptions.AuthenticationFailed('Invalid token header. No credentials provided.')
        elif len(auth_header) > 2:
            raise exceptions.AuthenticationFailed('Invalid token header. Token string should not contain spaces.')
            
        try:
            token = auth_header[1].decode('utf-8')
            payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=['HS256'])
        except jwt.ExpiredSignatureError:
            raise exceptions.AuthenticationFailed('Token has expired.')
        except jwt.InvalidTokenError:
            raise exceptions.AuthenticationFailed('Invalid token.')
            
        user_id = payload.get('user_id')
        if not user_id:
            raise exceptions.AuthenticationFailed('Token payload invalid.')
            
        try:
            user = User.objects.get(id=user_id, is_active=True)
        except User.DoesNotExist:
            raise exceptions.AuthenticationFailed('User not found.')
            
        # Check if session is still active
        session_token = payload.get('session_token')
        if session_token:
            try:
                session = UserSession.objects.get(
                    session_token=session_token,
                    user=user,
                    is_active=True
                )
                if session.is_expired():
                    session.is_active = False
                    session.save()
                    raise exceptions.AuthenticationFailed('Session has expired.')
                    
                # Update last activity
                session.last_activity = timezone.now()
                session.save(update_fields=['last_activity'])
                
            except UserSession.DoesNotExist:
                raise exceptions.AuthenticationFailed('Invalid session.')
                
        return (user, token)
    
    def authenticate_header(self, request):
        return 'Bearer'

def generate_jwt_token(user, session_token=None):
    """Generate JWT token for user"""
    payload = {
        'user_id': str(user.id),
        'email': user.email,
        'role': user.role,
        'iat': timezone.now().timestamp(),
        'exp': (timezone.now() + timezone.timedelta(hours=24)).timestamp(),
    }
    
    if session_token:
        payload['session_token'] = session_token
        
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm='HS256')

def generate_otp():
    """Generate 6-digit OTP"""
    import random
    return str(random.randint(100000, 999999))
