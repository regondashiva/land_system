from rest_framework import status, permissions, generics, filters
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
# from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count
from django.utils import timezone
from django.shortcuts import get_object_or_404
# from django.contrib.gis.geos import Point
# from django.contrib.gis.measure import Distance
# from django.contrib.gis.db.models.functions import Distance as GISDistance
import hashlib
import logging

from authentication.models import User
from authentication.permissions import IsLandOwnerOrAdmin, IsGovtOfficialOrAdmin
from audit_logs.models import audit_manager
from .models import LandRecord, LandDocument, OwnershipHistory, LandTax, LandDispute
from .serializers import (
    LandRecordSerializer, LandDocumentSerializer, OwnershipHistorySerializer,
    LandTaxSerializer, LandDisputeSerializer, LandRecordSummarySerializer,
    LandDocumentListSerializer
)

logger = logging.getLogger('land_records')

def get_client_ip(request):
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip

def log_audit_action(request, user, action, resource_type, resource_id, details=None, status='SUCCESS'):
    """Log audit action to MongoDB or file fallback."""
    try:
        audit_manager.log_action(
            user_id=user.id,
            user_role=user.role,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=get_client_ip(request),
            user_agent=request.META.get('HTTP_USER_AGENT', ''),
            details=details,
            status=status
        )
    except Exception as e:
        logger.warning(f"Audit log failed: {e}")

class LandRecordPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class LandRecordListCreateView(generics.ListCreateAPIView):
    serializer_class = LandRecordSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = LandRecordPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]  # Removed DjangoFilterBackend
    filterset_fields = ['land_type', 'status', 'current_owner', 'is_verified']  # Commented out for now
    # filterset_fields = ['land_type', 'status', 'current_owner', 'is_verified']
    search_fields = ['survey_number', 'title_deed_number', 'location_description']
    ordering_fields = ['created_at', 'survey_number', 'area_sq_meters']
    ordering = ['-created_at']
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role == 'ADMIN':
            return LandRecord.objects.all()
        elif user.role == 'GOVT_OFFICIAL':
            return LandRecord.objects.all()
        elif user.role == 'LAND_OWNER':
            return LandRecord.objects.filter(current_owner=user)
        else:
            # Nominees can see records of their assigned land owners
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            return LandRecord.objects.filter(current_owner__in=owner_ids)
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return LandRecordSummarySerializer
        return LandRecordSerializer
    
    def perform_create(self, serializer):
        land_record = serializer.save(
            created_by=self.request.user,
            current_owner=self.request.user
        )
        
        log_audit_action(
            self.request,
            self.request.user,
            'CREATE_LAND_RECORD',
            'LandRecord',
            land_record.id,
            {'survey_number': land_record.survey_number}
        )

class LandRecordDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = LandRecordSerializer
    permission_classes = [permissions.IsAuthenticated, IsLandOwnerOrAdmin]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role in ['ADMIN', 'GOVT_OFFICIAL']:
            return LandRecord.objects.all()
        elif user.role == 'LAND_OWNER':
            return LandRecord.objects.filter(current_owner=user)
        else:
            # Nominees can see records of their assigned land owners
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            return LandRecord.objects.filter(current_owner__in=owner_ids)
    
    def perform_update(self, serializer):
        old_values = {
            'status': self.get_object().status,
            'market_value': str(self.get_object().market_value) if self.get_object().market_value else None
        }
        
        land_record = serializer.save()
        
        new_values = {
            'status': land_record.status,
            'market_value': str(land_record.market_value) if land_record.market_value else None
        }
        
        log_audit_action(
            self.request,
            self.request.user,
            'UPDATE_LAND_RECORD',
            'LandRecord',
            land_record.id,
            {'old_values': old_values, 'new_values': new_values}
        )

class LandDocumentListCreateView(generics.ListCreateAPIView):
    serializer_class = LandDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = LandRecordPagination
    filter_backends = [filters.SearchFilter]  # Removed DjangoFilterBackend
    # filterset_fields = ['land_record', 'document_type', 'is_verified']  # Commented out for now
    search_fields = ['title', 'description']
    
    def get_queryset(self):
        user = self.request.user
        land_record_id = self.kwargs.get('land_record_id')
        
        # Get land record and check permissions
        try:
            land_record = LandRecord.objects.get(id=land_record_id)
        except LandRecord.DoesNotExist:
            return LandDocument.objects.none()
        
        # Check if user has access to this land record
        if user.role in ['ADMIN', 'GOVT_OFFICIAL']:
            return LandDocument.objects.filter(land_record=land_record)
        elif user.role == 'LAND_OWNER' and land_record.current_owner == user:
            return LandDocument.objects.filter(land_record=land_record)
        elif user.role == 'NOMINEE':
            # Check if user is nominee for this land owner
            if land_record.current_owner.nominees.filter(nominee_user=user, is_active=True).exists():
                return LandDocument.objects.filter(land_record=land_record)
        
        return LandDocument.objects.none()
    
    def get_serializer_class(self):
        if self.request.method == 'GET':
            return LandDocumentListSerializer
        return LandDocumentSerializer
    
    def perform_create(self, serializer):
        land_record_id = self.kwargs.get('land_record_id')
        land_record = get_object_or_404(LandRecord, id=land_record_id)
        
        # Generate file hash
        document_file = serializer.validated_data['document_file']
        file_hash = hashlib.sha256(document_file.read()).hexdigest()
        document_file.seek(0)  # Reset file pointer
        
        document = serializer.save(
            land_record=land_record,
            file_hash=file_hash,
            uploaded_by=self.request.user
        )
        
        log_audit_action(
            self.request,
            self.request.user,
            'UPLOAD_DOCUMENT',
            'LandDocument',
            document.id,
            {
                'document_type': document.document_type,
                'title': document.title,
                'file_hash': file_hash
            }
        )

