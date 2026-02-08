from rest_framework import status, permissions
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import RetrieveUpdateAPIView
from django.contrib.auth import login, logout
from django.utils import timezone
from django.conf import settings
from django.shortcuts import get_object_or_404
from .models import User, OTPVerification, UserSession, LoginAttempt
from .serializers import (
    UserRegistrationSerializer, UserLoginSerializer, OTPRequestSerializer,
    OTPVerifySerializer, UserProfileSerializer, NomineeSerializer,
    PasswordChangeSerializer, PasswordResetSerializer, SessionSerializer
)
from .backends import generate_jwt_token, generate_otp
from .permissions import IsOwnerOrAdmin
import logging

logger = logging.getLogger('authentication')

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def log_login_attempt(request, email, status_code, failure_reason=None):
    LoginAttempt.objects.create(
        email=email,
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        status='SUCCESS' if status_code == 200 else 'FAILED',
        failure_reason=failure_reason
    )

class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            
            # Generate and send OTP for email verification
            otp_code = generate_otp()
            OTPVerification.objects.create(
                user=user,
                otp_code=otp_code,
                purpose='REGISTRATION',
                expires_at=timezone.now() + timezone.timedelta(minutes=10)
            )
            
            from authentication.utils import send_otp_email_sync
            send_otp_email_sync(user.email, otp_code, 'REGISTRATION')
            
            return Response({
                'message': 'Registration successful. Please verify your email.',
                'user_id': user.id,
                'email': user.email
            }, status=status.HTTP_201_CREATED)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = UserLoginSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            user = serializer.validated_data['user']
            
            # Create user session
            session_token = generate_jwt_token(user)
            user_session = UserSession.objects.create(
                user=user,
                session_token=session_token,
                ip_address=get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                expires_at=timezone.now() + timezone.timedelta(hours=24)
            )
            
            # Update last login
            user.last_login = timezone.now()
            user.last_login_ip = get_client_ip(request)
            user.save(update_fields=['last_login', 'last_login_ip'])
            
            # Log successful login
            log_login_attempt(request, user.email, 200)
            
            token_str = session_token.decode('utf-8') if isinstance(session_token, bytes) else session_token
            return Response({
                'message': 'Login successful',
                'token': token_str,
                'user': UserProfileSerializer(user).data,
                'session_id': str(user_session.id)
            }, status=status.HTTP_200_OK)
        
        # Log failed login
        email = request.data.get('email', '')
        log_login_attempt(request, email, 400, 'Invalid credentials')
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            # Deactivate user session
            session_token = request.auth
            if session_token:
                UserSession.objects.filter(
                    session_token=session_token,
                    user=request.user
                ).update(is_active=False)
            
            return Response({'message': 'Logout successful'}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Logout error: {str(e)}")
            return Response(
                {'error': 'Logout failed'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class RequestOTPView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = OTPRequestSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            purpose = serializer.validated_data['purpose']
            
            try:
                user = User.objects.get(email=email)
                
                # Generate OTP
                otp_code = generate_otp()
                
                # Invalidate previous OTPs for this purpose
                OTPVerification.objects.filter(
                    user=user,
                    purpose=purpose,
                    is_used=False
                ).update(is_used=True)
                
                # Create new OTP
                OTPVerification.objects.create(
                    user=user,
                    otp_code=otp_code,
                    purpose=purpose,
                    expires_at=timezone.now() + timezone.timedelta(minutes=10)
                )
                
                from authentication.utils import send_otp_email_sync
                send_otp_email_sync(user.email, otp_code, purpose)
                
                return Response({
                    'message': 'OTP sent successfully',
                    'purpose': purpose
                }, status=status.HTTP_200_OK)
                
            except User.DoesNotExist:
                return Response(
                    {'error': 'User not found'}, 
                    status=status.HTTP_404_NOT_FOUND
                )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class VerifyOTPView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = OTPVerifySerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            otp = serializer.validated_data['otp']
            
            # Mark OTP as used
            otp.is_used = True
            otp.save()
            
            # Verify user email if this is registration verification
            if otp.purpose == 'REGISTRATION':
                user.is_verified = True
                user.save(update_fields=['is_verified'])
            
            return Response({
                'message': 'OTP verified successfully',
                'purpose': otp.purpose
            }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ProfileView(RetrieveUpdateAPIView):
    serializer_class = UserProfileSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_object(self):
        return self.request.user

class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        serializer = PasswordChangeSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            serializer.save()
            return Response(
                {'message': 'Password changed successfully'},
                status=status.HTTP_200_OK
            )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    
    def post(self, request):
        serializer = PasswordResetSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            
            try:
                user = User.objects.get(email=email)
                
                # Generate OTP for password reset
                otp_code = generate_otp()
                
                OTPVerification.objects.create(
                    user=user,
                    otp_code=otp_code,
                    purpose='PASSWORD_RESET',
                    expires_at=timezone.now() + timezone.timedelta(minutes=10)
                )
                
                # TODO: Send password reset OTP via email
                
                return Response({
                    'message': 'Password reset OTP sent successfully'
                }, status=status.HTTP_200_OK)
                
            except User.DoesNotExist:
                # Don't reveal if user exists or not
                return Response({
                    'message': 'If an account exists with this email, a password reset OTP has been sent.'
                }, status=status.HTTP_200_OK)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class NomineeListView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        nominees = Nominee.objects.filter(land_owner=request.user, is_active=True)
        serializer = NomineeSerializer(nominees, many=True)
        return Response(serializer.data)
    
    def post(self, request):
        serializer = NomineeSerializer(
            data=request.data,
            context={'request': request}
        )
        if serializer.is_valid():
            nominee = serializer.save()
            return Response(
                NomineeSerializer(nominee).data,
                status=status.HTTP_201_CREATED
            )
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class NomineeDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrAdmin]
    
    def get_object(self, pk):
        return get_object_or_404(Nominee, pk=pk, land_owner=self.request.user)
    
    def delete(self, request, pk):
        nominee = self.get_object(pk)
        nominee.is_active = False
        nominee.save()
        return Response(
            {'message': 'Nominee removed successfully'},
            status=status.HTTP_200_OK
        )

class ActiveSessionsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        sessions = UserSession.objects.filter(
            user=request.user,
            is_active=True
        ).order_by('-last_activity')
        
        serializer = SessionSerializer(sessions, many=True)
        return Response(serializer.data)
    
    def delete(self, request, session_id):
        try:
            session = UserSession.objects.get(
                id=session_id,
                user=request.user,
                is_active=True
            )
            session.is_active = False
            session.save()
            
            return Response(
                {'message': 'Session terminated successfully'},
                status=status.HTTP_200_OK
            )
        except UserSession.DoesNotExist:
            return Response(
                {'error': 'Session not found'},
                status=status.HTTP_404_NOT_FOUND
            )

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def user_stats(request):
    """Get user statistics"""
    user = request.user
    
    stats = {
        'total_land_records': user.land_records.count(),
        'pending_mutations': user.mutation_requests.filter(status='PENDING').count(),
        'active_sessions': UserSession.objects.filter(
            user=user, 
            is_active=True
        ).count(),
        'last_login': user.last_login,
        'account_created': user.created_at
    }
    
    return Response(stats)
