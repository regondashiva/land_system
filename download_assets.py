#!/usr/bin/env python
"""
Download Bootstrap and Font Awesome locally to avoid CDN blocking
"""

import requests
import os

def download_file(url, local_path):
    """Download a file from URL to local path"""
    try:
        print(f"Downloading {url}...")
        response = requests.get(url)
        response.raise_for_status()
        
        # Create directory if it doesn't exist
        os.makedirs(os.path.dirname(local_path), exist_ok=True)
        
        with open(local_path, 'wb') as f:
            f.write(response.content)
        
        print(f"✅ Downloaded to {local_path}")
        return True
    except Exception as e:
        print(f"❌ Failed to download {url}: {str(e)}")
        return False

def main():
    """Download all required assets"""
    print("🔧 Downloading Bootstrap and Font Awesome locally...")
    
    # Files to download
    files = [
        # Bootstrap CSS
        ('https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/css/bootstrap.min.css', 
         'static/vendor/bootstrap/css/bootstrap.min.css'),
        
        # Bootstrap JS
        ('https://cdn.jsdelivr.net/npm/bootstrap@5.3.0/dist/js/bootstrap.bundle.min.js',
         'static/vendor/bootstrap/js/bootstrap.bundle.min.js'),
        
        # Font Awesome CSS
        ('https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css',
         'static/vendor/fontawesome/css/all.min.css'),
    ]
    
    success_count = 0
    for url, path in files:
        if download_file(url, path):
            success_count += 1
    
    print(f"\n📊 Download Summary: {success_count}/{len(files)} files downloaded")
    
    if success_count == len(files):
        print("✅ All assets downloaded successfully!")
        print("🔄 Please update the HTML template to use local files")
    else:
        print("❌ Some downloads failed. Please check your internet connection.")

if __name__ == "__main__":
    main()
