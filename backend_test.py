#!/usr/bin/env python3

import requests
import sys
import json
import time
from datetime import datetime

class NexconAPITester:
    def __init__(self, base_url="https://nexcon-mvp.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.session = requests.Session()
        self.tests_run = 0
        self.tests_passed = 0
        self.admin_credentials = {
            "email": "admin@nexcon.ai",
            "password": "admin123"
        }
        self.test_user_credentials = {
            "email": f"test_user_{int(time.time())}@test.com",
            "password": "TestPass123!",
            "name": "Test User"
        }

    def log(self, message):
        print(f"[{datetime.now().strftime('%H:%M:%S')}] {message}")

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        if headers:
            test_headers.update(headers)

        self.tests_run += 1
        self.log(f"🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = self.session.get(url, headers=test_headers)
            elif method == 'POST':
                response = self.session.post(url, json=data, headers=test_headers)
            elif method == 'DELETE':
                response = self.session.delete(url, headers=test_headers)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                self.log(f"✅ {name} - Status: {response.status_code}")
                try:
                    return True, response.json() if response.content else {}
                except:
                    return True, {}
            else:
                self.log(f"❌ {name} - Expected {expected_status}, got {response.status_code}")
                try:
                    error_detail = response.json()
                    self.log(f"   Error: {error_detail}")
                except:
                    self.log(f"   Response: {response.text[:200]}")
                return False, {}

        except Exception as e:
            self.log(f"❌ {name} - Error: {str(e)}")
            return False, {}

    def test_health_check(self):
        """Test API health endpoint"""
        return self.run_test("Health Check", "GET", "health", 200)

    def test_root_endpoint(self):
        """Test root API endpoint"""
        return self.run_test("Root Endpoint", "GET", "", 200)

    def test_admin_login(self):
        """Test admin login"""
        success, response = self.run_test(
            "Admin Login",
            "POST",
            "auth/login",
            200,
            data=self.admin_credentials
        )
        if success and 'id' in response:
            self.log(f"   Admin user ID: {response['id']}")
            self.log(f"   Admin role: {response.get('role', 'N/A')}")
            return True
        return False

    def test_user_registration(self):
        """Test user registration"""
        success, response = self.run_test(
            "User Registration",
            "POST",
            "auth/register",
            200,
            data=self.test_user_credentials
        )
        if success and 'id' in response:
            self.log(f"   New user ID: {response['id']}")
            return True
        return False

    def test_user_login(self):
        """Test user login with registered credentials"""
        success, response = self.run_test(
            "User Login",
            "POST",
            "auth/login",
            200,
            data={
                "email": self.test_user_credentials["email"],
                "password": self.test_user_credentials["password"]
            }
        )
        return success

    def test_auth_me(self):
        """Test getting current user info"""
        return self.run_test("Get Current User", "GET", "auth/me", 200)

    def test_agent_status(self):
        """Test agent status endpoint"""
        success, response = self.run_test("Agent Status", "GET", "agents/status", 200)
        if success:
            expected_agents = ['planner', 'executor', 'critic', 'memory']
            for agent in expected_agents:
                if agent in response:
                    self.log(f"   {agent}: {response[agent]}")
                else:
                    self.log(f"   ❌ Missing agent: {agent}")
                    return False
        return success

    def test_task_creation(self):
        """Test task creation"""
        task_data = {"input": "Test task: Calculate 2+2 and explain the result"}
        success, response = self.run_test(
            "Task Creation",
            "POST",
            "tasks",
            200,
            data=task_data
        )
        if success and 'id' in response:
            self.log(f"   Task ID: {response['id']}")
            self.log(f"   Task Status: {response.get('status', 'N/A')}")
            return response['id']
        return None

    def test_get_tasks(self):
        """Test getting user tasks"""
        success, response = self.run_test("Get Tasks", "GET", "tasks", 200)
        if success:
            self.log(f"   Found {len(response)} tasks")
        return success

    def test_get_task_details(self, task_id):
        """Test getting specific task details"""
        if not task_id:
            return False
        success, response = self.run_test(
            "Get Task Details",
            "GET",
            f"tasks/{task_id}",
            200
        )
        if success:
            self.log(f"   Task status: {response.get('status', 'N/A')}")
            self.log(f"   Steps count: {len(response.get('steps', []))}")
        return success

    def test_get_task_steps(self, task_id):
        """Test getting task steps"""
        if not task_id:
            return False
        return self.run_test("Get Task Steps", "GET", f"tasks/{task_id}/steps", 200)

    def test_logout(self):
        """Test logout"""
        return self.run_test("Logout", "POST", "auth/logout", 200)

    def test_invalid_credentials(self):
        """Test login with invalid credentials"""
        success, _ = self.run_test(
            "Invalid Login",
            "POST",
            "auth/login",
            401,
            data={"email": "invalid@test.com", "password": "wrongpass"}
        )
        return success

    def test_unauthorized_access(self):
        """Test accessing protected endpoint without auth"""
        # Clear session cookies
        self.session.cookies.clear()
        success, _ = self.run_test("Unauthorized Access", "GET", "auth/me", 401)
        return success

def main():
    print("🚀 Starting nexcon-emerge AI API Tests")
    print("=" * 50)
    
    tester = NexconAPITester()
    
    # Test sequence
    tests = [
        ("Health Check", tester.test_health_check),
        ("Root Endpoint", tester.test_root_endpoint),
        ("Admin Login", tester.test_admin_login),
        ("Get Current User", tester.test_auth_me),
        ("Agent Status", tester.test_agent_status),
        ("User Registration", tester.test_user_registration),
        ("User Login", tester.test_user_login),
        ("Get Current User (New User)", tester.test_auth_me),
        ("Get Tasks (Empty)", tester.test_get_tasks),
    ]
    
    # Run basic tests
    task_id = None
    for test_name, test_func in tests:
        try:
            if test_name == "Task Creation":
                task_id = test_func()
            else:
                test_func()
        except Exception as e:
            tester.log(f"❌ {test_name} failed with exception: {e}")
    
    # Test task creation and related endpoints
    try:
        tester.log("\n📝 Testing Task Management...")
        task_id = tester.test_task_creation()
        if task_id:
            # Wait a bit for task processing
            time.sleep(2)
            tester.test_get_task_details(task_id)
            tester.test_get_task_steps(task_id)
            tester.test_get_tasks()
    except Exception as e:
        tester.log(f"❌ Task management tests failed: {e}")
    
    # Test security
    try:
        tester.log("\n🔒 Testing Security...")
        tester.test_logout()
        tester.test_unauthorized_access()
        tester.test_invalid_credentials()
    except Exception as e:
        tester.log(f"❌ Security tests failed: {e}")

    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} passed")
    
    if tester.tests_passed == tester.tests_run:
        print("🎉 All tests passed!")
        return 0
    else:
        print(f"⚠️  {tester.tests_run - tester.tests_passed} tests failed")
        return 1

if __name__ == "__main__":
    sys.exit(main())