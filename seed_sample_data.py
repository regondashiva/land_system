#!/usr/bin/env python
"""
Create sample data for testing the Intelligent Land Registry System
"""

import os
import sys
import django
from datetime import datetime, timedelta
import uuid
from decimal import Decimal

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'land_registry.settings')
django.setup()

from authentication.models import User, Nominee, OTPVerification
from land_records.models import LandRecord, LandDocument, OwnershipHistory, LandTax
from mutations.models import MutationRequest, MutationDocument, MutationApproval

def create_sample_users():
    """Create sample users with different roles"""
    print("👥 Creating sample users...")
    
    users_data = [
        {
            'email': 'admin@landregistry.com',
            'username': 'admin',
            'first_name': 'Admin',
            'last_name': 'User',
            'role': 'ADMIN',
            'phone_number': '+1234567890',
            'address': '123 Admin Street, Capital City',
            'government_id': 'ADMIN123456',
            'password': 'AdminPassword123!'
        },
        {
            'email': 'govtofficial@landregistry.com',
            'username': 'govtofficial',
            'first_name': 'Government',
            'last_name': 'Official',
            'role': 'GOVT_OFFICIAL',
            'phone_number': '+1234567891',
            'address': '456 Government Office, Capital City',
            'government_id': 'GOVT789012',
            'password': 'GovtPassword123!'
        },
        {
            'email': 'landowner1@landregistry.com',
            'username': 'landowner1',
            'first_name': 'John',
            'last_name': 'Smith',
            'role': 'LAND_OWNER',
            'phone_number': '+1234567892',
            'address': '789 Oak Street, Springfield',
            'government_id': 'LAND345678',
            'password': 'LandOwner123!'
        },
        {
            'email': 'landowner2@landregistry.com',
            'username': 'landowner2',
            'first_name': 'Sarah',
            'last_name': 'Johnson',
            'role': 'LAND_OWNER',
            'phone_number': '+1234567893',
            'address': '321 Pine Avenue, Riverside',
            'government_id': 'LAND901234',
            'password': 'LandOwner123!'
        },
        {
            'email': 'nominee1@landregistry.com',
            'username': 'nominee1',
            'first_name': 'Michael',
            'last_name': 'Brown',
            'role': 'NOMINEE',
            'phone_number': '+1234567894',
            'address': '654 Elm Street, Springfield',
            'government_id': 'NOM567890',
            'password': 'Nominee123!'
        }
    ]
    
    created_users = []
    for user_data in users_data:
        user, created = User.objects.get_or_create(
            email=user_data['email'],
            defaults=user_data
        )
        if created:
            user.set_password(user_data['password'])
            user.save()
            print(f"  ✅ Created user: {user.email}")
        else:
            print(f"  📋 User already exists: {user.email}")
        created_users.append(user)
    
    return created_users

def create_nominees(users):
    """Create nominee relationships"""
    print("\n👥 Creating nominee relationships...")
    
    land_owners = [u for u in users if u.role == 'LAND_OWNER']
    nominees = [u for u in users if u.role == 'NOMINEE']
    
    if land_owners and nominees:
        nominee_rel, created = Nominee.objects.get_or_create(
            land_owner=land_owners[0],
            nominee_user=nominees[0],
            defaults={
                'is_active': True,
                'assigned_by': land_owners[0]
            }
        )
        if created:
            print(f"  ✅ Created nominee relationship: {land_owners[0].email} -> {nominees[0].email}")
        else:
            print(f"  📋 Nominee relationship already exists")

