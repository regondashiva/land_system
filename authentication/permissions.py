from rest_framework import permissions

class IsOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow owners of an object or admin to edit it.
    """
    
    def has_object_permission(self, request, view, obj):
        # Read permissions are allowed to any request,
        # so we'll always allow GET, HEAD or OPTIONS requests.
        if request.method in permissions.SAFE_METHODS:
            return True
        
        # Write permissions are only allowed to the owner or admin
        return obj.user == request.user or request.user.role == 'ADMIN'

class IsLandOwnerOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow land owners or admin.
    """
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and 
            (request.user.role in ['LAND_OWNER', 'ADMIN'])
        )

class IsGovtOfficialOrAdmin(permissions.BasePermission):
    """
    Custom permission to only allow government officials or admin.
    """
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and 
            (request.user.role in ['GOVT_OFFICIAL', 'ADMIN'])
        )

class IsNomineeOrOwner(permissions.BasePermission):
    """
    Custom permission to only allow nominees or the land owner.
    """
    
    def has_object_permission(self, request, view, obj):
        if not request.user.is_authenticated:
            return False
        
        # Check if user is the land owner
        if hasattr(obj, 'land_owner') and obj.land_owner == request.user:
            return True
        
        # Check if user is a nominee for this land owner
        if hasattr(obj, 'land_owner'):
            return obj.land_owner.nominees.filter(
                nominee_user=request.user, 
                is_active=True
            ).exists()
        
        return False

class IsVerifiedUser(permissions.BasePermission):
    """
    Custom permission to only allow verified users.
    """
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and 
            request.user.is_verified
        )

class CanInitiateMutation(permissions.BasePermission):
    """
    Custom permission to allow government officials to initiate mutations.
    """
    
    def has_permission(self, request, view):
        return (
            request.user.is_authenticated and 
            request.user.role in ['GOVT_OFFICIAL', 'ADMIN']
        )

class CanApproveMutation(permissions.BasePermission):
    """
    Custom permission to allow land owners and nominees to approve mutations.
    """
    
    def has_object_permission(self, request, view, obj):
        if not request.user.is_authenticated:
            return False
        
        # Land owner can approve
        if obj.land_owner == request.user:
            return True
        
        # Active nominees can approve
        return obj.land_owner.nominees.filter(
            nominee_user=request.user,
            is_active=True
        ).exists()

class HasActiveSession(permissions.BasePermission):
    """
    Custom permission to check if user has active session.
    """
    
    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        
        from .models import UserSession
        return UserSession.objects.filter(
            user=request.user,
            is_active=True
        ).exists()
