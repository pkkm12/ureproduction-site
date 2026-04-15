import requests
import sys
import json
import time
import os
from datetime import datetime

class TrapBeatAPITester:
    def __init__(self, base_url="https://trap-beat-generator-1.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.tests_run = 0
        self.tests_passed = 0
        self.generated_beat_ids = []
        self.uploaded_samples = []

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
            timeout=60  # Beat generation can take time
        )
        if success and 'id' in response:
            self.generated_beat_ids.append(response['id'])
            print(f"   Generated beat ID: {response['id']}")
            print(f"   BPM: {response.get('bpm')}, Duration: {response.get('duration')}s, Style: {response.get('style')}")
            print(f"   Key: {response.get('key')}, Scale: {response.get('scale')}")
            print(f"   Waveform data points: {len(response.get('waveform_data', []))}")
            print(f"   Stems: {response.get('stems', [])}")
        return success, response

    def test_generate_beat_custom(self):
        """Test beat generation with custom parameters"""
        success, response = self.run_test(
            "Generate Beat (Custom)",
            "POST",
            "beats/generate",
            200,
            data={"bpm": 120, "duration": 120, "style": "melodic_trap", "key": "A", "scale": "minor_pentatonic"},
            timeout=60
        )
        if success and 'id' in response:
            self.generated_beat_ids.append(response['id'])
            print(f"   Generated beat ID: {response['id']}")
            # Verify custom parameters were used
            if (response.get('bpm') == 120 and response.get('duration') == 120 and 
                response.get('style') == 'melodic_trap' and response.get('key') == 'A' and 
                response.get('scale') == 'minor_pentatonic'):
                print("   ✅ Custom parameters correctly applied")
            else:
                print("   ⚠️  Custom parameters may not have been applied correctly")
                print(f"   Expected: bpm=120, duration=120, style=melodic_trap, key=A, scale=minor_pentatonic")
                print(f"   Got: bpm={response.get('bpm')}, duration={response.get('duration')}, style={response.get('style')}, key={response.get('key')}, scale={response.get('scale')}")
        return success, response

    def test_generate_beat_edge_cases(self):
        """Test beat generation with edge case parameters"""
        test_cases = [
            {"bpm": 60, "duration": 60, "style": "aggressive_trap", "key": "C", "scale": "minor"},  # Min values
            {"bpm": 200, "duration": 240, "style": "drill", "key": "B", "scale": "phrygian"},    # Max values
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

    def test_sample_upload(self):
        """Test sample upload functionality"""
        # Create a minimal WAV file for testing
        import wave
        import numpy as np
        
        # Generate a simple test WAV file
        sample_rate = 44100
        duration = 0.1  # 100ms
        frequency = 440  # A4 note
        
        t = np.linspace(0, duration, int(sample_rate * duration), False)
        audio_data = np.sin(2 * np.pi * frequency * t)
        audio_data = (audio_data * 32767).astype(np.int16)
        
        # Save to temporary file
        test_file_path = "/tmp/test_kick.wav"
        with wave.open(test_file_path, 'w') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_data.tobytes())
        
        # Test upload
        url = f"{self.api_url}/samples/upload"
        print(f"\n🔍 Testing Sample Upload...")
        print(f"   URL: {url}")
        
        try:
            with open(test_file_path, 'rb') as f:
                files = {'file': ('test_kick.wav', f, 'audio/wav')}
                data = {'sample_type': 'kick'}
                response = requests.post(url, files=files, data=data, timeout=30)
            
            self.tests_run += 1
            
            if response.status_code == 200:
                self.tests_passed += 1
                print(f"✅ Passed - Sample uploaded successfully")
                response_data = response.json()
                print(f"   Response: {response_data}")
                self.uploaded_samples.append('kick')
                return True, response_data
            else:
                print(f"❌ Failed - Status: {response.status_code}")
                try:
                    error_data = response.json()
                    print(f"   Error: {error_data}")
                except:
                    print(f"   Error text: {response.text}")
                return False, {}
                
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False, {}
        finally:
            # Clean up test file
            if os.path.exists(test_file_path):
                os.remove(test_file_path)

    def test_list_samples(self):
        """Test listing samples"""
        success, response = self.run_test(
            "List Samples",
            "GET",
            "samples",
            200
        )
        if success:
            print(f"   Found {len(response)} sample types")
            for sample in response:
                print(f"   - {sample.get('type')}: {'loaded' if sample.get('loaded') else 'not loaded'}")
        return success, response

    def test_delete_sample(self):
        """Test deleting a sample"""
        if not self.uploaded_samples:
            print("❌ No uploaded samples to delete")
            return False
            
        sample_type = self.uploaded_samples[0]
        success, response = self.run_test(
            f"Delete Sample ({sample_type})",
            "DELETE",
            f"samples/{sample_type}",
            200
        )
        if success:
            self.uploaded_samples.remove(sample_type)
        return success

    def test_get_beat_stem(self, beat_id):
        """Test downloading beat stem"""
        if not beat_id:
            print("❌ No beat ID provided for stem test")
            return False
            
        # Test downloading drums stem
        url = f"{self.api_url}/beats/{beat_id}/stem/drums"
        print(f"\n🔍 Testing Get Beat Stem (drums)...")
        print(f"   URL: {url}")
        
        try:
            response = requests.get(url, timeout=30)
            self.tests_run += 1
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '')
                content_length = len(response.content)
                
                if 'audio' in content_type and content_length > 1000:
                    self.tests_passed += 1
                    print(f"✅ Passed - Stem file downloaded")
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

    def test_get_beat_info(self, beat_id):
        """Test downloading beat info JSON"""
        if not beat_id:
            print("❌ No beat ID provided for info test")
            return False
            
        success, response = self.run_test(
            "Get Beat Info",
            "GET",
            f"beats/{beat_id}/info",
            200
        )
        if success:
            print(f"   Info contains: {list(response.keys()) if isinstance(response, dict) else 'Non-dict response'}")
        return success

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
            ("POST", "beats/generate", 422, {"duration": 500}),  # Invalid duration
            ("POST", "beats/generate", 422, {"style": "invalid_style"}),  # Invalid style
            ("DELETE", "samples/invalid_type", 400, None),  # Invalid sample type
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
    print("🎵 TRAP STUDIO PRO API TESTING")
    print("=" * 50)
    
    tester = TrapBeatAPITester()
    
    # Test sequence
    print("\n📡 Testing API connectivity...")
    tester.test_root_endpoint()
    
    print("\n📁 Testing sample management...")
    tester.test_list_samples()
    tester.test_sample_upload()
    tester.test_list_samples()  # Check after upload
    
    print("\n🎛️ Testing beat generation...")
    tester.test_generate_beat_default()
    time.sleep(2)  # Brief pause between generations
    
    tester.test_generate_beat_custom()
    time.sleep(2)
    
    tester.test_generate_beat_edge_cases()
    
    print("\n📋 Testing beat listing...")
    tester.test_get_beats_list()
    
    print("\n🎵 Testing audio/stem downloads...")
    if tester.generated_beat_ids:
        beat_id = tester.generated_beat_ids[0]
        tester.test_get_beat_audio(beat_id)
        tester.test_get_beat_stem(beat_id)
        tester.test_get_beat_info(beat_id)
    
    print("\n🗑️ Testing deletion...")
    if tester.uploaded_samples:
        tester.test_delete_sample()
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