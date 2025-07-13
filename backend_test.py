#!/usr/bin/env python3
"""
Comprehensive Backend API Testing for Banking App
Tests all authentication, account management, and transaction endpoints
"""

import requests
import json
import time
from datetime import datetime

# Configuration
BASE_URL = "https://df84a661-c656-4ea4-8fcb-bee5628c50bc.preview.emergentagent.com/api"
HEADERS = {"Content-Type": "application/json"}

class BankingAPITester:
    def __init__(self):
        self.base_url = BASE_URL
        self.headers = HEADERS.copy()
        self.user1_token = None
        self.user2_token = None
        self.user1_email = None
        self.user2_email = None
        self.user1_account = None
        self.user2_account = None
        self.test_results = []
        
    def log_test(self, test_name, success, message, details=None):
        """Log test results"""
        result = {
            "test": test_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details
        }
        self.test_results.append(result)
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status}: {test_name} - {message}")
        if details and not success:
            print(f"   Details: {details}")
    
    def make_request(self, method, endpoint, data=None, auth_token=None):
        """Make HTTP request with proper error handling"""
        url = f"{self.base_url}{endpoint}"
        headers = self.headers.copy()
        
        if auth_token:
            headers["Authorization"] = f"Bearer {auth_token}"
        
        try:
            if method == "GET":
                response = requests.get(url, headers=headers, timeout=30)
            elif method == "POST":
                response = requests.post(url, headers=headers, json=data, timeout=30)
            elif method == "PUT":
                response = requests.put(url, headers=headers, json=data, timeout=30)
            elif method == "DELETE":
                response = requests.delete(url, headers=headers, timeout=30)
            
            return response
        except requests.exceptions.RequestException as e:
            print(f"Request failed: {method} {url} - {str(e)}")
            return None
    
    def test_user_registration(self):
        """Test user registration endpoint"""
        print("\n=== Testing User Registration ===")
        
        # Use timestamp to ensure unique emails
        timestamp = int(time.time())
        
        # Test User 1 Registration
        user1_data = {
            "email": f"alice.johnson.{timestamp}@email.com",
            "password": "SecurePass123!",
            "full_name": "Alice Johnson",
            "phone": "+1-555-0123"
        }
        
        response = self.make_request("POST", "/auth/register", user1_data)
        if response and response.status_code == 200:
            data = response.json()
            if "access_token" in data and "token_type" in data:
                self.user1_token = data["access_token"]
                self.user1_email = user1_data["email"]
                self.log_test("User 1 Registration", True, "Successfully registered Alice Johnson")
            else:
                self.log_test("User 1 Registration", False, "Missing token in response", data)
        else:
            error_msg = response.json() if response and response.text else "Connection failed"
            self.log_test("User 1 Registration", False, "Registration failed", error_msg)
        
        # Test User 2 Registration
        user2_data = {
            "email": f"bob.smith.{timestamp}@email.com",
            "password": "MyPassword456!",
            "full_name": "Bob Smith",
            "phone": "+1-555-0456"
        }
        
        response = self.make_request("POST", "/auth/register", user2_data)
        if response and response.status_code == 200:
            data = response.json()
            if "access_token" in data and "token_type" in data:
                self.user2_token = data["access_token"]
                self.user2_email = user2_data["email"]
                self.log_test("User 2 Registration", True, "Successfully registered Bob Smith")
            else:
                self.log_test("User 2 Registration", False, "Missing token in response", data)
        else:
            error_msg = response.json() if response and response.text else "Connection failed"
            self.log_test("User 2 Registration", False, "Registration failed", error_msg)
        
        # Test duplicate email registration
        response = self.make_request("POST", "/auth/register", user1_data)
        if response and response.status_code == 400:
            self.log_test("Duplicate Email Validation", True, "Correctly rejected duplicate email")
        else:
            self.log_test("Duplicate Email Validation", False, "Should reject duplicate email")
    
    def test_user_login(self):
        """Test user login endpoint"""
        print("\n=== Testing User Login ===")
        
        if not self.user1_email:
            self.log_test("Login Setup", False, "No user email available for login test")
            return
        
        # Test valid login
        login_data = {
            "email": self.user1_email,
            "password": "SecurePass123!"
        }
        
        response = self.make_request("POST", "/auth/login", login_data)
        if response and response.status_code == 200:
            data = response.json()
            if "access_token" in data:
                self.log_test("Valid Login", True, "Successfully logged in Alice")
            else:
                self.log_test("Valid Login", False, "Missing token in login response", data)
        else:
            error_msg = response.json() if response and response.text else "Connection failed"
            self.log_test("Valid Login", False, "Login failed", error_msg)
        
        # Test invalid password
        invalid_login = {
            "email": self.user1_email,
            "password": "WrongPassword"
        }
        
        response = self.make_request("POST", "/auth/login", invalid_login)
        if response and response.status_code == 401:
            self.log_test("Invalid Password", True, "Correctly rejected invalid password")
        else:
            self.log_test("Invalid Password", False, "Should reject invalid password")
        
        # Test non-existent user
        nonexistent_login = {
            "email": "nonexistent@email.com",
            "password": "SomePassword"
        }
        
        response = self.make_request("POST", "/auth/login", nonexistent_login)
        if response and response.status_code == 401:
            self.log_test("Non-existent User", True, "Correctly rejected non-existent user")
        else:
            self.log_test("Non-existent User", False, "Should reject non-existent user")
    
    def test_user_profile(self):
        """Test user profile retrieval"""
        print("\n=== Testing User Profile ===")
        
        if not self.user1_token:
            self.log_test("User Profile", False, "No auth token available")
            return
        
        response = self.make_request("GET", "/user/profile", auth_token=self.user1_token)
        if response and response.status_code == 200:
            data = response.json()
            required_fields = ["id", "email", "full_name", "created_at"]
            if all(field in data for field in required_fields):
                if data["email"] == "alice.johnson@email.com" and data["full_name"] == "Alice Johnson":
                    self.log_test("User Profile", True, "Successfully retrieved user profile")
                else:
                    self.log_test("User Profile", False, "Profile data mismatch", data)
            else:
                self.log_test("User Profile", False, "Missing required fields", data)
        else:
            error_msg = response.json() if response else "Connection failed"
            self.log_test("User Profile", False, "Profile retrieval failed", error_msg)
        
        # Test unauthorized access
        response = self.make_request("GET", "/user/profile")
        if response and response.status_code == 401:
            self.log_test("Profile Auth Required", True, "Correctly requires authentication")
        else:
            self.log_test("Profile Auth Required", False, "Should require authentication")
    
    def test_account_management(self):
        """Test account management endpoints"""
        print("\n=== Testing Account Management ===")
        
        if not self.user1_token:
            self.log_test("Account Management", False, "No auth token available")
            return
        
        # Test get account details
        response = self.make_request("GET", "/account", auth_token=self.user1_token)
        if response and response.status_code == 200:
            data = response.json()
            required_fields = ["id", "account_number", "balance", "currency", "created_at"]
            if all(field in data for field in required_fields):
                self.user1_account = data
                if data["balance"] == 1000.0 and data["currency"] == "USD":
                    self.log_test("Account Details", True, f"Account created with number {data['account_number']}")
                else:
                    self.log_test("Account Details", False, "Incorrect initial balance or currency", data)
            else:
                self.log_test("Account Details", False, "Missing required account fields", data)
        else:
            error_msg = response.json() if response else "Connection failed"
            self.log_test("Account Details", False, "Account retrieval failed", error_msg)
        
        # Test get account balance
        response = self.make_request("GET", "/account/balance", auth_token=self.user1_token)
        if response and response.status_code == 200:
            data = response.json()
            if "balance" in data and "currency" in data:
                if data["balance"] == 1000.0:
                    self.log_test("Account Balance", True, f"Balance: ${data['balance']}")
                else:
                    self.log_test("Account Balance", False, "Incorrect balance", data)
            else:
                self.log_test("Account Balance", False, "Missing balance fields", data)
        else:
            error_msg = response.json() if response else "Connection failed"
            self.log_test("Account Balance", False, "Balance retrieval failed", error_msg)
        
        # Get User 2 account details
        if self.user2_token:
            response = self.make_request("GET", "/account", auth_token=self.user2_token)
            if response and response.status_code == 200:
                self.user2_account = response.json()
                self.log_test("User 2 Account", True, f"User 2 account: {self.user2_account['account_number']}")
            else:
                self.log_test("User 2 Account", False, "Failed to get User 2 account")
    
    def test_money_transfer(self):
        """Test money transfer functionality"""
        print("\n=== Testing Money Transfer ===")
        
        if not all([self.user1_token, self.user2_token, self.user1_account, self.user2_account]):
            self.log_test("Money Transfer Setup", False, "Missing required data for transfer test")
            return
        
        # Test valid transfer
        transfer_data = {
            "to_account_number": self.user2_account["account_number"],
            "amount": 250.0,
            "description": "Payment for services"
        }
        
        response = self.make_request("POST", "/transactions/transfer", transfer_data, self.user1_token)
        if response and response.status_code == 200:
            data = response.json()
            if "message" in data and "reference_id" in data:
                self.log_test("Valid Transfer", True, f"Transfer successful: {data['message']}")
                
                # Verify balances after transfer
                time.sleep(1)  # Brief delay for consistency
                
                # Check sender balance
                response = self.make_request("GET", "/account/balance", auth_token=self.user1_token)
                if response and response.status_code == 200:
                    balance = response.json()["balance"]
                    if balance == 750.0:  # 1000 - 250
                        self.log_test("Sender Balance Update", True, f"Sender balance: ${balance}")
                    else:
                        self.log_test("Sender Balance Update", False, f"Expected $750, got ${balance}")
                
                # Check receiver balance
                response = self.make_request("GET", "/account/balance", auth_token=self.user2_token)
                if response and response.status_code == 200:
                    balance = response.json()["balance"]
                    if balance == 1250.0:  # 1000 + 250
                        self.log_test("Receiver Balance Update", True, f"Receiver balance: ${balance}")
                    else:
                        self.log_test("Receiver Balance Update", False, f"Expected $1250, got ${balance}")
            else:
                self.log_test("Valid Transfer", False, "Missing response fields", data)
        else:
            error_msg = response.json() if response else "Connection failed"
            self.log_test("Valid Transfer", False, "Transfer failed", error_msg)
        
        # Test insufficient balance
        insufficient_transfer = {
            "to_account_number": self.user2_account["account_number"],
            "amount": 1000.0,  # More than current balance
            "description": "Large payment"
        }
        
        response = self.make_request("POST", "/transactions/transfer", insufficient_transfer, self.user1_token)
        if response and response.status_code == 400:
            self.log_test("Insufficient Balance", True, "Correctly rejected insufficient balance")
        else:
            self.log_test("Insufficient Balance", False, "Should reject insufficient balance")
        
        # Test invalid account number
        invalid_transfer = {
            "to_account_number": "INVALID123",
            "amount": 50.0,
            "description": "Invalid transfer"
        }
        
        response = self.make_request("POST", "/transactions/transfer", invalid_transfer, self.user1_token)
        if response and response.status_code == 404:
            self.log_test("Invalid Account", True, "Correctly rejected invalid account")
        else:
            self.log_test("Invalid Account", False, "Should reject invalid account")
        
        # Test negative amount
        negative_transfer = {
            "to_account_number": self.user2_account["account_number"],
            "amount": -50.0,
            "description": "Negative transfer"
        }
        
        response = self.make_request("POST", "/transactions/transfer", negative_transfer, self.user1_token)
        if response and response.status_code == 400:
            self.log_test("Negative Amount", True, "Correctly rejected negative amount")
        else:
            self.log_test("Negative Amount", False, "Should reject negative amount")
    
    def test_deposit_withdrawal(self):
        """Test deposit and withdrawal functionality"""
        print("\n=== Testing Deposit and Withdrawal ===")
        
        if not self.user1_token:
            self.log_test("Deposit/Withdrawal Setup", False, "No auth token available")
            return
        
        # Get initial balance
        response = self.make_request("GET", "/account/balance", auth_token=self.user1_token)
        initial_balance = response.json()["balance"] if response and response.status_code == 200 else 0
        
        # Test deposit
        response = self.make_request("POST", "/transactions/deposit?amount=200.0&description=Salary deposit", None, self.user1_token)
        
        if response and response.status_code == 200:
            data = response.json()
            if "message" in data and "reference_id" in data:
                self.log_test("Valid Deposit", True, f"Deposit successful: {data['message']}")
                
                # Verify balance after deposit
                time.sleep(1)
                response = self.make_request("GET", "/account/balance", auth_token=self.user1_token)
                if response and response.status_code == 200:
                    new_balance = response.json()["balance"]
                    expected_balance = initial_balance + 200.0
                    if new_balance == expected_balance:
                        self.log_test("Deposit Balance Update", True, f"Balance after deposit: ${new_balance}")
                    else:
                        self.log_test("Deposit Balance Update", False, f"Expected ${expected_balance}, got ${new_balance}")
            else:
                self.log_test("Valid Deposit", False, "Missing response fields", data)
        else:
            error_msg = response.json() if response else "Connection failed"
            self.log_test("Valid Deposit", False, "Deposit failed", error_msg)
        
        # Test negative deposit
        response = self.make_request("POST", "/transactions/deposit?amount=-100.0&description=Invalid deposit", None, self.user1_token)
        
        if response and response.status_code == 400:
            self.log_test("Negative Deposit", True, "Correctly rejected negative deposit")
        else:
            self.log_test("Negative Deposit", False, "Should reject negative deposit")
        
        # Get current balance for withdrawal test
        response = self.make_request("GET", "/account/balance", auth_token=self.user1_token)
        current_balance = response.json()["balance"] if response and response.status_code == 200 else 0
        
        # Test valid withdrawal
        response = self.make_request("POST", "/transactions/withdraw?amount=100.0&description=ATM withdrawal", None, self.user1_token)
        
        if response and response.status_code == 200:
            data = response.json()
            if "message" in data and "reference_id" in data:
                self.log_test("Valid Withdrawal", True, f"Withdrawal successful: {data['message']}")
                
                # Verify balance after withdrawal
                time.sleep(1)
                response = self.make_request("GET", "/account/balance", auth_token=self.user1_token)
                if response and response.status_code == 200:
                    new_balance = response.json()["balance"]
                    expected_balance = current_balance - 100.0
                    if new_balance == expected_balance:
                        self.log_test("Withdrawal Balance Update", True, f"Balance after withdrawal: ${new_balance}")
                    else:
                        self.log_test("Withdrawal Balance Update", False, f"Expected ${expected_balance}, got ${new_balance}")
            else:
                self.log_test("Valid Withdrawal", False, "Missing response fields", data)
        else:
            error_msg = response.json() if response else "Connection failed"
            self.log_test("Valid Withdrawal", False, "Withdrawal failed", error_msg)
        
        # Test withdrawal with insufficient balance
        response = self.make_request("POST", "/transactions/withdraw?amount=10000.0&description=Large withdrawal", None, self.user1_token)
        
        if response and response.status_code == 400:
            self.log_test("Insufficient Balance Withdrawal", True, "Correctly rejected insufficient balance")
        else:
            self.log_test("Insufficient Balance Withdrawal", False, "Should reject insufficient balance")
        
        # Test negative withdrawal
        response = self.make_request("POST", "/transactions/withdraw?amount=-50.0&description=Invalid withdrawal", None, self.user1_token)
        
        if response and response.status_code == 400:
            self.log_test("Negative Withdrawal", True, "Correctly rejected negative withdrawal")
        else:
            self.log_test("Negative Withdrawal", False, "Should reject negative withdrawal")
    
    def test_transaction_history(self):
        """Test transaction history retrieval"""
        print("\n=== Testing Transaction History ===")
        
        if not self.user1_token:
            self.log_test("Transaction History Setup", False, "No auth token available")
            return
        
        # Get transaction history
        response = self.make_request("GET", "/transactions", auth_token=self.user1_token)
        
        if response and response.status_code == 200:
            transactions = response.json()
            if isinstance(transactions, list):
                if len(transactions) > 0:
                    # Verify transaction structure
                    first_transaction = transactions[0]
                    required_fields = ["id", "amount", "transaction_type", "description", "status", "created_at", "reference_id"]
                    
                    if all(field in first_transaction for field in required_fields):
                        self.log_test("Transaction History", True, f"Retrieved {len(transactions)} transactions")
                        
                        # Verify transaction types
                        transaction_types = set(t["transaction_type"] for t in transactions)
                        expected_types = {"transfer", "deposit", "withdrawal"}
                        
                        if transaction_types.intersection(expected_types):
                            self.log_test("Transaction Types", True, f"Found transaction types: {transaction_types}")
                        else:
                            self.log_test("Transaction Types", False, f"Unexpected transaction types: {transaction_types}")
                        
                        # Verify transactions are sorted by date (newest first)
                        if len(transactions) > 1:
                            dates = [t["created_at"] for t in transactions]
                            is_sorted = all(dates[i] >= dates[i+1] for i in range(len(dates)-1))
                            if is_sorted:
                                self.log_test("Transaction Sorting", True, "Transactions properly sorted by date")
                            else:
                                self.log_test("Transaction Sorting", False, "Transactions not sorted correctly")
                    else:
                        self.log_test("Transaction History", False, "Missing required transaction fields", first_transaction)
                else:
                    self.log_test("Transaction History", True, "No transactions found (expected for new account)")
            else:
                self.log_test("Transaction History", False, "Response is not a list", transactions)
        else:
            error_msg = response.json() if response else "Connection failed"
            self.log_test("Transaction History", False, "Transaction history retrieval failed", error_msg)
        
        # Test unauthorized access
        response = self.make_request("GET", "/transactions")
        if response and response.status_code == 401:
            self.log_test("Transaction Auth Required", True, "Correctly requires authentication")
        else:
            self.log_test("Transaction Auth Required", False, "Should require authentication")
    
    def test_api_health(self):
        """Test API health endpoint"""
        print("\n=== Testing API Health ===")
        
        response = self.make_request("GET", "/")
        if response and response.status_code == 200:
            data = response.json()
            if "message" in data:
                self.log_test("API Health", True, f"API is running: {data['message']}")
            else:
                self.log_test("API Health", False, "Missing message in health response", data)
        else:
            self.log_test("API Health", False, "Health check failed")
    
    def run_all_tests(self):
        """Run all tests in sequence"""
        print(f"🚀 Starting Banking API Tests")
        print(f"📍 Base URL: {self.base_url}")
        print("=" * 60)
        
        # Run tests in logical order
        self.test_api_health()
        self.test_user_registration()
        self.test_user_login()
        self.test_user_profile()
        self.test_account_management()
        self.test_money_transfer()
        self.test_deposit_withdrawal()
        self.test_transaction_history()
        
        # Print summary
        self.print_summary()
    
    def print_summary(self):
        """Print test summary"""
        print("\n" + "=" * 60)
        print("📊 TEST SUMMARY")
        print("=" * 60)
        
        total_tests = len(self.test_results)
        passed_tests = sum(1 for result in self.test_results if result["success"])
        failed_tests = total_tests - passed_tests
        
        print(f"Total Tests: {total_tests}")
        print(f"✅ Passed: {passed_tests}")
        print(f"❌ Failed: {failed_tests}")
        print(f"Success Rate: {(passed_tests/total_tests)*100:.1f}%")
        
        if failed_tests > 0:
            print(f"\n🔍 FAILED TESTS:")
            for result in self.test_results:
                if not result["success"]:
                    print(f"   ❌ {result['test']}: {result['message']}")
        
        print("\n" + "=" * 60)

if __name__ == "__main__":
    tester = BankingAPITester()
    tester.run_all_tests()