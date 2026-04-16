"""
BeatmakerKiller v5.0 - Backend API Tests
Tests for: auto-upload, reassign, kits save/load/delete, zip export, 9-metric scoring
"""
import pytest
import requests
import os
import io
import struct
import wave
import zipfile
import numpy as np

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
API = f"{BASE_URL}/api"


def create_test_wav(frequency=440, duration=0.5, sample_rate=44100):
    """Create a simple WAV file in memory for testing."""
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    audio = np.sin(2 * np.pi * frequency * t) * 0.5
    audio_int16 = (audio * 32767).astype(np.int16)
    
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_int16.tobytes())
    buffer.seek(0)
    return buffer


def create_kick_like_wav():
    """Create a kick-like WAV (low frequency, short duration, strong transient)."""
    sample_rate = 44100
    duration = 0.2
    t = np.linspace(0, duration, int(sample_rate * duration), False)
    # Exponential decay envelope
    envelope = np.exp(-t * 20)
    # Low frequency sweep from 150Hz to 50Hz
    freq = 150 * np.exp(-t * 5) + 50
    phase = np.cumsum(2 * np.pi * freq / sample_rate)
    audio = np.sin(phase) * envelope * 0.8
    audio_int16 = (audio * 32767).astype(np.int16)
    
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_int16.tobytes())
    buffer.seek(0)
    return buffer


