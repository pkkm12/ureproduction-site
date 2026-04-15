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
        
        # v4.0 features - 13 sample types + presets + pro mode + variations
        self.all_sample_types = [
            'melody', 'counter_melody', 'arp', 'pad', 'chords',  # MELODIQUES
            'kick', 'snare', 'clap', 'hihat', 'openhat', 'perc',  # DRUMS  
            'bass808', 'fx'  # BASS & FX
        ]
        
        # v4.0 artist presets
        self.expected_presets = ['metro_boomin', 'travis_scott', 'lil_baby', 'central_cee', 'southside']
        
        # v4.0 all 6 styles including trap_classic
        self.all_styles = ['dark_trap', 'melodic_trap', 'aggressive_trap', 'sad_piano_trap', 'drill', 'trap_classic']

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
            print(f"   AI Enhanced: {response.get('info', {}).get('ai_enhanced', False)}")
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

    def test_generate_beat_with_seed(self):
        """Test beat generation with seed parameter for reproducibility"""
        test_seed = 12345
        success1, response1 = self.run_test(
            "Generate Beat (With Seed - First)",
            "POST",
            "beats/generate",
            200,
            data={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor", "seed": test_seed},
            timeout=60
        )
        
        time.sleep(2)  # Brief pause
        
        success2, response2 = self.run_test(
            "Generate Beat (With Seed - Second)",
            "POST",
            "beats/generate",
            200,
            data={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor", "seed": test_seed},
            timeout=60
        )
        
        if success1 and success2:
            self.generated_beat_ids.extend([response1.get('id'), response2.get('id')])
            # Check if waveforms are similar (reproducibility test)
            wf1 = response1.get('waveform_data', [])
            wf2 = response2.get('waveform_data', [])
            if len(wf1) == len(wf2) and len(wf1) > 0:
                # Calculate similarity (should be very high for same seed)
                diff_count = sum(1 for a, b in zip(wf1, wf2) if abs(a - b) > 0.01)
                similarity = (len(wf1) - diff_count) / len(wf1) * 100
                print(f"   Waveform similarity: {similarity:.1f}% (should be >95% for same seed)")
                if similarity > 95:
                    print("   ✅ Seed reproducibility working correctly")
                else:
                    print("   ⚠️  Seed may not be providing consistent results")
            else:
                print("   ⚠️  Cannot compare waveforms - different lengths or empty")
        
        return success1 and success2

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

    def test_sample_upload_multiple_types(self):
        """Test sample upload for multiple sample types"""
        import wave
        import numpy as np
        
        # Test uploading samples for different categories
        test_types = ['melody', 'kick', 'bass808']  # One from each category
        
        all_success = True
        for sample_type in test_types:
            # Generate a simple test WAV file
            sample_rate = 44100
            duration = 0.1  # 100ms
            frequency = 440  # A4 note
            
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            audio_data = np.sin(2 * np.pi * frequency * t)
            audio_data = (audio_data * 32767).astype(np.int16)
            
            # Save to temporary file
            test_file_path = f"/tmp/test_{sample_type}.wav"
            with wave.open(test_file_path, 'w') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
            
            # Test upload
            url = f"{self.api_url}/samples/upload"
            print(f"\n🔍 Testing Sample Upload ({sample_type})...")
            print(f"   URL: {url}")
            
            try:
                with open(test_file_path, 'rb') as f:
                    files = {'file': (f'test_{sample_type}.wav', f, 'audio/wav')}
                    data = {'sample_type': sample_type}
                    response = requests.post(url, files=files, data=data, timeout=30)
                
                self.tests_run += 1
                
                if response.status_code == 200:
                    self.tests_passed += 1
                    print(f"✅ Passed - {sample_type} uploaded successfully")
                    response_data = response.json()
                    print(f"   Response: {response_data}")
                    self.uploaded_samples.append(sample_type)
                else:
                    print(f"❌ Failed - Status: {response.status_code}")
                    all_success = False
                    try:
                        error_data = response.json()
                        print(f"   Error: {error_data}")
                    except:
                        print(f"   Error text: {response.text}")
                        
            except Exception as e:
                print(f"❌ Failed - Error: {str(e)}")
                all_success = False
            finally:
                # Clean up test file
                if os.path.exists(test_file_path):
                    os.remove(test_file_path)
        
        return all_success

    def test_get_presets_v4(self):
        """Test GET /api/presets endpoint (v4.0 feature)"""
        success, response = self.run_test(
            "Get Artist Presets (v4.0)",
            "GET",
            "presets",
            200
        )
        if success:
            print(f"   Found presets: {list(response.keys()) if isinstance(response, dict) else 'Invalid response'}")
            
            # Check if all 5 expected presets are present
            if isinstance(response, dict):
                found_presets = list(response.keys())
                missing_presets = [p for p in self.expected_presets if p not in found_presets]
                extra_presets = [p for p in found_presets if p not in self.expected_presets]
                
                if not missing_presets and not extra_presets:
                    print("   ✅ All 5 artist presets present and correct")
                    
                    # Check preset structure
                    for preset_name, preset_data in response.items():
                        if all(key in preset_data for key in ['style', 'bpm', 'key', 'scale', 'desc']):
                            print(f"   ✅ {preset_name}: {preset_data['style']}, {preset_data['bpm']}bpm, {preset_data['key']} {preset_data['scale']}")
                        else:
                            print(f"   ⚠️  {preset_name}: Missing required fields")
                else:
                    if missing_presets:
                        print(f"   ⚠️  Missing presets: {missing_presets}")
                    if extra_presets:
                        print(f"   ⚠️  Extra presets: {extra_presets}")
            else:
                print("   ❌ Response is not a dictionary")
                
        return success, response

    def test_generate_beat_with_preset(self):
        """Test beat generation with artist preset (v4.0 feature)"""
        test_preset = "metro_boomin"
        success, response = self.run_test(
            f"Generate Beat with Preset ({test_preset})",
            "POST",
            "beats/generate",
            200,
            data={"preset": test_preset, "bpm": 140, "duration": 60},
            timeout=60
        )
        if success and 'id' in response:
            self.generated_beat_ids.append(response['id'])
            print(f"   Generated beat ID: {response['id']}")
            
            # Check if preset was applied
            if response.get('info', {}).get('preset') == test_preset:
                print(f"   ✅ Preset {test_preset} correctly applied")
                print(f"   Style: {response.get('style')}, BPM: {response.get('bpm')}")
            else:
                print(f"   ⚠️  Preset may not have been applied correctly")
                print(f"   Expected preset: {test_preset}, Got: {response.get('info', {}).get('preset')}")
        return success, response

    def test_generate_beat_pro_mode(self):
        """Test beat generation with PRO mode (v4.0 feature)"""
        success, response = self.run_test(
            "Generate Beat with PRO Mode",
            "POST",
            "beats/generate",
            200,
            data={"mode": "pro", "bpm": 140, "duration": 60, "style": "dark_trap"},
            timeout=60
        )
        if success and 'id' in response:
            self.generated_beat_ids.append(response['id'])
            print(f"   Generated beat ID: {response['id']}")
            
            # Check if PRO mode was applied
            if response.get('info', {}).get('mode') == "pro":
                print("   ✅ PRO mode correctly applied")
            else:
                print("   ⚠️  PRO mode may not have been applied correctly")
                print(f"   Expected mode: pro, Got: {response.get('info', {}).get('mode')}")
        return success, response

    def test_generate_beat_variation(self):
        """Test beat variation generation (v4.0 feature)"""
        if not self.generated_beat_ids:
            print("❌ No existing beat to create variation from")
            return False
            
        original_beat_id = self.generated_beat_ids[0]
        success, response = self.run_test(
            f"Generate Beat Variation",
            "POST",
            f"beats/{original_beat_id}/variation",
            200,
            timeout=60
        )
        if success and 'id' in response:
            self.generated_beat_ids.append(response['id'])
            print(f"   Generated variation beat ID: {response['id']}")
            print(f"   Original beat ID: {original_beat_id}")
            
            # Verify it's a different beat but with similar parameters
            if response['id'] != original_beat_id:
                print("   ✅ Variation has different ID (new beat created)")
            else:
                print("   ⚠️  Variation has same ID as original")
        return success, response

    def test_all_styles_v4(self):
        """Test all 6 styles including trap_classic (v4.0 feature)"""
        all_passed = True
        for style in self.all_styles:
            success, response = self.run_test(
                f"Generate Beat with Style ({style})",
                "POST",
                "beats/generate",
                200,
                data={"style": style, "bpm": 140, "duration": 60},
                timeout=60
            )
            if success and 'id' in response:
                self.generated_beat_ids.append(response['id'])
                if response.get('style') == style:
                    print(f"   ✅ Style {style} correctly applied")
                else:
                    print(f"   ⚠️  Style may not have been applied correctly for {style}")
            all_passed = all_passed and success
            time.sleep(1)  # Brief pause between generations
        
        return all_passed

    def test_multi_sample_upload(self):
        """Test multi-sample upload support (v4.0 feature)"""
        import wave
        import numpy as np
        
        # Test uploading multiple samples for the same type
        sample_type = 'kick'
        
        all_success = True
        for i in range(3):  # Upload 3 kick samples
            # Generate a simple test WAV file with different frequency
            sample_rate = 44100
            duration = 0.1  # 100ms
            frequency = 440 + (i * 100)  # Different frequency for each sample
            
            t = np.linspace(0, duration, int(sample_rate * duration), False)
            audio_data = np.sin(2 * np.pi * frequency * t)
            audio_data = (audio_data * 32767).astype(np.int16)
            
            # Save to temporary file
            test_file_path = f"/tmp/test_{sample_type}_{i+1}.wav"
            with wave.open(test_file_path, 'w') as wav_file:
                wav_file.setnchannels(1)
                wav_file.setsampwidth(2)
                wav_file.setframerate(sample_rate)
                wav_file.writeframes(audio_data.tobytes())
            
            # Test upload
            url = f"{self.api_url}/samples/upload"
            print(f"\n🔍 Testing Multi-Sample Upload ({sample_type} #{i+1})...")
            print(f"   URL: {url}")
            
            try:
                with open(test_file_path, 'rb') as f:
                    files = {'file': (f'test_{sample_type}_{i+1}.wav', f, 'audio/wav')}
                    data = {'sample_type': sample_type}
                    response = requests.post(url, files=files, data=data, timeout=30)
                
                self.tests_run += 1
                
                if response.status_code == 200:
                    self.tests_passed += 1
                    response_data = response.json()
                    print(f"✅ Passed - {sample_type} #{i+1} uploaded successfully")
                    print(f"   Count: {response_data.get('count', 'N/A')}")
                    
                    # Check if count is increasing
                    expected_count = i + 1
                    if response_data.get('count') == expected_count:
                        print(f"   ✅ Count correctly shows {expected_count}")
                    else:
                        print(f"   ⚠️  Expected count {expected_count}, got {response_data.get('count')}")
                else:
                    print(f"❌ Failed - Status: {response.status_code}")
                    all_success = False
                    
            except Exception as e:
                print(f"❌ Failed - Error: {str(e)}")
                all_success = False
            finally:
                # Clean up test file
                if os.path.exists(test_file_path):
                    os.remove(test_file_path)
        
        # Mark this type as uploaded for cleanup
        if sample_type not in self.uploaded_samples:
            self.uploaded_samples.append(sample_type)
        
        return all_success

    def test_list_samples_with_count_v4(self):
        """Test listing samples with count field (v4.0 feature)"""
        success, response = self.run_test(
            "List Samples with Count Field (v4.0)",
            "GET",
            "samples",
            200
        )
        if success:
            print(f"   Found {len(response)} sample types")
            
            # Check for count field in response
            samples_with_count = [s for s in response if 'count' in s]
            if len(samples_with_count) == len(response):
                print("   ✅ All samples have count field")
                
                # Show samples with multiple files
                multi_samples = [s for s in response if s.get('count', 0) > 1]
                if multi_samples:
                    print("   Multi-samples found:")
                    for sample in multi_samples:
                        print(f"     {sample.get('type')}: {sample.get('count')} files")
                else:
                    print("   No multi-samples found (expected if no multi-uploads done)")
            else:
                print(f"   ⚠️  Only {len(samples_with_count)} out of {len(response)} samples have count field")
                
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

    def test_get_beat_midi(self, beat_id):
        """Test downloading MIDI file (v3.0 feature)"""
        if not beat_id:
            print("❌ No beat ID provided for MIDI test")
            return False
            
        url = f"{self.api_url}/beats/{beat_id}/midi"
        print(f"\n🔍 Testing Get Beat MIDI...")
        print(f"   URL: {url}")
        
        try:
            response = requests.get(url, timeout=30)
            self.tests_run += 1
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '')
                content_length = len(response.content)
                
                if ('midi' in content_type or 'audio/midi' in content_type) and content_length > 100:
                    self.tests_passed += 1
                    print(f"✅ Passed - MIDI file downloaded")
                    print(f"   Content-Type: {content_type}")
                    print(f"   File size: {content_length} bytes")
                    return True
                else:
                    print(f"❌ Failed - Invalid MIDI response")
                    print(f"   Content-Type: {content_type}, Size: {content_length}")
                    return False
            else:
                print(f"❌ Failed - Status: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False

    def test_get_beat_info_txt(self, beat_id):
        """Test downloading info.txt file (v3.0 feature)"""
        if not beat_id:
            print("❌ No beat ID provided for info.txt test")
            return False
            
        url = f"{self.api_url}/beats/{beat_id}/info_txt"
        print(f"\n🔍 Testing Get Beat Info TXT...")
        print(f"   URL: {url}")
        
        try:
            response = requests.get(url, timeout=30)
            self.tests_run += 1
            
            if response.status_code == 200:
                content_type = response.headers.get('content-type', '')
                content_length = len(response.content)
                content_text = response.text
                
                if 'text' in content_type and content_length > 50:
                    self.tests_passed += 1
                    print(f"✅ Passed - Info TXT file downloaded")
                    print(f"   Content-Type: {content_type}")
                    print(f"   File size: {content_length} bytes")
                    print(f"   Content preview: {content_text[:100]}...")
                    
                    # Check for expected French content
                    if "Trap Studio Pro" in content_text and "BPM:" in content_text:
                        print("   ✅ Info file contains expected French project information")
                    else:
                        print("   ⚠️  Info file may not contain expected project information")
                    
                    return True
                else:
                    print(f"❌ Failed - Invalid text response")
                    print(f"   Content-Type: {content_type}, Size: {content_length}")
                    return False
            else:
                print(f"❌ Failed - Status: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"❌ Failed - Error: {str(e)}")
            return False

    def test_all_stems_download(self, beat_id):
        """Test downloading all 5 stems (v3.0 feature)"""
        if not beat_id:
            print("❌ No beat ID provided for stems test")
            return False
            
        stems = ['drums', 'melody', 'harmony', 'bass', 'fx']
        all_success = True
        
        for stem in stems:
            url = f"{self.api_url}/beats/{beat_id}/stem/{stem}"
            print(f"\n🔍 Testing Get Beat Stem ({stem})...")
            print(f"   URL: {url}")
            
            try:
                response = requests.get(url, timeout=30)
                self.tests_run += 1
                
                if response.status_code == 200:
                    content_type = response.headers.get('content-type', '')
                    content_length = len(response.content)
                    
                    if 'audio' in content_type and content_length > 1000:
                        self.tests_passed += 1
                        print(f"✅ Passed - {stem} stem downloaded")
                        print(f"   Content-Type: {content_type}")
                        print(f"   File size: {content_length} bytes")
                    else:
                        print(f"❌ Failed - Invalid audio response for {stem}")
                        print(f"   Content-Type: {content_type}, Size: {content_length}")
                        all_success = False
                else:
                    print(f"❌ Failed - Status: {response.status_code} for {stem}")
                    all_success = False
                    
            except Exception as e:
                print(f"❌ Failed - Error downloading {stem}: {str(e)}")
                all_success = False
        
        return all_success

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
    print("🎵 TRAP STUDIO PRO v4.0 API TESTING")
    print("=" * 50)
    
    tester = TrapBeatAPITester()
    
    # Test sequence
    print("\n📡 Testing API connectivity...")
    tester.test_root_endpoint()
    
    print("\n🎨 Testing v4.0 Artist Presets...")
    tester.test_get_presets_v4()
    
    print("\n📁 Testing sample management (v4.0 - multi-sample support)...")
    tester.test_list_samples_with_count_v4()
    tester.test_multi_sample_upload()
    tester.test_list_samples_with_count_v4()  # Check after upload
    
    print("\n🎛️ Testing beat generation with v4.0 features...")
    tester.test_generate_beat_default()
    time.sleep(2)  # Brief pause between generations
    
    tester.test_generate_beat_with_preset()
    time.sleep(2)
    
    tester.test_generate_beat_pro_mode()
    time.sleep(2)
    
    print("\n🔄 Testing beat variation (v4.0)...")
    tester.test_generate_beat_variation()
    time.sleep(2)
    
    print("\n🎨 Testing all 6 styles including trap_classic (v4.0)...")
    tester.test_all_styles_v4()
    
    print("\n🎲 Testing seed reproducibility...")
    tester.test_generate_beat_with_seed()
    time.sleep(2)
    
    tester.test_generate_beat_edge_cases()
    
    print("\n📋 Testing beat listing...")
    tester.test_get_beats_list()
    
    print("\n🎵 Testing audio/stem/MIDI downloads...")
    if tester.generated_beat_ids:
        beat_id = tester.generated_beat_ids[0]
        tester.test_get_beat_audio(beat_id)
        tester.test_all_stems_download(beat_id)  # Test all 5 stems
        tester.test_get_beat_midi(beat_id)  # MIDI export
        tester.test_get_beat_info_txt(beat_id)  # info.txt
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