import requests
import sys
import json
import time
from datetime import datetime

class TrapBeatAPITester:
    def __init__(self, base_url="https://trap-beat-generator-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.generated_beat_ids = []

    def run_test(self, name, method, endpoint, expected_status, data=None, timeout=30):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, timeout=timeout)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=timeout)
            elif method == 'DELETE':
                response = requests.delete(url, headers=headers, timeout=timeout)

            success = response.status_code == expected_status
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    return True, response_data
                except:
                    return True, {}
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error text: {response.text}")
                return False, {}

        except requests.exceptions.Timeout:
            print(f"❌ Failed - Request timeout after {timeout}s")
            return False, {}
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}

    def test_root_endpoint(self):
        """Test API root endpoint"""
        return self.run_test("API Root", "GET", "", 200)

    def test_generate_beat_default(self):
        """Test beat generation with default parameters"""
        success, response = self.run_test(
            "Generate Beat (Default)",
            "POST",
            "beats/generate",
            200,
            data={},
            timeout=60  # AI generation can take time
        )
        if success and 'id' in response:
            self.generated_beat_ids.append(response['id'])
            print(f"   Generated beat ID: {response['id']}")
            print(f"   BPM: {response.get('bpm')}, Duration: {response.get('duration')}s, Mood: {response.get('mood')}")
            print(f"   Waveform data points: {len(response.get('waveform_data', []))}")
        return success, response

    def test_generate_beat_custom(self):
        """Test beat generation with custom parameters"""
        success, response = self.run_test(
            "Generate Beat (Custom)",
            "POST",
            "beats/generate",
            200,
            data={"bpm": 120, "duration": 16, "mood": "melodic"},
            timeout=60
        )
        if success and 'id' in response:
            self.generated_beat_ids.append(response['id'])
            print(f"   Generated beat ID: {response['id']}")
            # Verify custom parameters were used
            if response.get('bpm') == 120 and response.get('duration') == 16 and response.get('mood') == 'melodic':
                print("   ✅ Custom parameters correctly applied")
            else:
                print("   ⚠️  Custom parameters may not have been applied correctly")
        return success, response

    def test_generate_beat_edge_cases(self):
        """Test beat generation with edge case parameters"""
        test_cases = [
            {"bpm": 60, "duration": 4, "mood": "aggressive"},  # Min values
            {"bpm": 200, "duration": 60, "mood": "chill"},    # Max values
        ]
        
        all_passed = True
        for i, params in enumerate(test_cases):
            success, response = self.run_test(
                f"Generate Beat (Edge Case {i+1})",
                "POST",
                "beats/generate",
                200,
                data=params,
                timeout=60
            )
            if success and 'id' in response:
                self.generated_beat_ids.append(response['id'])
            all_passed = all_passed and success
        
        return all_passed

    def test_get_beats_list(self):
        """Test getting list of all beats"""
        success, response = self.run_test(
            "Get Beats List",
            "GET",
            "beats",
            200
        )
        if success:
            beats_count = len(response) if isinstance(response, list) else 0
            print(f"   Found {beats_count} beats in database")
            if beats_count > 0:
                print(f"   Sample beat: {response[0].get('filename', 'N/A')}")
        return success, response

    def test_get_beat_audio(self, beat_id):
        """Test downloading beat audio file"""
        if not beat_id:
            print("❌ No beat ID provided for audio test")
            return False
            
        url = f"{self.api_url}/beats/{beat_id}/audio"
        print(f"\n🔍 Testing Get Beat Audio...")
        print(f"   URL: {url}")
        
        try:
            response = requests.get(url, timeout=30)
            self.tests_run += 1
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '')
                content_length = len(response.content)
                
                if 'audio' in content_type and content_length > 1000:  # Basic audio file validation
                    self.tests_passed += 1
                    print(f"✅ Passed - Audio file downloaded")
                    print(f"   Content-Type: {content_type}")
                    print(f"   File size: {content_length} bytes")
                    return True
                else:
                    print(f"❌ Failed - Invalid audio response")
                    print(f"   Content-Type: {content_type}, Size: {content_length}")
                    return False
            else:
                print(f"❌ Failed - Status: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False

    def test_delete_beat(self, beat_id):
        """Test deleting a beat"""
        if not beat_id:
            print("❌ No beat ID provided for delete test")
            return False
            
        success, response = self.run_test(
            "Delete Beat",
            "DELETE",
            f"beats/{beat_id}",
            200
        )
        return success

    def test_invalid_endpoints(self):
        """Test error handling for invalid endpoints"""
        test_cases = [
            ("GET", "beats/nonexistent-id/audio", 404, None),
            ("DELETE", "beats/nonexistent-id", 404, None),
            ("POST", "beats/generate", 422, {"bpm": 300}),  # Invalid BPM
            ("POST", "beats/generate", 422, {"duration": 100}),  # Invalid duration
        ]
        
        all_passed = True
        for method, endpoint, expected_status, data in test_cases:
            success, _ = self.run_test(
                f"Error Handling ({method} {endpoint})",
                method,
                endpoint,
                expected_status,
                data=data
            )
            all_passed = all_passed and success
        
        return all_passed

def main():
    print("🎵 TRAP BEAT GENERATOR API TESTING")
    print("=" * 50)
    
    tester = TrapBeatAPITester()
    
    # Test sequence
    print("\n📡 Testing API connectivity...")
    tester.test_root_endpoint()
    
    print("\n🎛️ Testing beat generation...")
    tester.test_generate_beat_default()
    time.sleep(2)  # Brief pause between generations
    
    tester.test_generate_beat_custom()
    time.sleep(2)
    
    tester.test_generate_beat_edge_cases()
    
    print("\n📋 Testing beat listing...")
    tester.test_get_beats_list()
    
    print("\n🎵 Testing audio download...")
    if tester.generated_beat_ids:
        tester.test_get_beat_audio(tester.generated_beat_ids[0])
    
    print("\n🗑️ Testing beat deletion...")
    if tester.generated_beat_ids:
        # Delete one beat to test deletion
        tester.test_delete_beat(tester.generated_beat_ids[-1])
    
    print("\n❌ Testing error handling...")
    tester.test_invalid_endpoints()
    
    # Final results
    print("\n" + "=" * 50)
    print(f"📊 FINAL RESULTS")
    print(f"Tests run: {tester.tests_run}")
    print(f"Tests passed: {tester.tests_passed}")
    print(f"Success rate: {(tester.tests_passed/tester.tests_run*100):.1f}%")
    
    if tester.generated_beat_ids:
        print(f"Generated beat IDs: {tester.generated_beat_ids}")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())