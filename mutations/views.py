from rest_framework import status, permissions, generics, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django.db.models import Q
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.conf import settings
import hashlib
import logging

from authentication.models import User
from authentication.permissions import IsLandOwnerOrAdmin, IsGovtOfficialOrAdmin, CanInitiateMutation, CanApproveMutation
from land_records.models import LandRecord
from audit_logs.models import audit_manager
from .models import MutationRequest, MutationDocument, MutationApproval, MutationHistory, MutationComment
from .serializers import (
    MutationRequestSerializer, MutationDocumentSerializer, MutationApprovalSerializer,
    MutationHistorySerializer, MutationCommentSerializer
)

logger = logging.getLogger('mutations')

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

class MutationPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class MutationRequestListCreateView(generics.ListCreateAPIView):
    serializer_class = MutationRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = MutationPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['description', 'land_record__survey_number']
    ordering_fields = ['created_at', 'status']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'ADMIN':
            return MutationRequest.objects.all()
        elif user.role == 'GOVT_OFFICIAL':
            return MutationRequest.objects.all()
        elif user.role == 'LAND_OWNER':
            return MutationRequest.objects.filter(
                Q(current_owner=user) | Q(requested_by=user)
            )
        elif user.role == 'NOMINEE':
            # Nominees can see mutations for land owners they represent
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            return MutationRequest.objects.filter(
                Q(current_owner__in=owner_ids) | Q(requested_by__in=owner_ids)
            )
        
        return MutationRequest.objects.none()
    
    def perform_create(self, serializer):
        land_record = serializer.validated_data.get('land_record')
        current_owner = land_record.current_owner if land_record else self.request.user
        mutation_request = serializer.save(
            requested_by=self.request.user,
            current_owner=current_owner
        )
        
        # Create history entry
        MutationHistory.objects.create(
            mutation_request=mutation_request,
            action='CREATED',
            description=f"Mutation request created by {self.request.user.email}",
            performed_by=self.request.user,
            ip_address=get_client_ip(self.request),
            user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
            new_values={'status': 'PENDING'}
        )
        # Audit log
        try:
            audit_manager.log_action(
                user_id=self.request.user.id,
                user_role=self.request.user.role,
                action='CREATE_MUTATION',
                resource_type='MutationRequest',
                resource_id=str(mutation_request.id),
                ip_address=get_client_ip(self.request),
                user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
                details={'survey_number': getattr(land_record, 'survey_number', None)}
            )
        except Exception as e:
            logger.warning(f"Audit log failed: {e}")
        # Notify current owner (if different from requester)
        if mutation_request.current_owner != self.request.user:
            try:
                from notifications.tasks import send_mutation_notification
                send_mutation_notification.delay(
                    mutation_request.current_owner.id,
                    'New Mutation Request',
                    f'A mutation request has been submitted for your land record.',
                    'MUTATION',
                    {'mutation_id': str(mutation_request.id)}
                )
            except Exception as e:
                logger.warning(f"Notification failed: {e}")

class MutationRequestDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = MutationRequestSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role in ['ADMIN', 'GOVT_OFFICIAL']:
            return MutationRequest.objects.all()
        elif user.role == 'LAND_OWNER':
            return MutationRequest.objects.filter(
                Q(current_owner=user) | Q(requested_by=user)
            )
        elif user.role == 'NOMINEE':
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            return MutationRequest.objects.filter(
                Q(current_owner__in=owner_ids) | Q(requested_by__in=owner_ids)
            )
        
        return MutationRequest.objects.none()