def create_hihat_like_wav():
    """Create a hihat-like WAV (high frequency noise, very short)."""
    sample_rate = 44100
    duration = 0.05
    samples = int(sample_rate * duration)
    # White noise with high-pass character
    noise = np.random.randn(samples) * 0.3
    envelope = np.exp(-np.linspace(0, 10, samples))
    audio = noise * envelope
    audio_int16 = (audio * 32767).astype(np.int16)
    
    buffer = io.BytesIO()
    with wave.open(buffer, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(audio_int16.tobytes())
    buffer.seek(0)
    return buffer


class TestAutoUpload:
    """Tests for POST /api/samples/auto-upload - auto-detection of sample type"""
    
    def test_auto_upload_returns_classification(self):
        """Auto-upload should return type, confidence, all_scores, features"""
        wav_file = create_test_wav(frequency=100, duration=0.3)
        files = {'file': ('test_sample.wav', wav_file, 'audio/wav')}
        
        response = requests.post(f"{API}/samples/auto-upload", files=files)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Check required fields
        assert 'type' in data, "Response should contain 'type'"
        assert 'confidence' in data, "Response should contain 'confidence'"
        assert 'all_scores' in data, "Response should contain 'all_scores'"
        assert 'features' in data, "Response should contain 'features'"
        
        # Validate types
        assert isinstance(data['type'], str), "type should be string"
        assert isinstance(data['confidence'], (int, float)), "confidence should be numeric"
        assert isinstance(data['all_scores'], dict), "all_scores should be dict"
        assert isinstance(data['features'], dict), "features should be dict"
        
        # Confidence should be 0-100
        assert 0 <= data['confidence'] <= 100, f"Confidence {data['confidence']} out of range"
        
        print(f"✓ Auto-upload detected: {data['type']} ({data['confidence']}%)")
    
    def test_auto_upload_kick_detection(self):
        """Kick-like sample should be classified as kick or bass808"""
        wav_file = create_kick_like_wav()
        files = {'file': ('kick_test.wav', wav_file, 'audio/wav')}
        
        response = requests.post(f"{API}/samples/auto-upload", files=files)
        assert response.status_code == 200
        
        data = response.json()
        # Kick-like sounds should be detected as kick or bass808
        assert data['type'] in ['kick', 'bass808', 'perc'], f"Expected kick/bass808/perc, got {data['type']}"
        print(f"✓ Kick-like sample detected as: {data['type']} ({data['confidence']}%)")
    
    def test_auto_upload_hihat_detection(self):
        """Hihat-like sample should be classified as hihat or openhat"""
        wav_file = create_hihat_like_wav()
        files = {'file': ('hihat_test.wav', wav_file, 'audio/wav')}
        
        response = requests.post(f"{API}/samples/auto-upload", files=files)
        assert response.status_code == 200
        
        data = response.json()
        # Hihat-like sounds should be detected as hihat, openhat, or perc
        assert data['type'] in ['hihat', 'openhat', 'perc', 'snare', 'clap'], f"Expected hihat-like, got {data['type']}"
        print(f"✓ Hihat-like sample detected as: {data['type']} ({data['confidence']}%)")
    
    def test_auto_upload_rejects_non_wav(self):
        """Auto-upload should reject non-WAV files"""
        files = {'file': ('test.mp3', b'fake mp3 content', 'audio/mpeg')}
        
        response = requests.post(f"{API}/samples/auto-upload", files=files)
        assert response.status_code == 400, f"Expected 400 for non-WAV, got {response.status_code}"
        print("✓ Non-WAV file correctly rejected")
    
    def test_auto_upload_all_scores_has_categories(self):
        """all_scores should contain scores for all sample categories"""
        wav_file = create_test_wav()
        files = {'file': ('test.wav', wav_file, 'audio/wav')}
        
        response = requests.post(f"{API}/samples/auto-upload", files=files)
        assert response.status_code == 200
        
        data = response.json()
        all_scores = data['all_scores']
        
        # Check that we have scores for multiple categories
        expected_categories = ['kick', 'snare', 'hihat', 'bass808', 'melody', 'pad']
        for cat in expected_categories:
            assert cat in all_scores, f"Missing category '{cat}' in all_scores"
            assert isinstance(all_scores[cat], (int, float)), f"Score for {cat} should be numeric"
        
        print(f"✓ all_scores contains {len(all_scores)} categories")
    
    def test_auto_upload_features_extracted(self):
        """features should contain audio analysis data"""
        wav_file = create_test_wav()
        files = {'file': ('test.wav', wav_file, 'audio/wav')}
        
        response = requests.post(f"{API}/samples/auto-upload", files=files)
        assert response.status_code == 200
        
        data = response.json()
        features = data['features']
        
        # Check expected feature keys
        expected_features = ['duration', 'rms_energy', 'spectral_centroid', 'transient_strength']
        for feat in expected_features:
            assert feat in features, f"Missing feature '{feat}'"
        
        print(f"✓ Features extracted: {list(features.keys())}")


class TestReassign:
    """Tests for POST /api/samples/reassign - manual reassignment of sample type"""
    
    def test_reassign_sample(self):
        """Should be able to reassign a sample to a different type"""
        # First upload a sample
        wav_file = create_test_wav()
        files = {'file': ('reassign_test.wav', wav_file, 'audio/wav')}
        upload_resp = requests.post(f"{API}/samples/auto-upload", files=files)
        assert upload_resp.status_code == 200
        
        original_type = upload_resp.json()['type']
        
        # Get the filename from samples list
        samples_resp = requests.get(f"{API}/samples")
        assert samples_resp.status_code == 200
        
        # Find a sample of the original type
        filename = None
        for s in samples_resp.json():
            if s['type'] == original_type and s.get('filenames'):
                filename = s['filenames'][-1]  # Get the last uploaded
                break
        
        if not filename:
            pytest.skip(f"No sample found for type {original_type}")
        
        # Reassign to a different type
        new_type = 'fx' if original_type != 'fx' else 'perc'
        data = {'filename': filename, 'new_type': new_type}
        
        response = requests.post(f"{API}/samples/reassign", data=data)
        assert response.status_code == 200, f"Reassign failed: {response.text}"
        
        result = response.json()
        assert result['old_type'] == original_type
        assert result['new_type'] == new_type
        assert 'filename' in result
        
        print(f"✓ Reassigned from {original_type} to {new_type}")
    
    def test_reassign_invalid_type(self):
        """Reassign should reject invalid sample types"""
        data = {'filename': 'nonexistent.wav', 'new_type': 'invalid_type'}
        
        response = requests.post(f"{API}/samples/reassign", data=data)
        assert response.status_code == 400, f"Expected 400 for invalid type, got {response.status_code}"
        print("✓ Invalid type correctly rejected")
    
    def test_reassign_nonexistent_file(self):
        """Reassign should return 404 for nonexistent file"""
        data = {'filename': 'definitely_not_exists_12345.wav', 'new_type': 'kick'}
        
        response = requests.post(f"{API}/samples/reassign", data=data)
        assert response.status_code == 404, f"Expected 404 for nonexistent file, got {response.status_code}"
        print("✓ Nonexistent file correctly returns 404")


class TestKits:
    """Tests for kits save/load/delete endpoints"""
    
    @pytest.fixture
    def test_kit_id(self):
        """Create a test kit and return its ID, cleanup after test"""
        # Upload a sample first
        wav_file = create_test_wav()
        files = {'file': ('kit_test.wav', wav_file, 'audio/wav')}
        requests.post(f"{API}/samples/auto-upload", files=files)
        
        # Save kit
        kit_name = f"TEST_Kit_{np.random.randint(10000, 99999)}"
        response = requests.post(f"{API}/kits/save", data={'name': kit_name})
        assert response.status_code == 200
        kit_id = response.json()['id']
        
        yield kit_id
        
        # Cleanup
        try:
            requests.delete(f"{API}/kits/{kit_id}")
        except:
            pass
    
    def test_save_kit(self):
        """POST /api/kits/save should save current samples as named kit"""
        # Upload a sample first
        wav_file = create_test_wav()
        files = {'file': ('save_kit_test.wav', wav_file, 'audio/wav')}
        requests.post(f"{API}/samples/auto-upload", files=files)
        
        kit_name = f"TEST_SaveKit_{np.random.randint(10000, 99999)}"
        response = requests.post(f"{API}/kits/save", data={'name': kit_name})
        
        assert response.status_code == 200, f"Save kit failed: {response.text}"
        
        data = response.json()
        assert 'id' in data, "Response should contain kit id"
        assert data['name'] == kit_name, f"Kit name mismatch: {data['name']} != {kit_name}"
        assert 'sample_count' in data, "Response should contain sample_count"
        
        print(f"✓ Kit saved: {kit_name} with {data['sample_count']} samples")
        
        # Cleanup
        requests.delete(f"{API}/kits/{data['id']}")
    
    def test_list_kits(self):
        """GET /api/kits should return list of saved kits"""
        response = requests.get(f"{API}/kits")
        
        assert response.status_code == 200, f"List kits failed: {response.text}"
        
        data = response.json()
        assert isinstance(data, list), "Response should be a list"
        
        # If there are kits, check structure
        if len(data) > 0:
            kit = data[0]
            assert 'id' in kit, "Kit should have id"
            assert 'name' in kit, "Kit should have name"
            assert 'sample_count' in kit, "Kit should have sample_count"
        
        print(f"✓ Listed {len(data)} kits")
    
    def test_load_kit(self, test_kit_id):
        """POST /api/kits/{id}/load should load a saved kit"""
        response = requests.post(f"{API}/kits/{test_kit_id}/load")
        
        assert response.status_code == 200, f"Load kit failed: {response.text}"
        
        data = response.json()
        assert 'name' in data, "Response should contain kit name"
        assert 'loaded_files' in data, "Response should contain loaded_files count"
        
        print(f"✓ Kit loaded: {data['name']} ({data['loaded_files']} files)")
    
    def test_load_nonexistent_kit(self):
        """Loading nonexistent kit should return 404"""
        response = requests.post(f"{API}/kits/nonexistent-kit-id-12345/load")
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Nonexistent kit correctly returns 404")
    
    def test_delete_kit(self):
        """DELETE /api/kits/{id} should delete a kit"""
        # Create a kit to delete
        wav_file = create_test_wav()
        files = {'file': ('delete_kit_test.wav', wav_file, 'audio/wav')}
        requests.post(f"{API}/samples/auto-upload", files=files)
        
        kit_name = f"TEST_DeleteKit_{np.random.randint(10000, 99999)}"
        save_resp = requests.post(f"{API}/kits/save", data={'name': kit_name})
        kit_id = save_resp.json()['id']
        
        # Delete it
        response = requests.delete(f"{API}/kits/{kit_id}")
        
        assert response.status_code == 200, f"Delete kit failed: {response.text}"
        
        # Verify it's gone
        load_resp = requests.post(f"{API}/kits/{kit_id}/load")
        assert load_resp.status_code == 404, "Kit should be deleted"
        
        print(f"✓ Kit deleted successfully")
    
    def test_delete_nonexistent_kit(self):
        """Deleting nonexistent kit should return 404"""
        response = requests.delete(f"{API}/kits/nonexistent-kit-id-67890")
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Nonexistent kit delete correctly returns 404")


class TestZipExport:
    """Tests for GET /api/beats/{id}/zip - full project ZIP export"""
    
    @pytest.fixture
    def test_beat_id(self):
        """Generate a test beat and return its ID"""
        response = requests.post(f"{API}/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=120)
        
        assert response.status_code == 200, f"Beat generation failed: {response.text}"
        beat_id = response.json()['id']
        
        yield beat_id
        
        # Cleanup
        try:
            requests.delete(f"{API}/beats/{beat_id}")
        except:
            pass
    
    def test_zip_export_returns_zip(self, test_beat_id):
        """GET /api/beats/{id}/zip should return a valid ZIP file"""
        response = requests.get(f"{API}/beats/{test_beat_id}/zip", timeout=60)
        
        assert response.status_code == 200, f"ZIP export failed: {response.text}"
        assert 'application/zip' in response.headers.get('Content-Type', ''), "Should return ZIP content type"
        
        # Verify it's a valid ZIP
        zip_buffer = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_buffer, 'r') as zf:
            file_list = zf.namelist()
            assert len(file_list) > 0, "ZIP should contain files"
            print(f"✓ ZIP contains {len(file_list)} files: {file_list}")
    
    def test_zip_contains_master(self, test_beat_id):
        """ZIP should contain master WAV file"""
        response = requests.get(f"{API}/beats/{test_beat_id}/zip", timeout=60)
        assert response.status_code == 200
        
        zip_buffer = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_buffer, 'r') as zf:
            file_list = zf.namelist()
            master_files = [f for f in file_list if 'master' in f.lower() and f.endswith('.wav')]
            assert len(master_files) > 0, f"ZIP should contain master WAV. Files: {file_list}"
            print(f"✓ ZIP contains master: {master_files}")
    
    def test_zip_contains_stems(self, test_beat_id):
        """ZIP should contain stem WAV files in stems/ folder"""
        response = requests.get(f"{API}/beats/{test_beat_id}/zip", timeout=60)
        assert response.status_code == 200
        
        zip_buffer = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_buffer, 'r') as zf:
            file_list = zf.namelist()
            stem_files = [f for f in file_list if 'stems/' in f and f.endswith('.wav')]
            assert len(stem_files) > 0, f"ZIP should contain stems. Files: {file_list}"
            print(f"✓ ZIP contains {len(stem_files)} stems: {stem_files}")
    
    def test_zip_contains_midi(self, test_beat_id):
        """ZIP should contain MIDI file"""
        response = requests.get(f"{API}/beats/{test_beat_id}/zip", timeout=60)
        assert response.status_code == 200
        
        zip_buffer = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_buffer, 'r') as zf:
            file_list = zf.namelist()
            midi_files = [f for f in file_list if f.endswith('.mid')]
            assert len(midi_files) > 0, f"ZIP should contain MIDI. Files: {file_list}"
            print(f"✓ ZIP contains MIDI: {midi_files}")
    
    def test_zip_contains_readme(self, test_beat_id):
        """ZIP should contain LISEZ-MOI.txt (French readme)"""
        response = requests.get(f"{API}/beats/{test_beat_id}/zip", timeout=60)
        assert response.status_code == 200
        
        zip_buffer = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_buffer, 'r') as zf:
            file_list = zf.namelist()
            readme_files = [f for f in file_list if 'LISEZ-MOI' in f or 'readme' in f.lower()]
            assert len(readme_files) > 0, f"ZIP should contain readme. Files: {file_list}"
            
            # Read and verify content
            readme_content = zf.read(readme_files[0]).decode('utf-8')
            assert 'BPM' in readme_content, "Readme should contain BPM info"
            assert 'FL STUDIO' in readme_content.upper(), "Readme should mention FL Studio"
            print(f"✓ ZIP contains readme with FL Studio instructions")
    
    def test_zip_nonexistent_beat(self):
        """ZIP export for nonexistent beat should return 404"""
        response = requests.get(f"{API}/beats/nonexistent-beat-id-12345/zip")
        
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Nonexistent beat ZIP correctly returns 404")


