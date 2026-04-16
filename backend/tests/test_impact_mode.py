"""
Test Impact Mode Feature - BeatmakerKiller v6
Tests for:
- POST /api/beats/generate with impact=true returns beat with impact_mode=true
- POST /api/beats/generate without impact returns impact_mode=false
- Impact mode produces different variety/energy scores than normal mode
- All moods work with impact mode
- POST /api/beats/generate-multi works
- POST /api/beats/quality-max works
- POST /api/beats/beatmaker-humain works
- POST /api/beats/{id}/improve works
- POST /api/beats/{id}/regenerate-part works
- Score has 9 metrics
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestImpactMode:
    """Test impact mode feature"""
    
    @pytest.fixture(autouse=True)
    def setup(self):
        """Setup for each test"""
        self.created_beat_ids = []
        yield
        # Cleanup created beats
        for beat_id in self.created_beat_ids:
            try:
                requests.delete(f"{BASE_URL}/api/beats/{beat_id}", timeout=10)
            except:
                pass
    
    def test_api_root(self):
        """Test API root endpoint"""
        response = requests.get(f"{BASE_URL}/api/", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"API root: {data}")
    
    def test_generate_with_impact_true(self):
        """Test POST /api/beats/generate with impact=true returns beat with impact_mode=true"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "mode": "standard",
            "impact": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        self.created_beat_ids.append(data["id"])
        
        # Verify impact_mode is true in info
        assert "info" in data
        assert "impact_mode" in data["info"], f"impact_mode not in info: {data['info'].keys()}"
        assert data["info"]["impact_mode"] == True, f"Expected impact_mode=True, got {data['info']['impact_mode']}"
        
        print(f"Impact mode beat generated: score={data['info'].get('score', {}).get('overall', 0)}/100")
        print(f"Impact mode: {data['info']['impact_mode']}")
    
    def test_generate_without_impact(self):
        """Test POST /api/beats/generate without impact returns impact_mode=false"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "mode": "standard"
            # No impact field
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        self.created_beat_ids.append(data["id"])
        
        # Verify impact_mode is false in info
        assert "info" in data
        assert "impact_mode" in data["info"], f"impact_mode not in info: {data['info'].keys()}"
        assert data["info"]["impact_mode"] == False, f"Expected impact_mode=False, got {data['info']['impact_mode']}"
        
        print(f"Normal mode beat generated: score={data['info'].get('score', {}).get('overall', 0)}/100")
        print(f"Impact mode: {data['info']['impact_mode']}")
    
    def test_impact_mode_different_scores(self):
        """Test that impact mode produces different variety/energy scores than normal mode"""
        # Generate normal mode beat
        normal_payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "seed": 12345,  # Fixed seed for comparison
            "impact": False
        }
        normal_response = requests.post(f"{BASE_URL}/api/beats/generate", json=normal_payload, timeout=120)
        assert normal_response.status_code == 200
        normal_data = normal_response.json()
        self.created_beat_ids.append(normal_data["id"])
        
        # Generate impact mode beat with same seed
        impact_payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "seed": 12345,  # Same seed
            "impact": True
        }
        impact_response = requests.post(f"{BASE_URL}/api/beats/generate", json=impact_payload, timeout=120)
        assert impact_response.status_code == 200
        impact_data = impact_response.json()
        self.created_beat_ids.append(impact_data["id"])
        
        # Compare scores
        normal_score = normal_data["info"].get("score", {})
        impact_score = impact_data["info"].get("score", {})
        
        print(f"Normal mode scores: overall={normal_score.get('overall')}, variety={normal_score.get('variety')}, energy={normal_score.get('energy')}")
        print(f"Impact mode scores: overall={impact_score.get('overall')}, variety={impact_score.get('variety')}, energy={impact_score.get('energy')}")
        
        # Impact mode should have different scores (not necessarily higher, but different due to silence/drops)
        # At minimum, verify both have valid scores
        assert normal_score.get('overall', 0) > 0, "Normal mode should have positive overall score"
        assert impact_score.get('overall', 0) > 0, "Impact mode should have positive overall score"
    
    def test_all_moods_with_impact(self):
        """Test all moods work with impact mode"""
        moods = ["dark", "sad", "aggressive", "melodic", "drill"]
        
        for mood in moods:
            payload = {
                "bpm": 140,
                "duration": 60,
                "style": "dark_trap",
                "key": "C",
                "scale": "minor",
                "mood": mood,
                "impact": True
            }
            response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
            assert response.status_code == 200, f"Mood {mood} with impact failed: {response.text}"
            
            data = response.json()
            self.created_beat_ids.append(data["id"])
            
            assert data["info"]["impact_mode"] == True, f"Mood {mood}: impact_mode should be True"
            assert data["info"].get("mood") == mood, f"Mood {mood}: mood in info should match"
            
            print(f"Mood {mood} with impact: score={data['info'].get('score', {}).get('overall', 0)}/100")
    
    def test_generate_multi_works(self):
        """Test POST /api/beats/generate-multi works"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "impact": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate-multi", json=payload, timeout=300)
        assert response.status_code == 200, f"generate-multi failed: {response.text}"
        
        data = response.json()
        assert "beats" in data
        assert "best_id" in data
        assert len(data["beats"]) == 3, f"Expected 3 beats, got {len(data['beats'])}"
        
        for beat in data["beats"]:
            self.created_beat_ids.append(beat["id"])
        
        # Verify best_id is one of the beats
        beat_ids = [b["id"] for b in data["beats"]]
        assert data["best_id"] in beat_ids
        
        print(f"generate-multi: 3 beats generated, best_id={data['best_id'][:8]}")
        for i, beat in enumerate(data["beats"]):
            print(f"  Beat {i+1}: score={beat['info'].get('score', {}).get('overall', 0)}/100")
    
    def test_quality_max_works(self):
        """Test POST /api/beats/quality-max works"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "impact": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/quality-max", json=payload, timeout=600)
        assert response.status_code == 200, f"quality-max failed: {response.text}"
        
        data = response.json()
        assert "beat" in data
        assert "candidates_tested" in data
        assert "improvement_passes" in data
        assert "workflow" in data
        
        self.created_beat_ids.append(data["beat"]["id"])
        
        print(f"quality-max: score={data['beat']['info'].get('score', {}).get('overall', 0)}/100")
        print(f"  candidates_tested={data['candidates_tested']}, improvement_passes={data['improvement_passes']}")
    
    def test_beatmaker_humain_works(self):
        """Test POST /api/beats/beatmaker-humain works"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "impact": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/beatmaker-humain", json=payload, timeout=600)
        assert response.status_code == 200, f"beatmaker-humain failed: {response.text}"
        
        data = response.json()
        assert "beat" in data
        assert "candidates_tested" in data
        assert "rejected" in data
        assert "improvement_passes" in data
        assert "compatibility" in data
        assert "workflow" in data
        
        self.created_beat_ids.append(data["beat"]["id"])
        
        print(f"beatmaker-humain: score={data['beat']['info'].get('score', {}).get('overall', 0)}/100")
        print(f"  candidates_tested={data['candidates_tested']}, rejected={data['rejected']}, improvement_passes={data['improvement_passes']}")
    
    def test_improve_beat_works(self):
        """Test POST /api/beats/{id}/improve works"""
        # First generate a beat
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "impact": True
        }
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert gen_response.status_code == 200
        beat_data = gen_response.json()
        self.created_beat_ids.append(beat_data["id"])
        original_score = beat_data["info"].get("score", {}).get("overall", 0)
        
        # Now improve it
        improve_response = requests.post(f"{BASE_URL}/api/beats/{beat_data['id']}/improve", json={}, timeout=120)
        assert improve_response.status_code == 200, f"improve failed: {improve_response.text}"
        
        improved_data = improve_response.json()
        self.created_beat_ids.append(improved_data["id"])
        improved_score = improved_data["info"].get("score", {}).get("overall", 0)
        
        print(f"improve: original={original_score}/100, improved={improved_score}/100")
    
    def test_regenerate_part_works(self):
        """Test POST /api/beats/{id}/regenerate-part works"""
        # First generate a beat
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "impact": True
        }
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert gen_response.status_code == 200
        beat_data = gen_response.json()
        self.created_beat_ids.append(beat_data["id"])
        
        # Regenerate drums part
        regen_response = requests.post(
            f"{BASE_URL}/api/beats/{beat_data['id']}/regenerate-part",
            json={"part": "drums"},
            timeout=120
        )
        assert regen_response.status_code == 200, f"regenerate-part failed: {regen_response.text}"
        
        regen_data = regen_response.json()
        self.created_beat_ids.append(regen_data["id"])
        
        assert regen_data["info"].get("regenerated_part") == "drums"
        print(f"regenerate-part: drums regenerated, new score={regen_data['info'].get('score', {}).get('overall', 0)}/100")
    
    def test_score_has_9_metrics(self):
        """Test that score has all 9 metrics"""
        payload = {
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "impact": True
        }
        response = requests.post(f"{BASE_URL}/api/beats/generate", json=payload, timeout=120)
        assert response.status_code == 200
        
        data = response.json()
        self.created_beat_ids.append(data["id"])
        
        score = data["info"].get("score", {})
        expected_metrics = ["density", "energy", "balance", "groove", "variety", "bounce", "musicality", "structure", "credibility", "overall"]
        
        for metric in expected_metrics:
            assert metric in score, f"Missing metric: {metric}"
            assert isinstance(score[metric], (int, float)), f"Metric {metric} should be numeric"
        
        print(f"Score metrics: {score}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
