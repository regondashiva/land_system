from rest_framework import serializers
from authentication.models import User
from authentication.serializers import UserProfileSerializer
from .models import MutationRequest, MutationDocument, MutationApproval, MutationHistory, MutationComment

class MutationRequestSerializer(serializers.ModelSerializer):
    mutation_type_display = serializers.CharField(source='get_mutation_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    requested_by_details = serializers.SerializerMethodField()
    current_owner_details = serializers.SerializerMethodField()
    new_owner_details = serializers.SerializerMethodField()
    land_record_details = serializers.SerializerMethodField()
    
    class Meta:
        model = MutationRequest
        fields = [
            'id', 'land_record', 'land_record_details', 'mutation_type', 'mutation_type_display',
            'description', 'status', 'status_display', 'requested_by', 'requested_by_details',
            'current_owner', 'current_owner_details', 'new_owner', 'new_owner_details',
            'new_owner_details', 'supporting_documents', 'evidence_description',
            'owner_approval', 'owner_approval_date', 'nominee_approval', 'nominee_approval_date',
            'govt_verified', 'govt_verified_by', 'govt_verified_at', 'govt_remarks',
            'processed_by', 'processed_at', 'rejection_reason', 'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'owner_approval', 'owner_approval_date', 'nominee_approval', 
            'nominee_approval_date', 'govt_verified', 'govt_verified_by', 
            'govt_verified_at', 'processed_by', 'processed_at', 'created_at', 'updated_at'
        ]
    
    def get_requested_by_details(self, obj):
        return {
            'id': obj.requested_by.id,
            'email': obj.requested_by.email,
            'full_name': obj.requested_by.get_full_name()
        }
    
    def get_current_owner_details(self, obj):
        return {
            'id': obj.current_owner.id,
            'email': obj.current_owner.email,
            'full_name': obj.current_owner.get_full_name()
        }
    
    def get_new_owner_details(self, obj):
        if obj.new_owner:
            return {
                'id': obj.new_owner.id,
                'email': obj.new_owner.email,
                'full_name': obj.new_owner.get_full_name()
            }
        return obj.new_owner_details
    
    def get_land_record_details(self, obj):
        return {
            'id': obj.land_record.id,
            'survey_number': obj.land_record.survey_number,
            'location_description': obj.land_record.location_description
        }

class MutationDocumentSerializer(serializers.ModelSerializer):
    document_type_display = serializers.CharField(source='get_document_type_display', read_only=True)
    uploaded_by_details = serializers.SerializerMethodField()
    verified_by_details = serializers.SerializerMethodField()
    file_size = serializers.SerializerMethodField()
    
    class Meta:
        model = MutationDocument
        fields = [
            'id', 'mutation_request', 'document_type', 'document_type_display', 'title',
            'description', 'document_file', 'file_hash', 'file_size', 'is_verified',
            'verified_by', 'verified_by_details', 'verified_at', 'verification_notes',
            'ai_analysis', 'fraud_score', 'is_suspicious', 'uploaded_by',
            'uploaded_by_details', 'uploaded_at'
        ]
        read_only_fields = [
            'id', 'file_hash', 'is_verified', 'verified_by', 'verified_at', 
            'ai_analysis', 'fraud_score', 'is_suspicious', 'uploaded_at'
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

class MutationApprovalSerializer(serializers.ModelSerializer):
    approval_type_display = serializers.CharField(source='get_approval_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    approver_details = serializers.SerializerMethodField()
    
    class Meta:
        model = MutationApproval
        fields = [
            'id', 'mutation_request', 'approval_type', 'approval_type_display',
            'approver', 'approver_details', 'status', 'status_display',
            'comments', 'approved_at', 'ip_address', 'user_agent',
            'otp_verified', 'otp_verified_at', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'approved_at', 'otp_verified_at', 'created_at', 'updated_at']
    
    def get_approver_details(self, obj):
        return {
            'id': obj.approver.id,
            'email': obj.approver.email,
            'full_name': obj.approver.get_full_name()
        }

class MutationHistorySerializer(serializers.ModelSerializer):
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    performed_by_details = serializers.SerializerMethodField()
    
    class Meta:
        model = MutationHistory
        fields = [
            'id', 'mutation_request', 'action', 'action_display', 'description',
            'performed_by', 'performed_by_details', 'ip_address', 'user_agent',
            'old_values', 'new_values', 'timestamp'
        ]
        read_only_fields = ['id', 'timestamp']
    
    def get_performed_by_details(self, obj):
        return {
            'id': obj.performed_by.id,
            'email': obj.performed_by.email,
            'full_name': obj.performed_by.get_full_name()
        }

class MutationCommentSerializer(serializers.ModelSerializer):
    author_details = serializers.SerializerMethodField()
    
    class Meta:
        model = MutationComment
        fields = [
            'id', 'mutation_request', 'author', 'author_details', 'comment',
            'is_public', 'is_internal', 'created_at', 'updated_at', 'ip_address'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_author_details(self, obj):
        return {
            'id': obj.author.id,
            'email': obj.author.email,
            'full_name': obj.author.get_full_name()
        }
