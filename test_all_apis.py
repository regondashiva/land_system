#!/usr/bin/env python
"""
Comprehensive API Test Script
"""

import requests
import json

def test_apis():
    base_url = 'http://127.0.0.1:8000/api'
    
    print('🔍 Comprehensive API Test:')
    print('=' * 50)
    
    # Test endpoints
    endpoints = [
        ('GET', '/auth/profile/'),
        ('GET', '/land-records/'),
        ('GET', '/land-records/statistics/'),
        ('GET', '/mutations/')
    ]
    
    for method, endpoint in endpoints:
        try:
            if method == 'GET':
                response = requests.get(base_url + endpoint)
            else:
                response = requests.post(base_url + endpoint)
            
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
    
    # Test login
    print('🔑 Testing Login:')
    try:
        login_data = {'email': 'admin@landregistry.com', 'password': 'AdminPassword123!'}
        response = requests.post(base_url + '/auth/login/', json=login_data)
        status = '✅' if response.status_code < 400 else '❌'
        print(f'{status} POST /auth/login/: {response.status_code}')
        if response.status_code == 200:
            print('   Login successful!')
            print(f'   Token: {response.json().get("token", "None")[:20]}...')
        else:
            print(f'   Error: {response.text[:100]}')
    except Exception as e:
        print(f'❌ Login Error: {str(e)}')
    
    print('=' * 50)
    print('🎯 API Test Complete')

if __name__ == '__main__':
    test_apis()