class TestNineMetricScoring:
    """Tests for 9-metric scoring system"""
    
    def test_beat_has_nine_metrics(self):
        """Generated beat should have 9 scoring metrics"""
        response = requests.post(f"{API}/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=120)
        
        assert response.status_code == 200, f"Beat generation failed: {response.text}"
        
        data = response.json()
        assert 'info' in data, "Response should contain info"
        assert 'score' in data['info'], "Info should contain score"
        
        score = data['info']['score']
        
        # Check for all 9 metrics
        expected_metrics = [
            'density', 'energy', 'balance', 'groove', 'variety',
            'bounce', 'musicality', 'structure', 'credibility'
        ]
        
        for metric in expected_metrics:
            assert metric in score, f"Missing metric: {metric}"
            assert isinstance(score[metric], (int, float)), f"{metric} should be numeric"
            assert 0 <= score[metric] <= 100, f"{metric} value {score[metric]} out of range"
        
        # Check overall score
        assert 'overall' in score, "Score should have overall"
        
        print(f"✓ Beat has all 9 metrics: {score}")
        
        # Cleanup
        requests.delete(f"{API}/beats/{data['id']}")
    
    def test_score_metrics_are_reasonable(self):
        """Score metrics should have reasonable values (not all 0 or all 100)"""
        response = requests.post(f"{API}/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=120)
        
        assert response.status_code == 200
        
        data = response.json()
        score = data['info']['score']
        
        # At least some metrics should be non-zero
        non_zero_count = sum(1 for k, v in score.items() if k != 'overall' and v > 0)
        assert non_zero_count >= 5, f"Too many zero metrics: {score}"
        
        # Overall should be calculated (not 0)
        assert score['overall'] > 0, f"Overall score should be > 0: {score['overall']}"
        
        print(f"✓ Score metrics are reasonable: overall={score['overall']}")
        
        # Cleanup
        requests.delete(f"{API}/beats/{data['id']}")


class TestExistingFeatures:
    """Verify existing features still work after v5.0 changes"""
    
    def test_generate_beat(self):
        """Basic beat generation should still work"""
        response = requests.post(f"{API}/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=120)
        
        assert response.status_code == 200
        data = response.json()
        assert 'id' in data
        assert 'waveform_data' in data
        print(f"✓ Basic generation works: {data['id'][:8]}")
        
        requests.delete(f"{API}/beats/{data['id']}")
    
    def test_generate_multi(self):
        """Multi-generation (x3) should still work"""
        response = requests.post(f"{API}/beats/generate-multi", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=300)
        
        assert response.status_code == 200
        data = response.json()
        assert 'beats' in data
        assert len(data['beats']) == 3
        assert 'best_id' in data
        print(f"✓ Multi-gen works: {len(data['beats'])} beats, best={data['best_id'][:8]}")
        
        for b in data['beats']:
            requests.delete(f"{API}/beats/{b['id']}")
    
    def test_quality_max(self):
        """Quality max should still work"""
        response = requests.post(f"{API}/beats/quality-max", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=600)
        
        assert response.status_code == 200
        data = response.json()
        assert 'beat' in data
        assert 'workflow' in data
        assert 'candidates_tested' in data
        print(f"✓ Quality max works: score={data['beat']['info']['score']['overall']}")
        
        requests.delete(f"{API}/beats/{data['beat']['id']}")
    
    def test_improve_beat(self):
        """Beat improvement should still work"""
        # Generate a beat first
        gen_resp = requests.post(f"{API}/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=120)
        beat_id = gen_resp.json()['id']
        
        # Improve it
        response = requests.post(f"{API}/beats/{beat_id}/improve", timeout=120)
        
        assert response.status_code == 200
        data = response.json()
        assert 'id' in data
        assert data['id'] != beat_id  # Should be a new beat
        print(f"✓ Improve works: {beat_id[:8]} → {data['id'][:8]}")
        
        requests.delete(f"{API}/beats/{beat_id}")
        requests.delete(f"{API}/beats/{data['id']}")
    
    def test_regenerate_part(self):
        """Partial regeneration should still work"""
        # Generate a beat first
        gen_resp = requests.post(f"{API}/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=120)
        beat_id = gen_resp.json()['id']
        
        # Regenerate drums
        response = requests.post(f"{API}/beats/{beat_id}/regenerate-part", 
                                json={"part": "drums"}, timeout=120)
        
        assert response.status_code == 200
        data = response.json()
        assert data['info'].get('regenerated_part') == 'drums'
        print(f"✓ Regenerate-part works: drums regenerated")
        
        requests.delete(f"{API}/beats/{beat_id}")
        requests.delete(f"{API}/beats/{data['id']}")
    
    def test_presets(self):
        """Artist presets should still work"""
        response = requests.get(f"{API}/presets")
        
        assert response.status_code == 200
        data = response.json()
        assert 'metro_boomin' in data
        assert 'travis_scott' in data
        print(f"✓ Presets work: {list(data.keys())}")
    
    def test_samples_list(self):
        """Sample listing should still work"""
        response = requests.get(f"{API}/samples")
        
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        
        # Check structure
        sample = data[0]
        assert 'type' in sample
        assert 'loaded' in sample
        print(f"✓ Samples list works: {len(data)} types")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
