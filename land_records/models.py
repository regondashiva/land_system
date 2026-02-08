from django.db import models
# from django.contrib.gis.db import models as gis_models
# from django.contrib.gis.geos import Point
from django.utils import timezone
from authentication.models import User
import uuid

class LandRecord(models.Model):
    STATUS_CHOICES = [
        ('ACTIVE', 'Active'),
        ('INACTIVE', 'Inactive'),
        ('DISPUTED', 'Disputed'),
        ('UNDER_MUTATION', 'Under Mutation'),
    ]
    
    LAND_TYPE_CHOICES = [
        ('AGRICULTURAL', 'Agricultural'),
        ('RESIDENTIAL', 'Residential'),
        ('COMMERCIAL', 'Commercial'),
        ('INDUSTRIAL', 'Industrial'),
        ('GOVERNMENT', 'Government'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    survey_number = models.CharField(max_length=50, unique=True)
    title_deed_number = models.CharField(max_length=100, unique=True)
    land_type = models.CharField(max_length=20, choices=LAND_TYPE_CHOICES)
    area_sq_meters = models.DecimalField(max_digits=15, decimal_places=2)
    location_description = models.TextField()
    
    # GIS data for precise location - Commented out for initial setup
    # coordinates = gis_models.PointField(null=True, blank=True)
    # boundary_coordinates = gis_models.PolygonField(null=True, blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=8, null=True, blank=True)
    longitude = models.DecimalField(max_digits=11, decimal_places=8, null=True, blank=True)
    
    # Ownership details
    current_owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name='land_records')
    ownership_percentage = models.DecimalField(max_digits=5, decimal_places=2, default=100.00)
    
    # Status and verification
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='ACTIVE')
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_land_records')
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Market value
    market_value = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    last_valued_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_land_records')
    
    class Meta:
        db_table = 'land_records'
        indexes = [
            models.Index(fields=['survey_number']),
            models.Index(fields=['title_deed_number']),
            models.Index(fields=['current_owner']),
            models.Index(fields=['status']),
            models.Index(fields=['land_type']),
        ]
    
    def __str__(self):
        return f"Land {self.survey_number} - {self.current_owner.get_full_name()}"
    
    @property
    def owner_name(self):
        return f"{self.current_owner.first_name} {self.current_owner.last_name}".strip()

class LandDocument(models.Model):
    DOCUMENT_TYPE_CHOICES = [
        ('TITLE_DEED', 'Title Deed'),
        ('SURVEY_MAP', 'Survey Map'),
        ('TAX_RECEIPT', 'Tax Receipt'),
        ('IDENTITY_PROOF', 'Identity Proof'),
        ('OTHER', 'Other'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    land_record = models.ForeignKey(LandRecord, on_delete=models.CASCADE, related_name='documents')
    document_type = models.CharField(max_length=20, choices=DOCUMENT_TYPE_CHOICES)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    
    # File storage
    document_file = models.FileField(upload_to='land_documents/')
    file_hash = models.CharField(max_length=64, unique=True)  # SHA-256 hash
    
    # Verification
    is_verified = models.BooleanField(default=False)
    verified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='verified_land_documents')
    verified_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    uploaded_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='uploaded_land_documents')
    uploaded_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'land_documents'
        unique_together = ['land_record', 'document_type', 'title']
        indexes = [
            models.Index(fields=['land_record', 'document_type']),
            models.Index(fields=['file_hash']),
        ]
    
    def __str__(self):
        return f"{self.document_type} - {self.land_record.survey_number}"

