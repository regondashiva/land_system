from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import User, Nominee, OTPVerification, UserSession
from .backends import generate_otp
import re

class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    confirm_password = serializers.CharField(write_only=True)
    username = serializers.CharField(required=False)
    
    class Meta:
        model = User
        fields = [
            'email', 'username', 'first_name', 'last_name', 
            'password', 'confirm_password', 'phone_number', 
            'date_of_birth', 'address', 'government_id', 'role'
        ]
        extra_kwargs = {
            'password': {'write_only': True},
            'government_id': {'required': False},
            'role': {'default': 'LAND_OWNER'}
        }
    
    def validate_email(self, value):
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value
    
    def validate(self, attrs):
        if attrs['password'] != attrs['confirm_password']:
            raise serializers.ValidationError("Passwords don't match.")
        
        # Generate username from email if not provided
        if not attrs.get('username'):
            attrs['username'] = attrs['email'].split('@')[0]
        
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('confirm_password')
        password = validated_data.pop('password')
        user = User.objects.create_user(**validated_data)
        user.set_password(password)
        user.save()
        return user
    
    def validate_phone_number(self, value):
        if value and not re.match(r'^\+?1?\d{9,15}$', value):
            raise serializers.ValidationError("Enter a valid phone number.")
        return value

class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField()
    otp_code = serializers.CharField(required=False)
    
    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')
        
        if email and password:
            user = authenticate(
                request=self.context.get('request'),
                username=email,
                password=password
            )
            
            if not user:
                raise serializers.ValidationError('Invalid credentials.')
            
            if not user.is_active:
                raise serializers.ValidationError('User account is disabled.')
            
            attrs['user'] = user
            return attrs
        else:
            raise serializers.ValidationError('Must include email and password.')

class OTPRequestSerializer(serializers.Serializer):
    email = serializers.EmailField()
    purpose = serializers.ChoiceField(choices=OTPVerification.PURPOSE_CHOICES)
    
    def validate_email(self, value):
        try:
            user = User.objects.get(email=value)
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("User with this email does not exist.")

class OTPVerifySerializer(serializers.Serializer):
    email = serializers.EmailField()
    otp_code = serializers.CharField(max_length=6)
    purpose = serializers.ChoiceField(choices=OTPVerification.PURPOSE_CHOICES)
    
    def validate(self, attrs):
        email = attrs.get('email')
        otp_code = attrs.get('otp_code')
        purpose = attrs.get('purpose')
        
        try:
            user = User.objects.get(email=email)
            otp = OTPVerification.objects.get(
                user=user,
                otp_code=otp_code,
                purpose=purpose
            )
            
            if not otp.is_valid():
                otp.attempts += 1
                otp.save()
                raise serializers.ValidationError("Invalid or expired OTP.")
            
            attrs['user'] = user
            attrs['otp'] = otp
            return attrs
            
        except User.DoesNotExist:
            raise serializers.ValidationError("User not found.")
        except OTPVerification.DoesNotExist:
            raise serializers.ValidationError("Invalid OTP.")

class UserProfileSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    
    class Meta:
        model = User
        fields = [
            'id', 'email', 'username', 'first_name', 'last_name', 
            'full_name', 'phone_number', 'role', 'is_verified', 
            'date_of_birth', 'address', 'government_id', 
            'profile_picture', 'created_at', 'last_login'
        ]
        read_only_fields = [
            'id', 'email', 'role', 'is_verified', 'created_at', 'last_login'
        ]
    
    def get_full_name(self, obj):
        return f"{obj.first_name} {obj.last_name}".strip()

class NomineeSerializer(serializers.ModelSerializer):
    nominee_email = serializers.EmailField(write_only=True)
    nominee_details = serializers.SerializerMethodField()
    
    class Meta:
        model = Nominee
        fields = [
            'id', 'nominee_email', 'nominee_details', 'is_active', 
            'assigned_at', 'assigned_by'
        ]
        read_only_fields = ['id', 'assigned_at', 'assigned_by']
    
    def get_nominee_details(self, obj):
        return {
            'id': obj.nominee_user.id,
            'email': obj.nominee_user.email,
            'full_name': f"{obj.nominee_user.first_name} {obj.nominee_user.last_name}".strip(),
            'phone_number': obj.nominee_user.phone_number
        }
    
    def validate_nominee_email(self, value):
        try:
            nominee_user = User.objects.get(email=value)
            if nominee_user.role != 'NOMINEE':
                raise serializers.ValidationError("User must have NOMINEE role.")
            return nominee_user
        except User.DoesNotExist:
            raise serializers.ValidationError("User with this email does not exist.")
    
    def create(self, validated_data):
        nominee_user = validated_data.pop('nominee_email')
        land_owner = self.context['request'].user
        
        # Check if nominee already exists
        if Nominee.objects.filter(
            land_owner=land_owner, 
            nominee_user=nominee_user
        ).exists():
            raise serializers.ValidationError("This user is already your nominee.")
        
        return Nominee.objects.create(
            land_owner=land_owner,
            nominee_user=nominee_user,
            assigned_by=land_owner,
            **validated_data
        )

class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField()
    new_password = serializers.CharField(validators=[validate_password])
    confirm_password = serializers.CharField()
    
    def validate_current_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError("Current password is incorrect.")
        return value
    
    def validate(self, attrs):
        if attrs['new_password'] != attrs['confirm_password']:
            raise serializers.ValidationError("New passwords don't match.")
        return attrs
    
    def save(self):
        user = self.context['request'].user
        user.set_password(self.validated_data['new_password'])
        user.save()
        return user

class PasswordResetSerializer(serializers.Serializer):
    email = serializers.EmailField()
    
    def validate_email(self, value):
        try:
            User.objects.get(email=value)
            return value
        except User.DoesNotExist:
            raise serializers.ValidationError("User with this email does not exist.")

class SessionSerializer(serializers.ModelSerializer):
    user_details = serializers.SerializerMethodField()
    
    class Meta:
        model = UserSession
        fields = [
            'id', 'session_token', 'ip_address', 'user_agent', 
            'is_active', 'created_at', 'last_activity', 'expires_at',
            'user_details'
        ]
        read_only_fields = fields
    
    def get_user_details(self, obj):
        return {
            'id': obj.user.id,
            'email': obj.user.email,
            'full_name': f"{obj.user.first_name} {obj.user.last_name}".strip()
        }
