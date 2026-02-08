from django.contrib import admin
from .models import MutationRequest, MutationDocument, MutationApproval, MutationHistory, MutationComment

@admin.register(MutationRequest)
class MutationRequestAdmin(admin.ModelAdmin):
    list_display = ['id', 'land_record', 'mutation_type', 'status', 'current_owner', 'requested_by', 'created_at']
    list_filter = ['mutation_type', 'status', 'created_at']
    search_fields = ['land_record__survey_number', 'description', 'current_owner__email', 'requested_by__email']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('land_record', 'mutation_type', 'description', 'status')
        }),
        ('Request Details', {
            'fields': ('requested_by', 'current_owner', 'new_owner', 'new_owner_details')
        }),
        ('Supporting Documents', {
            'fields': ('supporting_documents', 'evidence_description')
        }),
        ('Approval Tracking', {
            'fields': ('owner_approval', 'owner_approval_date', 'owner_approval_ip',
                      'nominee_approval', 'nominee_approval_date', 'nominee_approval_ip', 'nominee_approver')
        }),
        ('Government Verification', {
            'fields': ('govt_verified', 'govt_verified_by', 'govt_verified_at', 'govt_remarks')
        }),
        ('Processing', {
            'fields': ('processed_by', 'processed_at', 'rejection_reason')
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'land_record', 'current_owner', 'requested_by', 'new_owner', 'nominee_approver'
        )

@admin.register(MutationDocument)
class MutationDocumentAdmin(admin.ModelAdmin):
    list_display = ['id', 'mutation_request', 'document_type', 'title', 'is_verified', 'uploaded_by', 'uploaded_at']
    list_filter = ['document_type', 'is_verified', 'uploaded_at']
    search_fields = ['mutation_request__id', 'title', 'description', 'uploaded_by__email']
    readonly_fields = ['id', 'file_hash', 'uploaded_at']
    
    fieldsets = (
        ('Document Information', {
            'fields': ('mutation_request', 'document_type', 'title', 'description')
        }),
        ('File', {
            'fields': ('document_file', 'file_hash')
        }),
        ('Verification', {
            'fields': ('is_verified', 'verified_by', 'verified_at', 'verification_notes')
        }),
        ('AI Analysis', {
            'fields': ('ai_analysis', 'fraud_score', 'is_suspicious'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('id', 'uploaded_by', 'uploaded_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related(
            'mutation_request', 'uploaded_by', 'verified_by'
        )

@admin.register(MutationApproval)
class MutationApprovalAdmin(admin.ModelAdmin):
    list_display = ['id', 'mutation_request', 'approval_type', 'approver', 'status', 'approved_at']
    list_filter = ['approval_type', 'status', 'approved_at']
    search_fields = ['mutation_request__id', 'approver__email', 'comments']
    readonly_fields = ['id', 'approved_at', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Approval Information', {
            'fields': ('mutation_request', 'approval_type', 'approver', 'status')
        }),
        ('Approval Details', {
            'fields': ('comments', 'approved_at', 'ip_address', 'user_agent')
        }),
        ('OTP Verification', {
            'fields': ('otp_verified', 'otp_verified_at'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('mutation_request', 'approver')

@admin.register(MutationHistory)
class MutationHistoryAdmin(admin.ModelAdmin):
    list_display = ['id', 'mutation_request', 'action', 'performed_by', 'timestamp']
    list_filter = ['action', 'timestamp']
    search_fields = ['mutation_request__id', 'performed_by__email', 'description']
    readonly_fields = ['id', 'timestamp']
    
    fieldsets = (
        ('History Information', {
            'fields': ('mutation_request', 'action', 'description', 'performed_by')
        }),
        ('Action Details', {
            'fields': ('ip_address', 'user_agent')
        }),
        ('Data Changes', {
            'fields': ('old_values', 'new_values'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('id', 'timestamp'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('mutation_request', 'performed_by')

@admin.register(MutationComment)
class MutationCommentAdmin(admin.ModelAdmin):
    list_display = ['id', 'mutation_request', 'author', 'is_public', 'created_at']
    list_filter = ['is_public', 'is_internal', 'created_at']
    search_fields = ['mutation_request__id', 'author__email', 'comment']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Comment Information', {
            'fields': ('mutation_request', 'author', 'comment')
        }),
        ('Visibility', {
            'fields': ('is_public', 'is_internal')
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at', 'ip_address'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('mutation_request', 'author')
