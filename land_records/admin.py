from django.contrib import admin
from .models import LandRecord, LandDocument, OwnershipHistory, LandTax, LandDispute

@admin.register(LandRecord)
class LandRecordAdmin(admin.ModelAdmin):
    list_display = ['survey_number', 'title_deed_number', 'land_type', 'current_owner', 'area_sq_meters', 'status', 'is_verified', 'created_at']
    list_filter = ['land_type', 'status', 'is_verified', 'created_at']
    search_fields = ['survey_number', 'title_deed_number', 'location_description', 'current_owner__email']
    readonly_fields = ['id', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('survey_number', 'title_deed_number', 'land_type', 'area_sq_meters', 'location_description')
        }),
        ('GIS Data', {
            'fields': ('coordinates', 'boundary_coordinates'),
            'classes': ('collapse',)
        }),
        ('Ownership', {
            'fields': ('current_owner', 'ownership_percentage')
        }),
        ('Status & Verification', {
            'fields': ('status', 'is_verified', 'verified_by', 'verified_at')
        }),
        ('Valuation', {
            'fields': ('market_value', 'last_valued_at')
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('current_owner', 'created_by', 'verified_by')

@admin.register(LandDocument)
class LandDocumentAdmin(admin.ModelAdmin):
    list_display = ['title', 'document_type', 'land_record', 'is_verified', 'uploaded_by', 'uploaded_at']
    list_filter = ['document_type', 'is_verified', 'uploaded_at']
    search_fields = ['title', 'description', 'land_record__survey_number', 'uploaded_by__email']
    readonly_fields = ['id', 'file_hash', 'uploaded_at']
    
    fieldsets = (
        ('Document Information', {
            'fields': ('land_record', 'document_type', 'title', 'description')
        }),
        ('File', {
            'fields': ('document_file', 'file_hash')
        }),
        ('Verification', {
            'fields': ('is_verified', 'verified_by', 'verified_at', 'verification_notes')
        }),
        ('Metadata', {
            'fields': ('id', 'uploaded_by', 'uploaded_at'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('land_record', 'uploaded_by', 'verified_by')

@admin.register(OwnershipHistory)
class OwnershipHistoryAdmin(admin.ModelAdmin):
    list_display = ['land_record', 'previous_owner', 'new_owner', 'transfer_type', 'transfer_date', 'ownership_percentage']
    list_filter = ['transfer_type', 'transfer_date']
    search_fields = ['land_record__survey_number', 'previous_owner__email', 'new_owner__email', 'registration_number']
    readonly_fields = ['id', 'created_at']
    
    fieldsets = (
        ('Transfer Information', {
            'fields': ('land_record', 'previous_owner', 'new_owner', 'transfer_type', 'transfer_date', 'ownership_percentage')
        }),
        ('Supporting Documents', {
            'fields': ('supporting_document',)
        }),
        ('Registration Details', {
            'fields': ('registration_number', 'registration_date', 'registered_by')
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'created_by'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('land_record', 'previous_owner', 'new_owner', 'registered_by')

@admin.register(LandTax)
class LandTaxAdmin(admin.ModelAdmin):
    list_display = ['land_record', 'tax_year', 'tax_amount', 'paid_amount', 'balance_due', 'status', 'due_date']
    list_filter = ['status', 'tax_year', 'due_date']
    search_fields = ['land_record__survey_number', 'transaction_id']
    readonly_fields = ['id', 'created_at', 'updated_at', 'balance_due']
    
    fieldsets = (
        ('Tax Information', {
            'fields': ('land_record', 'tax_year', 'tax_amount', 'paid_amount', 'status')
        }),
        ('Payment Details', {
            'fields': ('payment_date', 'payment_method', 'transaction_id')
        }),
        ('Due Dates', {
            'fields': ('due_date', 'last_reminder_sent')
        }),
        ('Metadata', {
            'fields': ('id', 'created_at', 'updated_at', 'created_by'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('land_record', 'created_by')

@admin.register(LandDispute)
class LandDisputeAdmin(admin.ModelAdmin):
    list_display = ['land_record', 'complainant', 'respondent', 'dispute_type', 'status', 'filed_at']
    list_filter = ['status', 'dispute_type', 'filed_at']
    search_fields = ['land_record__survey_number', 'complainant__email', 'respondent__email', 'dispute_type']
    readonly_fields = ['id', 'filed_at', 'last_updated']
    
    fieldsets = (
        ('Dispute Information', {
            'fields': ('land_record', 'complainant', 'respondent', 'dispute_type', 'description', 'status')
        }),
        ('Resolution', {
            'fields': ('resolution', 'resolved_by', 'resolved_at'),
            'classes': ('collapse',)
        }),
        ('Evidence', {
            'fields': ('evidence_documents',)
        }),
        ('Metadata', {
            'fields': ('id', 'filed_at', 'last_updated'),
            'classes': ('collapse',)
        })
    )
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('land_record', 'complainant', 'respondent', 'resolved_by')