class OwnershipHistory(models.Model):
    TRANSFER_TYPE_CHOICES = [
        ('SALE', 'Sale'),
        ('INHERITANCE', 'Inheritance'),
        ('GIFT', 'Gift'),
        ('COURT_ORDER', 'Court Order'),
        ('GOVERNMENT_ALLOCATION', 'Government Allocation'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    land_record = models.ForeignKey(LandRecord, on_delete=models.CASCADE, related_name='ownership_history')
    previous_owner = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='previous_ownerships')
    new_owner = models.ForeignKey(User, on_delete=models.PROTECT, related_name='current_ownerships')
    transfer_type = models.CharField(max_length=25, choices=TRANSFER_TYPE_CHOICES)
    transfer_date = models.DateField()
    ownership_percentage = models.DecimalField(max_digits=5, decimal_places=2)
    
    # Supporting documents
    supporting_document = models.ForeignKey(LandDocument, on_delete=models.SET_NULL, null=True, blank=True)
    
    # Registration details
    registration_number = models.CharField(max_length=100, blank=True)
    registration_date = models.DateField(null=True, blank=True)
    registered_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='registered_transfers')
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='created_ownership_history')
    
    class Meta:
        db_table = 'ownership_history'
        indexes = [
            models.Index(fields=['land_record', 'transfer_date']),
            models.Index(fields=['new_owner']),
            models.Index(fields=['previous_owner']),
        ]
    
    def __str__(self):
        return f"Transfer of {self.land_record.survey_number} to {self.new_owner.get_full_name()}"

class LandTax(models.Model):
    STATUS_CHOICES = [
        ('PAID', 'Paid'),
        ('PENDING', 'Pending'),
        ('OVERDUE', 'Overdue'),
        ('EXEMPTED', 'Exempted'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    land_record = models.ForeignKey(LandRecord, on_delete=models.CASCADE, related_name='tax_records')
    tax_year = models.IntegerField()
    tax_amount = models.DecimalField(max_digits=12, decimal_places=2)
    paid_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='PENDING')
    
    # Payment details
    payment_date = models.DateField(null=True, blank=True)
    payment_method = models.CharField(max_length=50, blank=True)
    transaction_id = models.CharField(max_length=100, blank=True)
    
    # Due dates
    due_date = models.DateField()
    last_reminder_sent = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    
    class Meta:
        db_table = 'land_taxes'
        unique_together = ['land_record', 'tax_year']
        indexes = [
            models.Index(fields=['land_record', 'tax_year']),
            models.Index(fields=['status', 'due_date']),
        ]
    
    def __str__(self):
        return f"Tax {self.tax_year} - {self.land_record.survey_number}"
    
    @property
    def balance_due(self):
        return self.tax_amount - self.paid_amount
    
    @property
    def is_overdue(self):
        return timezone.now().date() > self.due_date and self.status != 'PAID'

class LandDispute(models.Model):
    STATUS_CHOICES = [
        ('FILED', 'Filed'),
        ('UNDER_INVESTIGATION', 'Under Investigation'),
        ('RESOLVED', 'Resolved'),
        ('DISMISSED', 'Dismissed'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    land_record = models.ForeignKey(LandRecord, on_delete=models.CASCADE, related_name='disputes')
    complainant = models.ForeignKey(User, on_delete=models.PROTECT, related_name='filed_disputes')
    respondent = models.ForeignKey(User, on_delete=models.PROTECT, related_name='respondent_disputes', null=True, blank=True)
    
    dispute_type = models.CharField(max_length=100)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='FILED')
    
    # Resolution details
    resolution = models.TextField(blank=True)
    resolved_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='resolved_disputes')
    resolved_at = models.DateTimeField(null=True, blank=True)
    
    # Supporting evidence
    evidence_documents = models.ManyToManyField(LandDocument, blank=True)
    
    # Metadata
    filed_at = models.DateTimeField(auto_now_add=True)
    last_updated = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'land_disputes'
        indexes = [
            models.Index(fields=['land_record', 'status']),
            models.Index(fields=['complainant']),
            models.Index(fields=['status', 'filed_at']),
        ]
    
    def __str__(self):
        return f"Dispute on {self.land_record.survey_number} by {self.complainant.get_full_name()}"