def create_land_records(users):
    """Create sample land records"""
    print("\n🏗️ Creating land records...")
    
    land_owners = [u for u in users if u.role == 'LAND_OWNER']
    created_records = []
    
    land_data = [
        {
            'survey_number': 'SUR-001-2024',
            'title_deed_number': 'TD-001-2024',
            'area_sq_meters': 25000.00,  # 2.5 hectares
            'location_description': 'Springfield, District A',
            'latitude': 40.7128,
            'longitude': -74.0060,
            'land_type': 'RESIDENTIAL',
            'market_value': 250000.00,
            'is_verified': True
        },
        {
            'survey_number': 'SUR-002-2024',
            'title_deed_number': 'TD-002-2024',
            'area_sq_meters': 50000.00,  # 5 hectares
            'location_description': 'Riverside, District B',
            'latitude': 40.7589,
            'longitude': -73.9851,
            'land_type': 'AGRICULTURAL',
            'market_value': 150000.00,
            'is_verified': True
        },
        {
            'survey_number': 'SUR-003-2024',
            'title_deed_number': 'TD-003-2024',
            'area_sq_meters': 12000.00,  # 1.2 hectares
            'location_description': 'Capital City, District C',
            'latitude': 40.7614,
            'longitude': -73.9776,
            'land_type': 'COMMERCIAL',
            'market_value': 500000.00,
            'is_verified': False
        }
    ]
    
    for i, data in enumerate(land_data):
        if i < len(land_owners):
            land_record, created = LandRecord.objects.get_or_create(
                survey_number=data['survey_number'],
                defaults={
                    **data,
                    'current_owner': land_owners[i],
                    'created_by': land_owners[i],
                    'verified_by': users[1] if data['is_verified'] else None  # Government official
                }
            )
            if created:
                print(f"  ✅ Created land record: {data['survey_number']}")
            else:
                print(f"  📋 Land record already exists: {data['survey_number']}")
            created_records.append(land_record)
    
    return created_records

def create_land_documents(land_records, users):
    """Create sample land documents"""
    print("\n📄 Creating land documents...")
    
    documents_data = [
        {
            'document_type': 'TITLE_DEED',
            'title': 'Title Deed Document',
            'description': 'Original title deed for SUR-001-2024'
        },
        {
            'document_type': 'SURVEY_MAP',
            'title': 'Survey Map',
            'description': 'Survey map for SUR-001-2024'
        },
        {
            'document_type': 'TAX_RECEIPT',
            'title': 'Tax Receipt 2023',
            'description': 'Tax receipt for 2023'
        }
    ]
    
    for i, doc_data in enumerate(documents_data):
        if i < len(land_records):
            document, created = LandDocument.objects.get_or_create(
                land_record=land_records[i],
                document_type=doc_data['document_type'],
                defaults={
                    **doc_data,
                    'uploaded_by': land_records[i].current_owner,
                    'is_verified': True,
                    'verified_by': users[1],  # Government official
                    'file_hash': f'dummy_hash_{i}'  # Dummy hash for testing
                }
            )
            if created:
                print(f"  ✅ Created document: {doc_data['document_type']}")
            else:
                print(f"  📋 Document already exists: {doc_data['document_type']}")

def create_ownership_history(land_records, users):
    """Create ownership history"""
    print("\n📜 Creating ownership history...")
    
    for i, land_record in enumerate(land_records[:2]):  # Create history for first 2 records
        history, created = OwnershipHistory.objects.get_or_create(
            land_record=land_record,
            transfer_date=datetime.now() - timedelta(days=365*i),
            defaults={
                'previous_owner': users[2],  # First land owner
                'new_owner': land_record.current_owner,
                'transfer_type': 'SALE',
                'ownership_percentage': 100.00,
                'registration_number': f'TD-{i+1}-2024',
                'created_by': users[1]  # Government official
            }
        )
        if created:
            print(f"  ✅ Created ownership history for {land_record.survey_number}")
        else:
            print(f"  📋 Ownership history already exists for {land_record.survey_number}")

