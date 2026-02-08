from django.db import models
from django.utils import timezone
from authentication.models import User
from land_records.models import LandRecord
import uuid

class MutationRequest(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('OWNER_APPROVED', 'Owner Approved'),
        ('NOMINEE_APPROVED', 'Nominee Approved'),
        ('DUAL_APPROVED', 'Dual Approved'),
        ('REJECTED', 'Rejected'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
    ]
    
    MUTATION_TYPE_CHOICES = [
        ('OWNERSHIP_TRANSFER', 'Ownership Transfer'),
        ('TITLE_CORRECTION', 'Title Correction'),
        ('BOUNDARY_CHANGE', 'Boundary Change'),
        ('LAND_USE_CHANGE', 'Land Use Change'),
        ('NAME_CORRECTION', 'Name Correction'),
        ('OTHER', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    land_record = models.ForeignKey(LandRecord, on_delete=models.CASCADE, related_name='mutation_requests')
    mutation_type = models.CharField(max_length=25, choices=MUTATION_TYPE_CHOICES)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PENDING')
    
    # Request details
    requested_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='initiated_mutations')
    current_owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name='owner_mutations')
    
    # New owner details (for ownership transfer)
    new_owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name='incoming_mutations', null=True, blank=True)
    new_owner_details = models.JSONField(null=True, blank=True)  # Store temporary details if user not yet created
    
    # Supporting documents
    supporting_documents = models.JSONField(default=list)  # List of document IDs
    evidence_description = models.TextField(blank=True)
    
    # Approval tracking
    owner_approval = models.BooleanField(null=True, blank=True)
    owner_approval_date = models.DateTimeField(null=True, blank=True)
    owner_approval_ip = models.GenericIPAddressField(null=True, blank=True)
    
    nominee_approval = models.BooleanField(null=True, blank=True)
    nominee_approval_date = models.DateTimeField(null=True, blank=True)
    nominee_approval_ip = models.GenericIPAddressField(null=True, blank=True)
    nominee_approver = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='approved_mutations')
    
    # Government official verification
    govt_verified = models.BooleanField(default=False)
    govt_verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='govt_verified_mutations')
    govt_verified_at = models.DateTimeField(null=True, blank=True)
    govt_remarks = models.TextField(blank=True)
    
    # Processing details
    processed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_mutations')
    processed_at = models.DateTimeField(null=True, blank=True)
    rejection_reason = models.TextField(blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'mutation_requests'
        indexes = [
            models.Index(fields=['land_record', 'status']),
            models.Index(fields=['requested_by', 'status']),
            models.Index(fields=['current_owner', 'status']),
            models.Index(fields=['new_owner', 'status']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Mutation {self.id} - {self.land_record.survey_number} ({self.status})"
    
    @property
    def requires_dual_approval(self):
        return self.mutation_type in ['OWNERSHIP_TRANSFER', 'BOUNDARY_CHANGE']
    
    @property
    def is_fully_approved(self):
        if not self.requires_dual_approval:
            return self.owner_approval is True
        
        return self.owner_approval is True and self.nominee_approval is True
    
    @property
    def can_be_processed(self):
        return self.status == 'DUAL_APPROVED' and self.govt_verified

class MutationDocument(models.Model):
    DOCUMENT_TYPE_CHOICES = [
        ('APPLICATION_FORM', 'Application Form'),
        ('IDENTITY_PROOF', 'Identity Proof'),
        ('ADDRESS_PROOF', 'Address Proof'),
        ('TITLE_DEED', 'Title Deed'),
        ('SALE_AGREEMENT', 'Sale Agreement'),
        ('NOC', 'No Objection Certificate'),
        ('TAX_RECEIPT', 'Tax Receipt'),
        ('COURT_ORDER', 'Court Order'),
        ('OTHER', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mutation_request = models.ForeignKey(MutationRequest, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # File storage
    document_file = models.FileField(upload_to='mutation_documents/')
    file_hash = models.CharField(max_length=64)  # SHA-256 hash
    
    # Verification
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_mutation_documents')
    verified_at = models.DateTimeField(null=True, blank=True)
    verification_notes = models.TextField(blank=True)
    
    # AI Analysis Results
    ai_analysis = models.JSONField(null=True, blank=True)
    fraud_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    is_suspicious = models.BooleanField(default=False)
    
    # Metadata
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='uploaded_mutation_documents')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'mutation_documents'
        unique_together = ['mutation_request', 'document_type', 'title']
        indexes = [
            models.Index(fields=['mutation_request', 'document_type']),
            models.Index(fields=['file_hash']),
            models.Index(fields=['is_suspicious']),
        ]
    
    def __str__(self):
        return f"{self.document_type} - {self.mutation_request.id}"

class MutationApproval(models.Model):
    APPROVAL_TYPE_CHOICES = [
        ('OWNER', 'Owner Approval'),
        ('NOMINEE', 'Nominee Approval'),
        ('GOVT', 'Government Verification'),
    ]
    
    STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('APPROVED', 'Approved'),
        ('REJECTED', 'Rejected'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mutation_request = models.ForeignKey(MutationRequest, on_delete=models.CASCADE, related_name='approvals')
    approval_type = models.CharField(max_length=10, choices=APPROVAL_TYPE_CHOICES)
    approver = models.ForeignKey(User, on_delete=models.PROTECT)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    
    # Approval details
    comments = models.TextField(blank=True)
    approved_at = models.DateTimeField(null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # OTP verification
    otp_verified = models.BooleanField(default=False)
    otp_verified_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'mutation_approvals'
        unique_together = ['mutation_request', 'approval_type', 'approver']
        indexes = [
            models.Index(fields=['mutation_request', 'approval_type']),
            models.Index(fields=['approver', 'status']),
        ]
    
    def __str__(self):
        return f"{self.approval_type} - {self.mutation_request.id} ({self.status})"

class MutationHistory(models.Model):
    ACTION_CHOICES = [
        ('CREATED', 'Created'),
        ('OWNER_APPROVED', 'Owner Approved'),
        ('NOMINEE_APPROVED', 'Nominee Approved'),
        ('GOVT_VERIFIED', 'Government Verified'),
        ('REJECTED', 'Rejected'),
        ('COMPLETED', 'Completed'),
        ('CANCELLED', 'Cancelled'),
        ('DOCUMENT_UPLOADED', 'Document Uploaded'),
        ('DOCUMENT_VERIFIED', 'Document Verified'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mutation_request = models.ForeignKey(MutationRequest, on_delete=models.CASCADE, related_name='history')
    action = models.CharField(max_length=20, choices=ACTION_CHOICES)
    description = models.TextField()
    
    # Action details
    performed_by = models.ForeignKey(User, on_delete=models.PROTECT)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    
    # Additional data
    old_values = models.JSONField(null=True, blank=True)
    new_values = models.JSONField(null=True, blank=True)
    
    # Metadata
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'mutation_history'
        indexes = [
            models.Index(fields=['mutation_request', 'timestamp']),
            models.Index(fields=['performed_by', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
        ]
    
    def __str__(self):
        return f"{self.action} - {self.mutation_request.id} by {self.performed_by.email}"

class MutationComment(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    mutation_request = models.ForeignKey(MutationRequest, on_delete=models.CASCADE, related_name='comments')
    author = models.ForeignKey(User, on_delete=models.PROTECT)
    comment = models.TextField()
    
    # Visibility controls
    is_public = models.BooleanField(default=False)  # Visible to all parties
    is_internal = models.BooleanField(default=False)  # Internal government notes
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    
    class Meta:
        db_table = 'mutation_comments'
        indexes = [
            models.Index(fields=['mutation_request', 'created_at']),
            models.Index(fields=['author', 'created_at']),
        ]
    
    def __str__(self):
        return f"Comment on {self.mutation_request.id} by {self.author.email}"
