"""
BeatmakerKiller v6 - FULL QA Test Suite
Tests ALL features: generation modes, moods, impact, signature, sample auto-detect, kits, exports, improve, regenerate-part, 9-metric scoring
"""
import pytest
import requests
import os
import time
import zipfile
import io

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://trap-beat-generator-1.preview.emergentagent.com').rstrip('/')

# For elite endpoint, use internal URL to avoid gateway timeout
INTERNAL_URL = "http://0.0.0.0:8001"


class TestAPIHealth:
    """Basic API health check"""
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "BeatmakerKiller" in data["message"]
        print(f"API root OK: {data}")


class TestBeatGeneration:
    """Test POST /api/beats/generate with all parameters"""
    
    def test_generate_basic(self):
        """Test basic beat generation"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert data["bpm"] == 140
        assert data["style"] == "dark_trap"
        assert "info" in data
        assert "score" in data["info"]
        print(f"Basic generation OK: {data['id'][:8]}, score={data['info']['score'].get('overall', 0)}")
        return data["id"]
    
    def test_generate_with_impact(self):
        """Test beat generation with impact=true"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 145,
            "duration": 60,
            "style": "aggressive_trap",
            "key": "D",
            "scale": "minor",
            "impact": True
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"].get("impact_mode") == True
        print(f"Impact mode OK: {data['id'][:8]}, impact_mode={data['info'].get('impact_mode')}")
        return data["id"]
    
    def test_generate_with_signature(self):
        """Test beat generation with signature=true"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "melodic_trap",
            "key": "A",
            "scale": "minor_pentatonic",
            "signature": True
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"].get("signature_mode") == True
        print(f"Signature mode OK: {data['id'][:8]}, signature_mode={data['info'].get('signature_mode')}")
        return data["id"]
    
    def test_generate_with_both_impact_and_signature(self):
        """Test beat generation with both impact=true and signature=true"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 150,
            "duration": 60,
            "style": "drill",
            "key": "E",
            "scale": "phrygian",
            "impact": True,
            "signature": True
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"].get("impact_mode") == True
        assert data["info"].get("signature_mode") == True
        print(f"Both modes OK: impact={data['info'].get('impact_mode')}, signature={data['info'].get('signature_mode')}")
        return data["id"]


class TestAllMoods:
    """Test all 5 moods work correctly"""
    
    @pytest.mark.parametrize("mood", ["dark", "sad", "aggressive", "melodic", "drill"])
    def test_mood(self, mood):
        """Test each mood generates correctly"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "mood": mood
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"].get("mood") == mood
        print(f"Mood '{mood}' OK: {data['id'][:8]}, score={data['info']['score'].get('overall', 0)}")


class TestScoreMetrics:
    """Test 9-metric scoring system"""
    
    def test_score_has_9_metrics(self):
        """Test that score contains all 9 metrics"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        score = data["info"]["score"]
        
        required_metrics = ["density", "energy", "balance", "groove", "variety", "bounce", "musicality", "structure", "credibility"]
        for metric in required_metrics:
            assert metric in score, f"Missing metric: {metric}"
            assert isinstance(score[metric], (int, float)), f"Metric {metric} should be numeric"
        
        assert "overall" in score
        print(f"9 metrics OK: {score}")


class TestMultiGeneration:
    """Test POST /api/beats/generate-multi"""
    
    def test_generate_multi(self):
        """Test multi-generation returns 3 beats with best_id"""
        response = requests.post(f"{BASE_URL}/api/beats/generate-multi", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=300)
        assert response.status_code == 200
        data = response.json()
        
        assert "beats" in data
        assert len(data["beats"]) == 3
        assert "best_id" in data
        assert data["best_id"] in [b["id"] for b in data["beats"]]
        
        # Verify each beat has score
        for beat in data["beats"]:
            assert "info" in beat
            assert "score" in beat["info"]
        
        print(f"Multi-gen OK: 3 beats, best_id={data['best_id'][:8]}")


