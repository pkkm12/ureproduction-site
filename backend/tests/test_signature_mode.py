"""
Test Signature Mode (Signature Forte) for BeatmakerKiller
Features:
- signature field in BeatGenerateRequest (boolean, default false)
- signature_mode=true/false in beat info response
- Hook reinforcement: core 3 notes echoed at phrase end
- Grace notes: neighbor tones before main notes
- Controlled breaks: 1 bar per 8 = silence/sparse/hook-repeat
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestSignatureMode:
    """Test Signature Mode feature"""
    
    def test_api_health(self):
        """Test API is accessible"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"API health check passed: {data}")
    
    def test_generate_with_signature_true(self):
        """Test POST /api/beats/generate with signature=true returns signature_mode=true"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "signature": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "info" in data
        assert "signature_mode" in data["info"], f"signature_mode not in info: {data['info'].keys()}"
        assert data["info"]["signature_mode"] == True, f"Expected signature_mode=True, got {data['info']['signature_mode']}"
        
        # Verify score exists with 9 metrics
        assert "score" in data["info"]
        score = data["info"]["score"]
        expected_metrics = ["density", "energy", "balance", "groove", "variety", "bounce", "musicality", "structure", "credibility", "overall"]
        for metric in expected_metrics:
            assert metric in score, f"Missing metric: {metric}"
        
        print(f"Signature mode ON: score={score['overall']}, signature_mode={data['info']['signature_mode']}")
        
        # Cleanup
        beat_id = data["id"]
        requests.delete(f"{BASE_URL}/api/beats/{beat_id}")
    
    def test_generate_without_signature(self):
        """Test POST /api/beats/generate without signature returns signature_mode=false"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert response.status_code == 200
        
        data = response.json()
        assert "info" in data
        assert "signature_mode" in data["info"]
        assert data["info"]["signature_mode"] == False, f"Expected signature_mode=False, got {data['info']['signature_mode']}"
        
        print(f"Signature mode OFF: score={data['info']['score']['overall']}, signature_mode={data['info']['signature_mode']}")
        
        # Cleanup
        beat_id = data["id"]
        requests.delete(f"{BASE_URL}/api/beats/{beat_id}")
    
    def test_signature_with_all_moods(self):
        """Test signature mode works with all 5 moods"""
        moods = ["dark", "sad", "aggressive", "melodic", "drill"]
        
        for mood in moods:
            payload = {
                "bpm": 140,
                "duration": 60,
                "style": "dark_trap",
                "key": "C",
                "scale": "minor",
                "mood": mood,
                "signature": True
            }
            response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
            assert response.status_code == 200, f"Failed for mood={mood}: {response.text}"
            
            data = response.json()
            assert data["info"]["signature_mode"] == True
            assert data["info"]["mood"] == mood
            print(f"Mood {mood} with signature: score={data['info']['score']['overall']}")
            
            # Cleanup
            requests.delete(f"{BASE_URL}/api/beats/{data['id']}")
    
    def test_signature_and_impact_together(self):
        """Test both impact=true AND signature=true work together"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "impact": True,
            "signature": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert response.status_code == 200
        
        data = response.json()
        assert data["info"]["impact_mode"] == True, "impact_mode should be True"
        assert data["info"]["signature_mode"] == True, "signature_mode should be True"
        
        print(f"Both modes ON: score={data['info']['score']['overall']}, impact={data['info']['impact_mode']}, signature={data['info']['signature_mode']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{data['id']}")
    
    def test_generate_multi_with_signature(self):
        """Test POST /api/beats/generate-multi works with signature mode"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "signature": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate-multi", json=payload, timeout=300)
        assert response.status_code == 200
        
        data = response.json()
        assert "beats" in data
        assert len(data["beats"]) == 3, f"Expected 3 beats, got {len(data['beats'])}"
        assert "best_id" in data
        
        # Verify all beats have signature_mode
        for beat in data["beats"]:
            assert beat["info"]["signature_mode"] == True
        
        print(f"Multi-gen with signature: {len(data['beats'])} beats, best_id={data['best_id'][:8]}")
        
        # Cleanup
        for beat in data["beats"]:
            requests.delete(f"{BASE_URL}/api/beats/{beat['id']}")
    
    def test_quality_max_with_signature(self):
        """Test POST /api/beats/quality-max works with signature mode"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "signature": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/quality-max", json=payload, timeout=600)
        assert response.status_code == 200
        
        data = response.json()
        assert "beat" in data
        assert "workflow" in data
        assert data["beat"]["info"]["signature_mode"] == True
        
        print(f"Quality Max with signature: score={data['beat']['info']['score']['overall']}, candidates={data['candidates_tested']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{data['beat']['id']}")
    
    def test_beatmaker_humain_with_signature(self):
        """Test POST /api/beats/beatmaker-humain works with signature mode"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "signature": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/beatmaker-humain", json=payload, timeout=600)
        assert response.status_code == 200
        
        data = response.json()
        assert "beat" in data
        assert "workflow" in data
        assert "compatibility" in data
        assert data["beat"]["info"]["signature_mode"] == True
        
        print(f"Beatmaker Humain with signature: score={data['beat']['info']['score']['overall']}, rejected={data['rejected']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{data['beat']['id']}")
    
    def test_score_has_9_metrics(self):
        """Test that score has all 9 metrics"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "signature": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert response.status_code == 200
        
        data = response.json()
        score = data["info"]["score"]
        
        expected_metrics = [
            "density", "energy", "balance", "groove", "variety",
            "bounce", "musicality", "structure", "credibility", "overall"
        ]
        
        for metric in expected_metrics:
            assert metric in score, f"Missing metric: {metric}"
            assert isinstance(score[metric], (int, float)), f"Metric {metric} should be numeric"
        
        print(f"All 9 metrics present: {list(score.keys())}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{data['id']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