def create_land_tax_records(land_records):
    """Create land tax records"""
    print("\n💰 Creating land tax records...")
    
    for land_record in land_records:
        for year in [2022, 2023, 2024]:
            tax_record, created = LandTax.objects.get_or_create(
                land_record=land_record,
                tax_year=year,
                defaults={
                    'tax_amount': land_record.market_value * Decimal('0.01'),  # 1% of market value
                    'paid_amount': land_record.market_value * Decimal('0.01'),
                    'payment_date': datetime(year, 12, 31),
                    'status': 'PAID',
                    'due_date': datetime(year, 12, 31),
                    'payment_method': 'BANK_TRANSFER',
                    'transaction_id': f'TAX-{land_record.survey_number}-{year}'
                }
            )
            if created:
                print(f"  ✅ Created tax record for {land_record.survey_number}, year {year}")
            else:
                print(f"  📋 Tax record already exists for {land_record.survey_number}, year {year}")

def create_mutation_requests(land_records, users):
    """Create sample mutation requests"""
    print("\n🔄 Creating mutation requests...")
    
    land_owners = [u for u in users if u.role == 'LAND_OWNER']
    nominees = [u for u in users if u.role == 'NOMINEE']
    
    if land_owners and nominees and land_records:
        mutation_data = [
        {
            'mutation_type': 'OWNERSHIP_TRANSFER',
            'description': 'Transfer ownership to nominee',
            'evidence_description': 'Transfer to family member as per inheritance',
            'new_owner': nominees[0],
            'supporting_documents': ['doc1', 'doc2']
        },
        {
            'mutation_type': 'LAND_USE_CHANGE',
            'description': 'Change land use from residential to commercial',
            'evidence_description': 'Urban development plan requires commercial zoning',
            'supporting_documents': ['doc3', 'doc4']
        }
    ]
        
        for i, data in enumerate(mutation_data):
            if i < len(land_records):
                mutation, created = MutationRequest.objects.get_or_create(
                    land_record=land_records[i],
                    mutation_type=data['mutation_type'],
                    defaults={
                        **data,
                        'requested_by': land_records[i].current_owner,
                        'current_owner': land_records[i].current_owner,
                        'status': 'PENDING'
                    }
                )
                if created:
                    print(f"  ✅ Created mutation request: {data['mutation_type']}")
                else:
                    print(f"  📋 Mutation request already exists: {data['mutation_type']}")

def main():
    """Main function to create all sample data"""
    print("🌱 Seeding Sample Data for Intelligent Land Registry System")
    print("=" * 60)
    
    try:
        # Create users
        users = create_sample_users()
        
        # Create nominee relationships
        create_nominees(users)
        
        # Create land records
        land_records = create_land_records(users)
        
        # Create documents
        create_land_documents(land_records, users)
        
        # Create ownership history
        create_ownership_history(land_records, users)
        
        # Create tax records
        create_land_tax_records(land_records)
        
        # Create mutation requests
        create_mutation_requests(land_records, users)
        
        print("\n" + "=" * 60)
        print("🎉 Sample data creation completed successfully!")
        print("\n📊 Created Data Summary:")
        print(f"  👥 Users: {User.objects.count()}")
        print(f"  🏗️  Land Records: {LandRecord.objects.count()}")
        print(f"  📄 Land Documents: {LandDocument.objects.count()}")
        print(f"  📜 Ownership History: {OwnershipHistory.objects.count()}")
        print(f"  💰 Tax Records: {LandTax.objects.count()}")
        print(f"  🔄 Mutation Requests: {MutationRequest.objects.count()}")
        
        print("\n🔑 Login Credentials:")
        print("  Admin: admin@landregistry.com / AdminPassword123!")
        print("  Govt Official: govtofficial@landregistry.com / GovtPassword123!")
        print("  Land Owner 1: landowner1@landregistry.com / LandOwner123!")
        print("  Land Owner 2: landowner2@landregistry.com / LandOwner123!")
        print("  Nominee: nominee1@landregistry.com / Nominee123!")
        
        print("\n🚀 System is ready for testing!")
        
    except Exception as e:
        print(f"❌ Error creating sample data: {str(e)}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