class TestQualityMax:
    """Test POST /api/beats/quality-max"""
    
    def test_quality_max(self):
        """Test quality-max returns beat + candidates_tested + improvement_passes + workflow"""
        response = requests.post(f"{BASE_URL}/api/beats/quality-max", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=600)
        assert response.status_code == 200
        data = response.json()
        
        assert "beat" in data
        assert "candidates_tested" in data
        assert "improvement_passes" in data
        assert "workflow" in data
        
        assert data["candidates_tested"] >= 1
        assert isinstance(data["workflow"], list)
        assert len(data["workflow"]) > 0
        
        print(f"Quality-max OK: candidates={data['candidates_tested']}, passes={data['improvement_passes']}, workflow_steps={len(data['workflow'])}")


class TestBeatmakerHumain:
    """Test POST /api/beats/beatmaker-humain"""
    
    def test_beatmaker_humain(self):
        """Test beatmaker-humain returns beat + rejected + compatibility + workflow"""
        response = requests.post(f"{BASE_URL}/api/beats/beatmaker-humain", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=600)
        assert response.status_code == 200
        data = response.json()
        
        assert "beat" in data
        assert "candidates_tested" in data
        assert "rejected" in data
        assert "improvement_passes" in data
        assert "compatibility" in data
        assert "workflow" in data
        
        assert isinstance(data["compatibility"], dict)
        assert "compatibility" in data["compatibility"]
        
        print(f"Beatmaker-humain OK: candidates={data['candidates_tested']}, rejected={data['rejected']}, compat={data['compatibility'].get('compatibility', 0)}")


class TestEliteMode:
    """Test POST /api/beats/elite - uses internal URL to avoid timeout"""
    
    def test_elite_mode(self):
        """Test elite mode returns beat + total_generated=16 + taste_score + workflow"""
        # Use internal URL to avoid gateway timeout
        response = requests.post(f"{INTERNAL_URL}/api/beats/elite", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=900)
        assert response.status_code == 200
        data = response.json()
        
        assert "beat" in data
        assert "total_generated" in data
        assert "total_rejected" in data
        assert "improvement_passes" in data
        assert "taste_score" in data
        assert "taste_reasons" in data
        assert "compatibility" in data
        assert "workflow" in data
        
        # Elite generates 8 + 8 = 16 total
        assert data["total_generated"] == 16
        assert 0 <= data["taste_score"] <= 100
        assert isinstance(data["taste_reasons"], list)
        
        print(f"Elite OK: generated={data['total_generated']}, rejected={data['total_rejected']}, taste={data['taste_score']}")


class TestImproveAndRegenerate:
    """Test improve and regenerate-part endpoints"""
    
    def test_improve_beat(self):
        """Test POST /api/beats/{id}/improve returns improved beat"""
        # First generate a beat
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=120)
        assert gen_response.status_code == 200
        beat_id = gen_response.json()["id"]
        original_score = gen_response.json()["info"]["score"].get("overall", 0)
        
        # Improve it
        improve_response = requests.post(f"{BASE_URL}/api/beats/{beat_id}/improve", json={}, timeout=120)
        assert improve_response.status_code == 200
        improved = improve_response.json()
        
        assert improved["id"] != beat_id  # New beat created
        assert "info" in improved
        assert improved["info"].get("improved_from") == beat_id
        
        new_score = improved["info"]["score"].get("overall", 0)
        print(f"Improve OK: {beat_id[:8]} -> {improved['id'][:8]}, score {original_score} -> {new_score}")
    
    def test_regenerate_part_drums(self):
        """Test POST /api/beats/{id}/regenerate-part with part=drums"""
        # First generate a beat
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=120)
        assert gen_response.status_code == 200
        beat_id = gen_response.json()["id"]
        
        # Regenerate drums
        regen_response = requests.post(f"{BASE_URL}/api/beats/{beat_id}/regenerate-part", json={
            "part": "drums"
        }, timeout=120)
        assert regen_response.status_code == 200
        regen = regen_response.json()
        
        assert regen["id"] != beat_id
        assert regen["info"].get("regenerated_part") == "drums"
        assert regen["info"].get("regenerated_from") == beat_id
        
        print(f"Regenerate drums OK: {beat_id[:8]} -> {regen['id'][:8]}")
    
    def test_regenerate_part_melody(self):
        """Test POST /api/beats/{id}/regenerate-part with part=melody"""
        # First generate a beat
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "melodic_trap",
            "key": "A",
            "scale": "minor_pentatonic"
        }, timeout=120)
        assert gen_response.status_code == 200
        beat_id = gen_response.json()["id"]
        
        # Regenerate melody
        regen_response = requests.post(f"{BASE_URL}/api/beats/{beat_id}/regenerate-part", json={
            "part": "melody"
        }, timeout=120)
        assert regen_response.status_code == 200
        regen = regen_response.json()
        
        assert regen["id"] != beat_id
        assert regen["info"].get("regenerated_part") == "melody"
        
        print(f"Regenerate melody OK: {beat_id[:8]} -> {regen['id'][:8]}")


