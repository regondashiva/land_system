from django.urls import path
from . import views

app_name = 'authentication'

urlpatterns = [
    # Authentication endpoints
    path('register/', views.RegisterView.as_view(), name='register'),
    path('login/', views.LoginView.as_view(), name='login'),
    path('logout/', views.LogoutView.as_view(), name='logout'),
    
    # OTP endpoints
    path('otp/request/', views.RequestOTPView.as_view(), name='request-otp'),
    path('otp/verify/', views.VerifyOTPView.as_view(), name='verify-otp'),
    
    # Profile management
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('change-password/', views.ChangePasswordView.as_view(), name='change-password'),
    path('reset-password/', views.ResetPasswordView.as_view(), name='reset-password'),
    
    # Nominee management
    path('nominees/', views.NomineeListView.as_view(), name='nominee-list'),
    path('nominees/<uuid:pk>/', views.NomineeDetailView.as_view(), name='nominee-detail'),
    
    # Session management
    path('sessions/', views.ActiveSessionsView.as_view(), name='active-sessions'),
    path('sessions/<uuid:session_id>/', views.ActiveSessionsView.as_view(), name='terminate-session'),
    
    # User statistics
    path('stats/', views.user_stats, name='user-stats'),
]
