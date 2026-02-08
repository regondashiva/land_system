#!/usr/bin/env python
"""
Test Authenticated API Endpoints
"""

import requests
import json

def test_authenticated_apis():
    base_url = 'http://127.0.0.1:8000/api'
    
    # First login to get token
    print('🔑 Getting Authentication Token:')
    login_data = {'email': 'admin@landregistry.com', 'password': 'AdminPassword123!'}
    login_response = requests.post(base_url + '/auth/login/', json=login_data)
    
    if login_response.status_code != 200:
        print('❌ Login failed!')
        return
    
    token = login_response.json()['token']
    headers = {'Authorization': f'Bearer {token}'}
    
    print('✅ Login successful!')
    print('=' * 50)
    
    # Test authenticated endpoints
    print('🔍 Testing Authenticated Endpoints:')
    endpoints = [
        ('GET', '/auth/profile/'),
        ('GET', '/land-records/'),
        ('GET', '/mutations/')
    ]
    
    for method, endpoint in endpoints:
        try:
            if method == 'GET':
                response = requests.get(base_url + endpoint, headers=headers)
            else:
                response = requests.post(base_url + endpoint, headers=headers)
            
            status = '✅' if response.status_code < 400 else '❌'
            print(f'{status} {method} {endpoint}: {response.status_code}')
            
            if response.status_code >= 400:
                print(f'   Error: {response.text[:100]}')
            elif response.status_code == 200:
                data = response.json()
                if 'results' in data:
                    print(f'   Found {len(data["results"])} items')
                else:
                    print(f'   Response: {str(data)[:50]}...')
        except Exception as e:
            print(f'❌ {method} {endpoint}: Error - {str(e)}')
    
    print('=' * 50)
    print('🎯 Authenticated API Test Complete')

if __name__ == '__main__':
    test_authenticated_apis()