class TestExports:
    """Test export endpoints: WAV, MIDI, stems, ZIP"""
    
    @pytest.fixture
    def beat_id(self):
        """Generate a beat for export tests"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=120)
        assert response.status_code == 200
        return response.json()["id"]
    
    def test_export_audio_wav(self, beat_id):
        """Test GET /api/beats/{id}/audio returns WAV file"""
        response = requests.get(f"{BASE_URL}/api/beats/{beat_id}/audio", timeout=60)
        assert response.status_code == 200
        assert response.headers.get("content-type") == "audio/wav"
        assert len(response.content) > 1000  # Should be a real WAV file
        print(f"Audio WAV OK: {len(response.content)} bytes")
    
    def test_export_midi(self, beat_id):
        """Test GET /api/beats/{id}/midi returns MIDI file"""
        response = requests.get(f"{BASE_URL}/api/beats/{beat_id}/midi", timeout=60)
        assert response.status_code == 200
        assert response.headers.get("content-type") == "audio/midi"
        assert len(response.content) > 100  # Should be a real MIDI file
        print(f"MIDI OK: {len(response.content)} bytes")
    
    def test_export_stems(self, beat_id):
        """Test GET /api/beats/{id}/stem/{stem_name} returns WAV for each stem"""
        stems = ["drums", "melody", "harmony", "bass", "fx"]
        for stem in stems:
            response = requests.get(f"{BASE_URL}/api/beats/{beat_id}/stem/{stem}", timeout=60)
            assert response.status_code == 200
            assert response.headers.get("content-type") == "audio/wav"
            print(f"Stem '{stem}' OK: {len(response.content)} bytes")
    
    def test_export_zip(self, beat_id):
        """Test GET /api/beats/{id}/zip returns valid ZIP with master+stems+midi+readme"""
        response = requests.get(f"{BASE_URL}/api/beats/{beat_id}/zip", timeout=120)
        assert response.status_code == 200
        assert response.headers.get("content-type") == "application/zip"
        
        # Verify ZIP contents
        zip_buffer = io.BytesIO(response.content)
        with zipfile.ZipFile(zip_buffer, 'r') as zf:
            names = zf.namelist()
            
            # Check for master WAV
            master_files = [n for n in names if n.startswith("master_") and n.endswith(".wav")]
            assert len(master_files) >= 1, "ZIP should contain master WAV"
            
            # Check for stems
            stem_files = [n for n in names if n.startswith("stems/")]
            assert len(stem_files) >= 5, "ZIP should contain 5 stems"
            
            # Check for MIDI
            midi_files = [n for n in names if n.endswith(".mid")]
            assert len(midi_files) >= 1, "ZIP should contain MIDI"
            
            # Check for readme
            readme_files = [n for n in names if "LISEZ-MOI" in n or "readme" in n.lower()]
            assert len(readme_files) >= 1, "ZIP should contain readme"
            
            # Check for info files
            info_files = [n for n in names if "info" in n.lower()]
            assert len(info_files) >= 1, "ZIP should contain info files"
            
            print(f"ZIP OK: {len(names)} files - {names}")


class TestSampleAutoDetect:
    """Test POST /api/samples/auto-upload classifies WAV"""
    
    def test_auto_upload_classification(self):
        """Test auto-upload returns type + confidence + all_scores"""
        # Create a simple WAV file for testing
        import wave
        import struct
        
        # Generate a simple sine wave WAV (kick-like: low frequency, short)
        sample_rate = 44100
        duration = 0.2  # 200ms
        frequency = 60  # Low frequency for kick
        
        num_samples = int(sample_rate * duration)
        wav_buffer = io.BytesIO()
        
        with wave.open(wav_buffer, 'wb') as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            
            for i in range(num_samples):
                t = i / sample_rate
                # Exponential decay for kick-like sound
                amplitude = 32767 * (1 - t / duration) ** 2
                value = int(amplitude * (0.5 + 0.5 * (i % 2)))  # Simple noise
                wav_file.writeframes(struct.pack('<h', max(-32768, min(32767, value))))
        
        wav_buffer.seek(0)
        
        # Upload for auto-detection
        files = {'file': ('test_sample.wav', wav_buffer, 'audio/wav')}
        response = requests.post(f"{BASE_URL}/api/samples/auto-upload", files=files, timeout=60)
        
        assert response.status_code == 200
        data = response.json()
        
        assert "type" in data
        assert "confidence" in data
        assert "all_scores" in data
        assert isinstance(data["confidence"], (int, float))
        assert isinstance(data["all_scores"], dict)
        
        print(f"Auto-detect OK: type={data['type']}, confidence={data['confidence']}, all_scores keys={list(data['all_scores'].keys())}")


class TestKits:
    """Test kits save/load functionality"""
    
    def test_save_kit(self):
        """Test POST /api/kits/save saves current samples"""
        response = requests.post(
            f"{BASE_URL}/api/kits/save",
            data={"name": "Test Kit QA"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=60
        )
        assert response.status_code == 200
        data = response.json()
        
        assert "id" in data
        assert "name" in data
        assert data["name"] == "Test Kit QA"
        
        print(f"Save kit OK: id={data['id'][:8]}, name={data['name']}, samples={data.get('sample_count', 0)}")
        return data["id"]
    
    def test_list_kits(self):
        """Test GET /api/kits lists saved kits"""
        response = requests.get(f"{BASE_URL}/api/kits", timeout=60)
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        print(f"List kits OK: {len(data)} kits")
    
    def test_load_kit(self):
        """Test POST /api/kits/{id}/load loads kit"""
        # First save a kit
        save_response = requests.post(
            f"{BASE_URL}/api/kits/save",
            data={"name": "Test Kit Load"},
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=60
        )
        assert save_response.status_code == 200
        kit_id = save_response.json()["id"]
        
        # Load it
        load_response = requests.post(f"{BASE_URL}/api/kits/{kit_id}/load", timeout=60)
        assert load_response.status_code == 200
        data = load_response.json()
        
        assert "name" in data
        assert "loaded_files" in data
        
        print(f"Load kit OK: name={data['name']}, loaded_files={data['loaded_files']}")


class TestSamplesEndpoints:
    """Test samples CRUD endpoints"""
    
    def test_list_samples(self):
        """Test GET /api/samples lists all sample types"""
        response = requests.get(f"{BASE_URL}/api/samples", timeout=60)
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        assert len(data) >= 8  # At least 8 sample types
        
        # Check structure
        for sample in data:
            assert "type" in sample
            assert "loaded" in sample
        
        print(f"List samples OK: {len(data)} types")
    
    def test_presets_endpoint(self):
        """Test GET /api/presets returns artist presets"""
        response = requests.get(f"{BASE_URL}/api/presets", timeout=60)
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, dict)
        assert "metro_boomin" in data
        assert "travis_scott" in data
        
        print(f"Presets OK: {list(data.keys())}")


class TestBeatsHistory:
    """Test beats history and deletion"""
    
    def test_list_beats(self):
        """Test GET /api/beats lists generated beats"""
        response = requests.get(f"{BASE_URL}/api/beats", timeout=60)
        assert response.status_code == 200
        data = response.json()
        
        assert isinstance(data, list)
        print(f"List beats OK: {len(data)} beats")
    
    def test_delete_beat(self):
        """Test DELETE /api/beats/{id} removes beat"""
        # First generate a beat
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=120)
        assert gen_response.status_code == 200
        beat_id = gen_response.json()["id"]
        
        # Delete it
        del_response = requests.delete(f"{BASE_URL}/api/beats/{beat_id}", timeout=60)
        assert del_response.status_code == 200
        
        # Verify it's gone
        get_response = requests.get(f"{BASE_URL}/api/beats/{beat_id}/audio", timeout=60)
        assert get_response.status_code == 404
        
        print(f"Delete beat OK: {beat_id[:8]}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
