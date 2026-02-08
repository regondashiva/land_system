from rest_framework import serializers
# from django.contrib.gis.geos import Point
from django.utils import timezone
from authentication.models import User
from authentication.serializers import UserProfileSerializer
from .models import LandRecord, LandDocument, OwnershipHistory, LandTax, LandDispute

class LandRecordSerializer(serializers.ModelSerializer):
    owner_details = serializers.SerializerMethodField()
    land_type_display = serializers.CharField(source='get_land_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    documents_count = serializers.SerializerMethodField()
    
    class Meta:
        model = LandRecord
        fields = [
            'id', 'survey_number', 'title_deed_number', 'land_type', 'land_type_display',
            'area_sq_meters', 'location_description', 'coordinates', 'boundary_coordinates',
            'current_owner', 'owner_details', 'ownership_percentage', 'status', 'status_display',
            'is_verified', 'verified_by', 'verified_at', 'market_value', 'last_valued_at',
            'created_at', 'updated_at', 'created_by', 'documents_count'
        ]
        read_only_fields = [
            'id', 'is_verified', 'verified_by', 'verified_at', 'created_at', 'updated_at'
        ]
    
    def get_owner_details(self, obj):
        return {
            'id': obj.current_owner.id,
            'email': obj.current_owner.email,
            'full_name': obj.current_owner.get_full_name(),
            'phone_number': obj.current_owner.phone_number
        }
    
    def get_documents_count(self, obj):
        return obj.documents.count()
    
    def validate_survey_number(self, value):
        if LandRecord.objects.filter(survey_number=value).exists():
            raise serializers.ValidationError("Survey number already exists.")
        return value
    
    def validate_title_deed_number(self, value):
        if LandRecord.objects.filter(title_deed_number=value).exists():
            raise serializers.ValidationError("Title deed number already exists.")
        return value
    
    def validate_coordinates(self, value):
        # if value and not isinstance(value, Point):
        #     raise serializers.ValidationError("Invalid coordinates format.")
        return value

class LandDocumentSerializer(serializers.ModelSerializer):
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    uploaded_by_details = serializers.SerializerMethodField()
    verified_by_details = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()
    
    class Meta:
        model = LandDocument
        fields = [
            'id', 'land_record', 'document_type', 'document_type_display', 'title',
            'description', 'document_file', 'file_hash', 'file_size', 'is_verified',
            'verified_by', 'verified_by_details', 'verified_at', 'uploaded_by',
            'uploaded_by_details', 'uploaded_at'
        ]
        read_only_fields = [
            'id', 'file_hash', 'is_verified', 'verified_by', 'verified_at', 'uploaded_at'
        ]
    
    def get_uploaded_by_details(self, obj):
        if obj.uploaded_by:
            return {
                'id': obj.uploaded_by.id,
                'email': obj.uploaded_by.email,
                'full_name': obj.uploaded_by.get_full_name()
            }
        return None
    
    def get_verified_by_details(self, obj):
        if obj.verified_by:
            return {
                'id': obj.verified_by.id,
                'email': obj.verified_by.email,
                'full_name': obj.verified_by.get_full_name()
            }
        return None
    
    def get_file_size(self, obj):
        if obj.document_file:
            return obj.document_file.size
        return None
    
    def validate_document_file(self, value):
        # File size validation (10MB max)
        max_size = 10 * 1024 * 1024
        if value.size > max_size:
            raise serializers.ValidationError("File size cannot exceed 10MB.")
        
        # File type validation
        allowed_types = ['application/pdf', 'image/jpeg', 'image/jpg', 'image/png', 'image/tiff']
        if value.content_type not in allowed_types:
            raise serializers.ValidationError("Only PDF, JPG, PNG, and TIFF files are allowed.")
        
        return value

class OwnershipHistorySerializer(serializers.ModelSerializer):
    transfer_type_display = serializers.CharField(source='get_transfer_type_display', read_only=True)
    previous_owner_details = serializers.SerializerMethodField()
    new_owner_details = serializers.SerializerMethodField()
    supporting_document_details = serializers.SerializerMethodField()
    registered_by_details = serializers.SerializerMethodField()
    
    class Meta:
        model = OwnershipHistory
        fields = [
            'id', 'land_record', 'previous_owner', 'previous_owner_details',
            'new_owner', 'new_owner_details', 'transfer_type', 'transfer_type_display',
            'transfer_date', 'ownership_percentage', 'supporting_document',
            'supporting_document_details', 'registration_number', 'registration_date',
            'registered_by', 'registered_by_details', 'created_at', 'created_by'
        ]
        read_only_fields = ['id', 'created_at', 'created_by']
    
    def get_previous_owner_details(self, obj):
        if obj.previous_owner:
            return {
                'id': obj.previous_owner.id,
                'email': obj.previous_owner.email,
                'full_name': obj.previous_owner.get_full_name()
            }
        return None
    
    def get_new_owner_details(self, obj):
        return {
            'id': obj.new_owner.id,
            'email': obj.new_owner.email,
            'full_name': obj.new_owner.get_full_name()
        }
    
    def get_supporting_document_details(self, obj):
        if obj.supporting_document:
            return {
                'id': obj.supporting_document.id,
                'title': obj.supporting_document.title,
                'document_type': obj.supporting_document.document_type
            }
        return None
    
    def get_registered_by_details(self, obj):
        if obj.registered_by:
            return {
                'id': obj.registered_by.id,
                'email': obj.registered_by.email,
                'full_name': obj.registered_by.get_full_name()
            }
        return None

class LandTaxSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    balance_due = serializers.ReadOnlyField()
    is_overdue = serializers.ReadOnlyField()
    land_record_details = serializers.SerializerMethodField()
    created_by_details = serializers.SerializerMethodField()
    
    class Meta:
        model = LandTax
        fields = [
            'id', 'land_record', 'land_record_details', 'tax_year', 'tax_amount',
            'paid_amount', 'balance_due', 'status', 'status_display', 'payment_date',
            'payment_method', 'transaction_id', 'due_date', 'last_reminder_sent',
            'is_overdue', 'created_at', 'updated_at', 'created_by', 'created_by_details'
        ]
        read_only_fields = [
            'id', 'balance_due', 'is_overdue', 'created_at', 'updated_at'
        ]
    
    def get_land_record_details(self, obj):
        return {
            'id': obj.land_record.id,
            'survey_number': obj.land_record.survey_number,
            'location_description': obj.land_record.location_description,
            'area_sq_meters': obj.land_record.area_sq_meters
        }
    
    def get_created_by_details(self, obj):
        if obj.created_by:
            return {
                'id': obj.created_by.id,
                'email': obj.created_by.email,
                'full_name': obj.created_by.get_full_name()
            }
        return None
    
    def validate_tax_year(self, value):
        current_year = timezone.now().year
        if value < 1900 or value > current_year + 1:
            raise serializers.ValidationError(f"Tax year must be between 1900 and {current_year + 1}.")
        return value

class LandDisputeSerializer(serializers.ModelSerializer):
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    complainant_details = serializers.SerializerMethodField()
    respondent_details = serializers.SerializerMethodField()
    land_record_details = serializers.SerializerMethodField()
    resolved_by_details = serializers.SerializerMethodField()
    evidence_documents_details = serializers.SerializerMethodField()
    
    class Meta:
        model = LandDispute
        fields = [
            'id', 'land_record', 'land_record_details', 'complainant', 'complainant_details',
            'respondent', 'respondent_details', 'dispute_type', 'description', 'status',
            'status_display', 'resolution', 'resolved_by', 'resolved_by_details', 'resolved_at',
            'evidence_documents', 'evidence_documents_details', 'filed_at', 'last_updated'
        ]
        read_only_fields = ['id', 'filed_at', 'last_updated']
    
    def get_complainant_details(self, obj):
        return {
            'id': obj.complainant.id,
            'email': obj.complainant.email,
            'full_name': obj.complainant.get_full_name()
        }
    
    def get_respondent_details(self, obj):
        if obj.respondent:
            return {
                'id': obj.respondent.id,
                'email': obj.respondent.email,
                'full_name': obj.respondent.get_full_name()
            }
        return None
    
    def get_land_record_details(self, obj):
        return {
            'id': obj.land_record.id,
            'survey_number': obj.land_record.survey_number,
            'location_description': obj.land_record.location_description,
            'current_owner': obj.land_record.current_owner.get_full_name()
        }
    
    def get_resolved_by_details(self, obj):
        if obj.resolved_by:
            return {
                'id': obj.resolved_by.id,
                'email': obj.resolved_by.email,
                'full_name': obj.resolved_by.get_full_name()
            }
        return None
    
    def get_evidence_documents_details(self, obj):
        documents = obj.evidence_documents.all()
        return [
            {
                'id': doc.id,
                'title': doc.title,
                'document_type': doc.document_type,
                'uploaded_at': doc.uploaded_at
            }
            for doc in documents
        ]

class LandRecordSummarySerializer(serializers.ModelSerializer):
    """Lightweight serializer for list views"""
    owner_name = serializers.ReadOnlyField()
    land_type_display = serializers.CharField(source='get_land_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    class Meta:
        model = LandRecord
        fields = [
            'id', 'survey_number', 'title_deed_number', 'land_type', 'land_type_display',
            'area_sq_meters', 'location_description', 'owner_name', 'status',
            'status_display', 'is_verified', 'market_value', 'created_at'
        ]

class LandDocumentListSerializer(serializers.ModelSerializer):
    """Lightweight serializer for document lists"""
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    file_size = serializers.SerializerMethodField()
    
    class Meta:
        model = LandDocument
        fields = [
            'id', 'document_type', 'document_type_display', 'title', 'file_size',
            'is_verified', 'uploaded_at'
        ]
    
    def get_file_size(self, obj):
        if obj.document_file:
            return obj.document_file.size
        return None