class MutationDocumentListCreateView(generics.ListCreateAPIView):
    serializer_class = MutationDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = MutationPagination
    filter_backends = [filters.SearchFilter]
    search_fields = ['title', 'description']
    
    def get_queryset(self):
        user = self.request.user
        mutation_id = self.kwargs.get('mutation_id')
        
        try:
            mutation_request = MutationRequest.objects.get(id=mutation_id)
        except MutationRequest.DoesNotExist:
            return MutationDocument.objects.none()
        
        # Check permissions
        if user.role in ['ADMIN', 'GOVT_OFFICIAL']:
            return MutationDocument.objects.filter(mutation_request=mutation_request)
        elif user.role == 'LAND_OWNER':
            if mutation_request.current_owner == user or mutation_request.requested_by == user:
                return MutationDocument.objects.filter(mutation_request=mutation_request)
        elif user.role == 'NOMINEE':
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            if mutation_request.current_owner.id in owner_ids:
                return MutationDocument.objects.filter(mutation_request=mutation_request)
        
        return MutationDocument.objects.none()
    
    def perform_create(self, serializer):
        mutation_id = self.kwargs.get('mutation_id')
        mutation_request = get_object_or_404(MutationRequest, id=mutation_id)
        
        # Generate file hash
        document_file = serializer.validated_data['document_file']
        file_hash = hashlib.sha256(document_file.read()).hexdigest()
        document_file.seek(0)
        
        document = serializer.save(
            mutation_request=mutation_request,
            file_hash=file_hash,
            uploaded_by=self.request.user
        )
        
        # Create history entry
        MutationHistory.objects.create(
            mutation_request=mutation_request,
            action='DOCUMENT_UPLOADED',
            description=f"Document '{document.title}' uploaded by {self.request.user.email}",
            performed_by=self.request.user,
            ip_address=get_client_ip(self.request),
            user_agent=self.request.META.get('HTTP_USER_AGENT', ''),
            new_values={'document_id': str(document.id)}
        )

class MutationDocumentDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = MutationDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role in ['ADMIN', 'GOVT_OFFICIAL']:
            return MutationDocument.objects.all()
        elif user.role == 'LAND_OWNER':
            return MutationDocument.objects.filter(
                mutation_request__current_owner=user
            )
        elif user.role == 'NOMINEE':
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            return MutationDocument.objects.filter(
                mutation_request__current_owner__in=owner_ids
            )
        
        return MutationDocument.objects.none()

class MutationCommentListCreateView(generics.ListCreateAPIView):
    serializer_class = MutationCommentSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = MutationPagination
    filter_backends = [filters.OrderingFilter]
    ordering_fields = ['created_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        mutation_id = self.kwargs.get('mutation_id')
        
        try:
            mutation_request = MutationRequest.objects.get(id=mutation_id)
        except MutationRequest.DoesNotExist:
            return MutationComment.objects.none()
        
        # Filter comments based on visibility and user role
        if user.role in ['ADMIN', 'GOVT_OFFICIAL']:
            return MutationComment.objects.filter(mutation_request=mutation_request)
        elif user.role == 'LAND_OWNER':
            if mutation_request.current_owner == user or mutation_request.requested_by == user:
                return MutationComment.objects.filter(
                    mutation_request=mutation_request
                ).filter(
                    Q(is_public=True) | Q(author=user)
                )
        elif user.role == 'NOMINEE':
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            if mutation_request.current_owner.id in owner_ids:
                return MutationComment.objects.filter(
                    mutation_request=mutation_request
                ).filter(
                    Q(is_public=True) | Q(author=user)
                )
        
        return MutationComment.objects.none()
    
    def perform_create(self, serializer):
        mutation_id = self.kwargs.get('mutation_id')
        mutation_request = get_object_or_404(MutationRequest, id=mutation_id)
        
        comment = serializer.save(
            mutation_request=mutation_request,
            author=self.request.user,
            ip_address=get_client_ip(self.request)
        )
        
        return comment

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated])
def request_approval_otp(request, pk):
    """Request OTP for mutation approval - sends OTP to current user's email."""
    mutation_request = get_object_or_404(MutationRequest, pk=pk)
    approval_type = request.data.get('approval_type', 'OWNER')
    if approval_type not in ['OWNER', 'NOMINEE']:
        return Response({'error': 'Invalid approval type'}, status=status.HTTP_400_BAD_REQUEST)
    # Verify user can approve
    if approval_type == 'OWNER' and mutation_request.current_owner != request.user:
        return Response({'error': 'Only the current owner can request owner approval OTP'}, status=status.HTTP_403_FORBIDDEN)
    if approval_type == 'NOMINEE':
        if not mutation_request.current_owner.nominees.filter(nominee_user=request.user, is_active=True).exists():
            return Response({'error': 'You are not a nominee for this land owner'}, status=status.HTTP_403_FORBIDDEN)
    from authentication.models import OTPVerification
    from authentication.backends import generate_otp
    from authentication.utils import send_otp_email_sync
    otp_code = generate_otp()
    OTPVerification.objects.filter(user=request.user, purpose='MUTATION_APPROVAL', is_used=False).update(is_used=True)
    OTPVerification.objects.create(
        user=request.user,
        otp_code=otp_code,
        purpose='MUTATION_APPROVAL',
        expires_at=timezone.now() + timezone.timedelta(minutes=10)
    )
    send_otp_email_sync(request.user.email, otp_code, 'MUTATION_APPROVAL')
    return Response({'message': 'OTP sent to your email'})