class LandDocumentDetailView(generics.RetrieveUpdateAPIView):
    serializer_class = LandDocumentSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        user = self.request.user
        
        if user.role in ['ADMIN', 'GOVT_OFFICIAL']:
            return LandDocument.objects.all()
        elif user.role == 'LAND_OWNER':
            return LandDocument.objects.filter(land_record__current_owner=user)
        elif user.role == 'NOMINEE':
            # Nominees can see documents of their assigned land owners
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            return LandDocument.objects.filter(land_record__current_owner__in=owner_ids)
        
        return LandDocument.objects.none()
    
    def perform_update(self, serializer):
        document = serializer.save()
        
        if document.is_verified and not document.verified_by:
            document.verified_by = self.request.user
            document.verified_at = timezone.now()
            document.save()
            
            log_audit_action(
                self.request,
                self.request.user,
                'VERIFY_DOCUMENT',
                'LandDocument',
                document.id,
                {'document_type': document.document_type}
            )

@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def land_record_statistics(request):
    """Get land record statistics"""
    try:
        from mutations.models import MutationRequest
        # Allow public access to basic statistics
        total_records = LandRecord.objects.count()
        verified_records = LandRecord.objects.filter(is_verified=True).count()
        disputed_records = LandRecord.objects.filter(status='DISPUTED').count()
        pending_mutations = MutationRequest.objects.filter(status='PENDING').count()
        
        return Response({
            'total_records': total_records,
            'verified_records': verified_records,
            'disputed_records': disputed_records,
            'pending_mutations': pending_mutations,
            'last_updated': timezone.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Error in statistics: {str(e)}")
        return Response({
            'total_records': 0,
            'verified_records': 0,
            'disputed_records': 0,
            'pending_mutations': 0,
            'error': 'Unable to load statistics'
        }, status=500)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def search_land_records(request):
    """Search land records with advanced filtering"""
    try:
        query = request.GET.get('q', '')
        land_type = request.GET.get('land_type', '')
        status = request.GET.get('status', '')
        min_area = request.GET.get('min_area', '')
        max_area = request.GET.get('max_area', '')
        
        queryset = LandRecord.objects.all()
        
        # Apply role-based filtering
        user = request.user
        if user.role == 'LAND_OWNER':
            queryset = queryset.filter(current_owner=user)
        elif user.role == 'NOMINEE':
            owner_ids = user.nominations.filter(is_active=True).values_list('land_owner_id', flat=True)
            queryset = queryset.filter(current_owner__in=owner_ids)
        
        # Apply search filters
        if query:
            queryset = queryset.filter(
                Q(survey_number__icontains=query) |
                Q(title_deed_number__icontains=query) |
                Q(location_description__icontains=query)
            )
        
        if land_type:
            queryset = queryset.filter(land_type=land_type)
        
        if status:
            queryset = queryset.filter(status=status)
        
        if min_area:
            queryset = queryset.filter(area_sq_meters__gte=float(min_area))
        
        if max_area:
            queryset = queryset.filter(area_sq_meters__lte=float(max_area))
        
        # Serialize and return results
        serializer = LandRecordSummarySerializer(queryset, many=True)
        return Response(serializer.data)
        
    except Exception as e:
        logger.error(f"Error in search: {str(e)}")
        return Response({'error': 'Search failed'}, status=500)

@api_view(['GET'])
@permission_classes([permissions.IsAuthenticated])
def verify_land_record(request, pk):
    """Verify a land record"""
    try:
        land_record = get_object_or_404(LandRecord, pk=pk)
        
        if request.user.role not in ['GOVT_OFFICIAL', 'ADMIN']:
            return Response({'error': 'Permission denied'}, status=403)
        
        land_record.is_verified = True
        land_record.verified_by = request.user
        land_record.verified_at = timezone.now()
        land_record.save()
        
        return Response({'message': 'Land record verified successfully'})
        
    except Exception as e:
        logger.error(f"Error in verification: {str(e)}")
        return Response({'error': 'Verification failed'}, status=500)
