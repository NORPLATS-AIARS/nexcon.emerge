import requests
import sys
import json
from datetime import datetime

class NexconEmergeAPITester:
    def __init__(self, base_url="https://nexcon-mvp.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session = requests.Session()
        self.tests_run = 0
        self.tests_passed = 0
        self.user_data = None
        self.project_id = None
        self.agent_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, cookies=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = self.session.get(url, headers=headers)
            elif method == 'POST':
                response = self.session.post(url, json=data, headers=headers)
            elif method == 'PUT':
                response = self.session.put(url, json=data, headers=headers)
            elif method == 'DELETE':
                response = self.session.delete(url, headers=headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    return True, response.json() if response.content else {}
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    print(f"   Error: {error_detail}")
                except:
                    print(f"   Response: {response.text[:200]}")
                return False, {}

        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test basic health endpoints"""
        print("\n=== HEALTH CHECK ===")
        self.run_test("Root endpoint", "GET", "", 200)
        self.run_test("Health endpoint", "GET", "health", 200)

    def test_authentication(self):
        """Test authentication flow"""
        print("\n=== AUTHENTICATION ===")
        
        # Test login with admin credentials
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data={"email": "admin@nexcon.ai", "password": "admin123"}
        )
        
        if success:
            self.user_data = response
            print(f"   Logged in as: {response.get('name')} ({response.get('email')})")
            print(f"   Credits: {response.get('credits')}")
        
        # Test get current user
        self.run_test("Get current user", "GET", "auth/me", 200)
        
        return success

    def test_templates(self):
        """Test templates endpoint"""
        print("\n=== TEMPLATES ===")
        success, response = self.run_test("Get templates", "GET", "templates", 200)
        
        if success:
            templates = response
            print(f"   Found {len(templates)} templates")
            expected_templates = ['blank', 'todo', 'dashboard', 'landing', 'calculator', 'chat']
            found_templates = [t['id'] for t in templates]
            
            for expected in expected_templates:
                if expected in found_templates:
                    print(f"   ✅ Template '{expected}' found")
                else:
                    print(f"   ❌ Template '{expected}' missing")
        
        return success

    def test_projects(self):
        """Test project management"""
        print("\n=== PROJECTS ===")
        
        # Get existing projects
        self.run_test("Get projects", "GET", "projects", 200)
        
        # Create new project with dashboard template
        success, response = self.run_test(
            "Create project",
            "POST",
            "projects",
            200,
            data={
                "name": f"Test Dashboard Project {datetime.now().strftime('%H%M%S')}",
                "description": "Test project for dashboard template",
                "template": "dashboard"
            }
        )
        
        if success:
            self.project_id = response.get('id')
            print(f"   Created project ID: {self.project_id}")
            
            # Test get specific project
            self.run_test(f"Get project {self.project_id}", "GET", f"projects/{self.project_id}", 200)
            
            # Test update project
            self.run_test(
                "Update project",
                "PUT",
                f"projects/{self.project_id}",
                200,
                data={"system_prompt": "You are a helpful AI assistant for building dashboards."}
            )
        
        return success

    def test_file_management(self):
        """Test file management features"""
        if not self.project_id:
            print("\n❌ Skipping file management tests - no project ID")
            return False
            
        print("\n=== FILE MANAGEMENT ===")
        
        # Create new file
        success, response = self.run_test(
            "Create new file",
            "POST",
            f"projects/{self.project_id}/files",
            200,
            data={"filename": "TestComponent.jsx", "content": "// Test component\nexport default function TestComponent() {\n  return <div>Test</div>;\n}"}
        )
        
        if success:
            # Update file content
            self.run_test(
                "Update file content",
                "PUT",
                f"projects/{self.project_id}/files/TestComponent.jsx",
                200,
                data={"content": "// Updated test component\nexport default function TestComponent() {\n  return <div>Updated Test</div>;\n}"}
            )
            
            # Rename file
            self.run_test(
                "Rename file",
                "POST",
                f"projects/{self.project_id}/files/TestComponent.jsx/rename",
                200,
                data={"new_filename": "RenamedComponent.jsx"}
            )
            
            # Delete file
            self.run_test(
                "Delete file",
                "DELETE",
                f"projects/{self.project_id}/files/RenamedComponent.jsx",
                200
            )
        
        return success

    def test_version_history(self):
        """Test version history features"""
        if not self.project_id:
            print("\n❌ Skipping version history tests - no project ID")
            return False
            
        print("\n=== VERSION HISTORY ===")
        
        # Create version
        success, response = self.run_test(
            "Create version",
            "POST",
            f"projects/{self.project_id}/versions",
            200
        )
        
        if success:
            # Get versions
            success2, versions = self.run_test(
                "Get versions",
                "GET",
                f"projects/{self.project_id}/versions",
                200
            )
            
            if success2 and len(versions) > 0:
                version_num = versions[0]['version']
                print(f"   Found version: {version_num}")
                
                # Test restore version
                self.run_test(
                    f"Restore version {version_num}",
                    "POST",
                    f"projects/{self.project_id}/versions/{version_num}/restore",
                    200
                )
        
        return success

    def test_code_generation(self):
        """Test code generation"""
        if not self.project_id:
            print("\n❌ Skipping code generation tests - no project ID")
            return False
            
        print("\n=== CODE GENERATION ===")
        
        # Test code generation
        success, response = self.run_test(
            "Generate code",
            "POST",
            "generate",
            200,
            data={
                "prompt": "Add a simple counter button that increments when clicked",
                "project_id": self.project_id
            }
        )
        
        if success:
            print(f"   Generated files: {list(response.get('files', {}).keys())}")
            print(f"   Credits remaining: {response.get('credits_remaining')}")
        
        return success

    def test_custom_agents(self):
        """Test custom agents"""
        print("\n=== CUSTOM AGENTS ===")
        
        # Create agent
        success, response = self.run_test(
            "Create custom agent",
            "POST",
            "agents",
            200,
            data={
                "name": "Test Dashboard Agent",
                "description": "Specialized agent for dashboard development",
                "system_prompt": "You are an expert at building analytics dashboards with React and charts.",
                "model": "gpt-5.2",
                "tools": ["code_generation", "chart_creation"]
            }
        )
        
        if success:
            self.agent_id = response.get('id')
            print(f"   Created agent ID: {self.agent_id}")
            
            # Get agents
            self.run_test("Get agents", "GET", "agents", 200)
            
            # Delete agent
            if self.agent_id:
                self.run_test(f"Delete agent {self.agent_id}", "DELETE", f"agents/{self.agent_id}", 200)
        
        return success

    def test_analytics(self):
        """Test analytics"""
        print("\n=== ANALYTICS ===")
        success, response = self.run_test("Get analytics", "GET", "analytics", 200)
        
        if success:
            print(f"   Total projects: {response.get('total_projects')}")
            print(f"   Total generations: {response.get('total_generations')}")
        
        return success

    def test_credits(self):
        """Test credits system"""
        print("\n=== CREDITS ===")
        
        # Get credits
        success, response = self.run_test("Get credits", "GET", "credits", 200)
        
        if success:
            print(f"   Current credits: {response.get('credits')}")
            
            # Test purchase credits (mock)
            self.run_test(
                "Purchase credits",
                "POST",
                "credits/purchase",
                200,
                data={"amount": 1000}  # $10.00 for 100 credits
            )
        
        return success

    def test_fork_project(self):
        """Test project forking"""
        if not self.project_id:
            print("\n❌ Skipping fork tests - no project ID")
            return False
            
        print("\n=== PROJECT FORKING ===")
        
        success, response = self.run_test(
            "Fork project",
            "POST",
            f"projects/{self.project_id}/fork",
            200
        )
        
        if success:
            forked_id = response.get('id')
            print(f"   Forked project ID: {forked_id}")
            
            # Clean up - delete forked project
            if forked_id:
                self.run_test(f"Delete forked project", "DELETE", f"projects/{forked_id}", 200)
        
        return success

    def test_preview(self):
        """Test preview functionality"""
        if not self.project_id:
            print("\n❌ Skipping preview tests - no project ID")
            return False
            
        print("\n=== PREVIEW ===")
        
        # Test preview endpoint (should return HTML)
        url = f"{self.api_url}/preview/{self.project_id}"
        print(f"\n🔍 Testing Preview HTML...")
        print(f"   URL: {url}")
        
        try:
            response = self.session.get(url)
            if response.status_code == 200 and 'html' in response.headers.get('content-type', '').lower():
                print("✅ Passed - Preview HTML generated")
                self.tests_passed += 1
            else:
                print(f"❌ Failed - Status: {response.status_code}, Content-Type: {response.headers.get('content-type')}")
            self.tests_run += 1
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            self.tests_run += 1

    def cleanup(self):
        """Clean up test data"""
        print("\n=== CLEANUP ===")
        
        if self.project_id:
            self.run_test(f"Delete test project", "DELETE", f"projects/{self.project_id}", 200)
        
        # Logout
        self.run_test("Logout", "POST", "auth/logout", 200)

    def run_all_tests(self):
        """Run all tests"""
        print("🚀 Starting nexcon-emerge AI API Tests")
        print(f"Testing against: {self.base_url}")
        
        # Core tests
        self.test_health_check()
        
        if not self.test_authentication():
            print("\n❌ Authentication failed - stopping tests")
            return False
        
        self.test_templates()
        self.test_projects()
        self.test_file_management()
        self.test_version_history()
        self.test_code_generation()
        self.test_custom_agents()
        self.test_analytics()
        self.test_credits()
        self.test_fork_project()
        self.test_preview()
        
        # Cleanup
        self.cleanup()
        
        # Results
        print(f"\n📊 Test Results: {self.tests_passed}/{self.tests_run} passed")
        success_rate = (self.tests_passed / self.tests_run) * 100 if self.tests_run > 0 else 0
        print(f"Success Rate: {success_rate:.1f}%")
        
        return self.tests_passed == self.tests_run

def main():
    tester = NexconEmergeAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())