@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, CanApproveMutation])
def approve_mutation(request, pk):
    """Approve a mutation request. OTP required when MUTATION_APPROVAL_REQUIRE_OTP is True."""
    mutation_request = get_object_or_404(MutationRequest, pk=pk)
    approval_type = request.data.get('approval_type')  # 'OWNER' or 'NOMINEE'
    comments = request.data.get('comments', '')
    otp = request.data.get('otp', '')
    require_otp = getattr(settings, 'MUTATION_APPROVAL_REQUIRE_OTP', False)
    if require_otp and not otp:
        return Response(
            {'error': 'OTP is required for mutation approval. Request OTP first via /request-approval-otp/'},
            status=status.HTTP_400_BAD_REQUEST
        )
    if require_otp and otp:
        from authentication.models import OTPVerification
        try:
            otp_obj = OTPVerification.objects.get(
                user=request.user,
                otp_code=otp,
                purpose='MUTATION_APPROVAL',
                is_used=False
            )
            if not otp_obj.is_valid():
                return Response({'error': 'OTP expired or invalid'}, status=status.HTTP_400_BAD_REQUEST)
            otp_obj.is_used = True
            otp_obj.save()
        except OTPVerification.DoesNotExist:
            return Response({'error': 'Invalid OTP'}, status=status.HTTP_400_BAD_REQUEST)
    
    if approval_type not in ['OWNER', 'NOMINEE']:
        return Response(
            {'error': 'Invalid approval type'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Check if user can approve this type
    if approval_type == 'OWNER' and mutation_request.current_owner != request.user:
        return Response(
            {'error': 'Only the current owner can provide owner approval'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    if approval_type == 'NOMINEE':
        # Check if user is a nominee for this land owner
        if not mutation_request.current_owner.nominees.filter(
            nominee_user=request.user, is_active=True
        ).exists():
            return Response(
                {'error': 'You are not authorized to approve this mutation'},
                status=status.HTTP_403_FORBIDDEN
            )
    
    # Build approval defaults
    approval_defaults = {
        'status': 'APPROVED',
        'comments': comments,
        'approved_at': timezone.now(),
        'ip_address': get_client_ip(request),
        'user_agent': request.META.get('HTTP_USER_AGENT', '')
    }
    if require_otp and otp:
        approval_defaults['otp_verified'] = True
        approval_defaults['otp_verified_at'] = timezone.now()
    # Create or update approval
    approval, created = MutationApproval.objects.update_or_create(
        mutation_request=mutation_request,
        approval_type=approval_type,
        approver=request.user,
        defaults=approval_defaults
    )
    
    # Update mutation request status
    if approval_type == 'OWNER':
        mutation_request.owner_approval = True
        mutation_request.owner_approval_date = timezone.now()
        mutation_request.owner_approval_ip = get_client_ip(request)
    elif approval_type == 'NOMINEE':
        mutation_request.nominee_approval = True
        mutation_request.nominee_approval_date = timezone.now()
        mutation_request.nominee_approval_ip = get_client_ip(request)
        mutation_request.nominee_approver = request.user
    
    # Check if fully approved
    if mutation_request.is_fully_approved:
        mutation_request.status = 'DUAL_APPROVED'
    
    mutation_request.save()
    
    # Create history entry
    action = 'OWNER_APPROVED' if approval_type == 'OWNER' else 'NOMINEE_APPROVED'
    MutationHistory.objects.create(
        mutation_request=mutation_request,
        action=action,
        description=f"Mutation approved by {request.user.email} ({approval_type})",
        performed_by=request.user,
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        new_values={'status': mutation_request.status}
    )
    # Audit log
    try:
        audit_manager.log_action(
            user_id=request.user.id,
            user_role=request.user.role,
            action='APPROVE_MUTATION',
            resource_type='MutationRequest',
            resource_id=str(mutation_request.id),
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            details={'approval_type': approval_type}
        )
    except Exception as e:
        logger.warning(f"Audit log failed: {e}")
    # Notify requester
    try:
        from notifications.tasks import send_mutation_notification
        recipients = {mutation_request.requested_by.id}
        if mutation_request.current_owner != request.user:
            recipients.add(mutation_request.current_owner.id)
        for rid in recipients:
            send_mutation_notification.delay(
                rid,
                'Mutation Approved',
                f'Mutation request has been approved ({approval_type}).',
                'MUTATION',
                {'mutation_id': str(mutation_request.id), 'status': mutation_request.status}
            )
    except Exception as e:
        logger.warning(f"Notification failed: {e}")

    return Response({
        'message': f'Mutation approved successfully',
        'status': mutation_request.status
    })

@api_view(['POST'])
@permission_classes([permissions.IsAuthenticated, CanApproveMutation])
def reject_mutation(request, pk):
    """Reject a mutation request"""
    mutation_request = get_object_or_404(MutationRequest, pk=pk)
    rejection_reason = request.data.get('rejection_reason', '')
    
    if not rejection_reason:
        return Response(
            {'error': 'Rejection reason is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    mutation_request.status = 'REJECTED'
    mutation_request.rejection_reason = rejection_reason
    mutation_request.processed_by = request.user
    mutation_request.processed_at = timezone.now()
    mutation_request.save()

    # Audit log
    try:
        audit_manager.log_action(
            user_id=request.user.id,
            user_role=request.user.role,
            action='REJECT_MUTATION',
            resource_type='MutationRequest',
            resource_id=str(mutation_request.id),
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            details={'rejection_reason': rejection_reason[:200]}
        )
    except Exception as e:
        logger.warning(f"Audit log failed: {e}")
    # Notify requester
    try:
        from notifications.tasks import send_mutation_notification
        recipients = {mutation_request.requested_by.id}
        if mutation_request.current_owner and mutation_request.current_owner != request.user:
            recipients.add(mutation_request.current_owner.id)
        for rid in recipients:
            send_mutation_notification.delay(
                rid,
                'Mutation Rejected',
                f'Mutation request has been rejected. Reason: {rejection_reason[:100]}...',
                'MUTATION',
                {'mutation_id': str(mutation_request.id), 'status': 'REJECTED'}
            )
    except Exception as e:
        logger.warning(f"Notification failed: {e}")

    # Create history entry
    MutationHistory.objects.create(
        mutation_request=mutation_request,
        action='REJECTED',
        description=f"Mutation rejected by {request.user.email}",
        performed_by=request.user,
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        new_values={'status': 'REJECTED', 'rejection_reason': rejection_reason}
    )

    return Response({
        'message': 'Mutation rejected successfully',
        'status': 'REJECTED'
    })

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def mutation_history(request, mutation_id):
    """Get mutation history"""
    mutation_request = get_object_or_404(MutationRequest, id=mutation_id)
    
    # Check permissions
    user = request.user
    if user.role not in ['ADMIN', 'GOVT_OFFICIAL']:
        if user.role == 'LAND_OWNER':
            if mutation_request.current_owner != user and mutation_request.requested_by != user:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )
        elif user.role == 'NOMINEE':
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            if mutation_request.current_owner.id not in owner_ids:
                return Response(
                    {'error': 'Permission denied'},
                    status=status.HTTP_403_FORBIDDEN
                )
    
    history = MutationHistory.objects.filter(mutation_request=mutation_request).order_by('-timestamp')
    serializer = MutationHistorySerializer(history, many=True)
    return Response(serializer.data)
