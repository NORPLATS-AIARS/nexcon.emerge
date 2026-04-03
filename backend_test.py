#!/usr/bin/env python3
"""
Backend API Testing for nexcon-emerge AI Platform
Tests all endpoints including auth, projects, templates, generation modes, credits, etc.
"""

import requests
import sys
import json
from datetime import datetime
from typing import Dict, Any, Optional

class NexconAPITester:
    def __init__(self, base_url: str = "https://nexcon-mvp.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session = requests.Session()
        self.session.headers.update({'Content-Type': 'application/json'})
        self.user_token = None
        self.user_id = None
        self.test_project_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.errors = []

    def log_test(self, name: str, success: bool, details: str = ""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
            self.errors.append(f"{name}: {details}")

    def make_request(self, method: str, endpoint: str, data: Optional[Dict] = None, 
                    expected_status: int = 200, use_auth: bool = True) -> tuple[bool, Dict]:
        """Make API request and validate response"""
        url = f"{self.api_url}/{endpoint.lstrip('/')}"
        
        try:
            if method.upper() == 'GET':
                response = self.session.get(url)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=data)
            elif method.upper() == 'PUT':
                response = self.session.put(url, json=data)
            elif method.upper() == 'DELETE':
                response = self.session.delete(url)
            else:
                return False, {"error": f"Unsupported method: {method}"}

            success = response.status_code == expected_status
            try:
                response_data = response.json()
            except:
                response_data = {"text": response.text, "status_code": response.status_code}
            
            return success, response_data
            
        except Exception as e:
            return False, {"error": str(e)}

    def test_health_check(self):
        """Test basic health endpoints"""
        print("\n🔍 Testing Health Endpoints...")
        
        # Test root endpoint
        success, data = self.make_request('GET', '/', use_auth=False)
        self.log_test("Root endpoint", success and "nexcon-emerge AI API" in str(data))
        
        # Test health endpoint
        success, data = self.make_request('GET', '/health', use_auth=False)
        self.log_test("Health endpoint", success and data.get("status") == "healthy")

    def test_authentication(self):
        """Test authentication endpoints"""
        print("\n🔍 Testing Authentication...")
        
        # Test login with admin credentials
        login_data = {
            "email": "admin@nexcon.ai",
            "password": "admin123"
        }
        
        success, data = self.make_request('POST', '/auth/login', login_data, use_auth=False)
        if success and data.get("id"):
            self.user_id = data["id"]
            # Check if cookies are set (session-based auth)
            self.log_test("Admin login", True, f"User ID: {self.user_id}")
            
            # Test /auth/me endpoint
            success, me_data = self.make_request('GET', '/auth/me')
            self.log_test("Get current user", success and me_data.get("email") == "admin@nexcon.ai")
            
            # Verify admin has credits
            credits = data.get("credits", 0)
            self.log_test("Admin has credits", credits >= 1000, f"Credits: {credits}")
            
        else:
            self.log_test("Admin login", False, f"Response: {data}")
            return False
            
        return True

    def test_templates(self):
        """Test template endpoints"""
        print("\n🔍 Testing Templates...")
        
        success, data = self.make_request('GET', '/templates')
        if success and isinstance(data, list):
            template_count = len(data)
            self.log_test("Get templates", template_count == 8, f"Found {template_count} templates")
            
            # Check for specific templates
            template_names = [t.get("name", "") for t in data]
            expected_templates = [
                "Blank Project", "Todo App", "Dashboard", "Landing Page", 
                "Calculator", "Chat Interface", "Mobile App (React Native)", "E-Commerce Store"
            ]
            
            for expected in expected_templates:
                found = any(expected in name for name in template_names)
                self.log_test(f"Template: {expected}", found)
                
        else:
            self.log_test("Get templates", False, f"Response: {data}")

    def test_projects(self):
        """Test project management"""
        print("\n🔍 Testing Projects...")
        
        # Create a test project
        project_data = {
            "name": f"Test Project {datetime.now().strftime('%H%M%S')}",
            "description": "Test project for API testing",
            "template": "dashboard"
        }
        
        success, data = self.make_request('POST', '/projects', project_data, 200)
        if success and data.get("id"):
            self.test_project_id = data["id"]
            self.log_test("Create project", True, f"Project ID: {self.test_project_id}")
            
            # Test get projects
            success, projects = self.make_request('GET', '/projects')
            self.log_test("Get projects", success and isinstance(projects, list))
            
            # Test get specific project
            success, project = self.make_request('GET', f'/projects/{self.test_project_id}')
            self.log_test("Get specific project", success and project.get("id") == self.test_project_id)
            
            # Test update project
            update_data = {"system_prompt": "Test system prompt"}
            success, _ = self.make_request('PUT', f'/projects/{self.test_project_id}', update_data)
            self.log_test("Update project", success)
            
        else:
            self.log_test("Create project", False, f"Response: {data}")

    def test_file_management(self):
        """Test file management within projects"""
        if not self.test_project_id:
            print("⚠️ Skipping file management tests - no test project")
            return
            
        print("\n🔍 Testing File Management...")
        
        # Create a new file
        file_data = {
            "filename": "TestComponent.jsx",
            "content": "import React from 'react';\n\nexport default function TestComponent() {\n  return <div>Test</div>;\n}"
        }
        
        success, _ = self.make_request('POST', f'/projects/{self.test_project_id}/files', file_data)
        self.log_test("Create file", success)
        
        # Update file content
        update_data = {"content": "// Updated content\nimport React from 'react';"}
        success, _ = self.make_request('PUT', f'/projects/{self.test_project_id}/files/TestComponent.jsx', update_data)
        self.log_test("Update file", success)
        
        # Rename file
        rename_data = {"new_filename": "RenamedComponent.jsx"}
        success, _ = self.make_request('POST', f'/projects/{self.test_project_id}/files/TestComponent.jsx/rename', rename_data)
        self.log_test("Rename file", success)

    def test_generation_modes(self):
        """Test different generation modes"""
        if not self.test_project_id:
            print("⚠️ Skipping generation tests - no test project")
            return
            
        print("\n🔍 Testing Generation Modes...")
        
        # Test standard generation
        gen_data = {
            "prompt": "Add a simple button that says 'Hello World'",
            "project_id": self.test_project_id
        }
        
        success, data = self.make_request('POST', '/generate', gen_data)
        self.log_test("Standard generation", success and "files" in data)
        
        # Test E2 agent (if credits available)
        e2_data = {
            "task": "Add a counter component with increment and decrement buttons",
            "project_id": self.test_project_id,
            "max_iterations": 2,
            "enable_thinking": True
        }
        
        success, data = self.make_request('POST', '/e2/execute', e2_data)
        self.log_test("E2 Agent execution", success and "execution" in data)
        
        # Test mobile app generation
        mobile_data = {
            "prompt": "Create a simple mobile app with a welcome screen",
            "project_id": self.test_project_id,
            "platform": "react-native"
        }
        
        success, data = self.make_request('POST', '/generate/mobile', mobile_data)
        self.log_test("Mobile app generation", success and "files" in data)

    def test_version_history(self):
        """Test version history functionality"""
        if not self.test_project_id:
            print("⚠️ Skipping version tests - no test project")
            return
            
        print("\n🔍 Testing Version History...")
        
        # Create a version
        success, data = self.make_request('POST', f'/projects/{self.test_project_id}/versions')
        self.log_test("Create version", success and "version" in data)
        
        # Get versions
        success, versions = self.make_request('GET', f'/projects/{self.test_project_id}/versions')
        self.log_test("Get versions", success and isinstance(versions, list))
        
        if success and versions:
            # Test restore version
            version_num = versions[0].get("version")
            success, _ = self.make_request('POST', f'/projects/{self.test_project_id}/versions/{version_num}/restore')
            self.log_test("Restore version", success)

    def test_credits_system(self):
        """Test credits and payment system"""
        print("\n🔍 Testing Credits System...")
        
        # Get current credits
        success, data = self.make_request('GET', '/credits')
        self.log_test("Get credits", success and "credits" in data)
        
        # Get credit packages
        success, packages = self.make_request('GET', '/credits/packages')
        self.log_test("Get credit packages", success and len(packages) == 3)
        
        if success:
            package_ids = [p.get("id") for p in packages]
            expected_packages = ["starter", "pro", "enterprise"]
            for pkg in expected_packages:
                self.log_test(f"Package: {pkg}", pkg in package_ids)

    def test_preview_system(self):
        """Test preview functionality"""
        if not self.test_project_id:
            print("⚠️ Skipping preview tests - no test project")
            return
            
        print("\n🔍 Testing Preview System...")
        
        # Test preview endpoint (should return HTML)
        try:
            response = self.session.get(f"{self.api_url}/preview/{self.test_project_id}")
            success = response.status_code == 200 and "html" in response.text.lower()
            self.log_test("Preview generation", success)
        except Exception as e:
            self.log_test("Preview generation", False, str(e))

    def test_fork_functionality(self):
        """Test project forking"""
        if not self.test_project_id:
            print("⚠️ Skipping fork tests - no test project")
            return
            
        print("\n🔍 Testing Fork Functionality...")
        
        success, data = self.make_request('POST', f'/projects/{self.test_project_id}/fork')
        self.log_test("Fork project", success and data.get("id") != self.test_project_id)

    def cleanup(self):
        """Clean up test data"""
        if self.test_project_id:
            print("\n🧹 Cleaning up...")
            success, _ = self.make_request('DELETE', f'/projects/{self.test_project_id}')
            self.log_test("Delete test project", success)

    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting nexcon-emerge AI Backend Tests")
        print(f"🌐 Testing against: {self.base_url}")
        
        # Run tests in order
        self.test_health_check()
        
        if self.test_authentication():
            self.test_templates()
            self.test_projects()
            self.test_file_management()
            self.test_generation_modes()
            self.test_version_history()
            self.test_credits_system()
            self.test_preview_system()
            self.test_fork_functionality()
            self.cleanup()
        
        # Print summary
        print(f"\n📊 Test Summary:")
        print(f"   Tests Run: {self.tests_run}")
        print(f"   Tests Passed: {self.tests_passed}")
        print(f"   Tests Failed: {self.tests_run - self.tests_passed}")
        print(f"   Success Rate: {(self.tests_passed/self.tests_run*100):.1f}%")
        
        if self.errors:
            print(f"\n❌ Errors:")
            for error in self.errors:
                print(f"   - {error}")
        
        return self.tests_passed == self.tests_run

def main():
    """Main test runner"""
    tester = NexconAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())