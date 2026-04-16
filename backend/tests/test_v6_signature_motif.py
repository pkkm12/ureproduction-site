"""
BeatmakerKiller v6 Engine Tests - Signature Motif System
Tests for: signature motif, organic groove, deep section variations, mood system
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestV6SignatureMotifSystem:
    """Tests for v6 signature motif system - melody identity that evolves across sections"""
    
    def test_generate_beat_has_signature(self):
        """POST /api/beats/generate returns beat with has_signature=true in info"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "mode": "standard"
        }, timeout=60)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify beat structure
        assert "id" in data
        assert "info" in data
        
        # Key v6 feature: has_signature should be true
        info = data["info"]
        assert "has_signature" in info, "Missing has_signature in info"
        assert info["has_signature"] == True, f"Expected has_signature=True, got {info['has_signature']}"
        
        # Verify score still has 9 metrics
        assert "score" in info
        score = info["score"]
        expected_metrics = ["density", "energy", "balance", "groove", "variety", "bounce", "musicality", "structure", "credibility", "overall"]
        for metric in expected_metrics:
            assert metric in score, f"Missing metric: {metric}"
        
        print(f"✓ Beat generated with signature: {data['id'][:8]}, score: {score['overall']}/100")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{data['id']}")


class TestV6MoodSystem:
    """Tests for all 5 moods with signature motif"""
    
    @pytest.mark.parametrize("mood", ["dark", "sad", "aggressive", "melodic", "drill"])
    def test_mood_generates_with_signature(self, mood):
        """Each mood should generate beat with has_signature=true"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor",
            "mood": mood
        }, timeout=60)
        
        assert response.status_code == 200, f"Mood {mood} failed: {response.status_code}"
        data = response.json()
        
        info = data["info"]
        assert info.get("has_signature") == True, f"Mood {mood}: expected has_signature=True"
        assert info.get("mood") == mood, f"Expected mood={mood}, got {info.get('mood')}"
        
        print(f"✓ Mood '{mood}' generated with signature, score: {info['score']['overall']}/100")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{data['id']}")


class TestV6MultiGeneration:
    """Tests for multi-generation with signature motif"""
    
    def test_generate_multi_works(self):
        """POST /api/beats/generate-multi generates 3 beats with signatures"""
        response = requests.post(f"{BASE_URL}/api/beats/generate-multi", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=180)
        
        assert response.status_code == 200, f"Multi-gen failed: {response.status_code}"
        data = response.json()
        
        assert "beats" in data
        assert "best_id" in data
        assert len(data["beats"]) == 3, f"Expected 3 beats, got {len(data['beats'])}"
        
        # All beats should have signature
        for i, beat in enumerate(data["beats"]):
            info = beat.get("info", {})
            assert info.get("has_signature") == True, f"Beat {i+1} missing signature"
            print(f"  Beat {i+1}: score={info['score']['overall']}/100, has_signature={info['has_signature']}")
        
        print(f"✓ Multi-gen: 3 beats generated, best_id={data['best_id'][:8]}")
        
        # Cleanup
        for beat in data["beats"]:
            requests.delete(f"{BASE_URL}/api/beats/{beat['id']}")


class TestV6QualityMax:
    """Tests for quality-max endpoint with signature motif"""
    
    def test_quality_max_works(self):
        """POST /api/beats/quality-max generates high-quality beat with signature"""
        response = requests.post(f"{BASE_URL}/api/beats/quality-max", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=300)
        
        assert response.status_code == 200, f"Quality-max failed: {response.status_code}"
        data = response.json()
        
        assert "beat" in data
        assert "candidates_tested" in data
        assert "improvement_passes" in data
        assert "workflow" in data
        
        beat = data["beat"]
        info = beat.get("info", {})
        assert info.get("has_signature") == True, "Quality-max beat missing signature"
        
        print(f"✓ Quality-max: score={info['score']['overall']}/100, candidates={data['candidates_tested']}, passes={data['improvement_passes']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{beat['id']}")


class TestV6BeatmakerHumain:
    """Tests for beatmaker-humain full pipeline with signature motif"""
    
    def test_beatmaker_humain_works(self):
        """POST /api/beats/beatmaker-humain runs full autonomous pipeline"""
        response = requests.post(f"{BASE_URL}/api/beats/beatmaker-humain", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap",
            "key": "C",
            "scale": "minor"
        }, timeout=300)
        
        assert response.status_code == 200, f"Beatmaker-humain failed: {response.status_code}"
        data = response.json()
        
        assert "beat" in data
        assert "candidates_tested" in data
        assert "rejected" in data
        assert "improvement_passes" in data
        assert "compatibility" in data
        assert "workflow" in data
        
        beat = data["beat"]
        info = beat.get("info", {})
        assert info.get("has_signature") == True, "Beatmaker-humain beat missing signature"
        
        # Verify workflow has PHASE steps
        workflow = data["workflow"]
        phase_count = sum(1 for step in workflow if step.startswith("PHASE"))
        assert phase_count >= 4, f"Expected at least 4 PHASE steps, got {phase_count}"
        
        print(f"✓ Beatmaker-humain: score={info['score']['overall']}/100, rejected={data['rejected']}, passes={data['improvement_passes']}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{beat['id']}")


class TestV6ImproveAndRegenerate:
    """Tests for improve and regenerate-part endpoints"""
    
    def test_improve_beat_works(self):
        """POST /api/beats/{id}/improve improves existing beat"""
        # First generate a beat
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=60)
        assert gen_response.status_code == 200
        original = gen_response.json()
        original_score = original["info"]["score"]["overall"]
        
        # Improve it
        improve_response = requests.post(f"{BASE_URL}/api/beats/{original['id']}/improve", timeout=120)
        assert improve_response.status_code == 200, f"Improve failed: {improve_response.status_code}"
        
        improved = improve_response.json()
        improved_score = improved["info"]["score"]["overall"]
        
        # Should have signature
        assert improved["info"].get("has_signature") == True
        
        print(f"✓ Improve: {original_score} → {improved_score}/100")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{original['id']}")
        requests.delete(f"{BASE_URL}/api/beats/{improved['id']}")
    
    def test_regenerate_part_works(self):
        """POST /api/beats/{id}/regenerate-part regenerates specific stem"""
        # First generate a beat
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=60)
        assert gen_response.status_code == 200
        original = gen_response.json()
        
        # Regenerate drums
        regen_response = requests.post(
            f"{BASE_URL}/api/beats/{original['id']}/regenerate-part",
            json={"part": "drums"},
            timeout=120
        )
        assert regen_response.status_code == 200, f"Regenerate-part failed: {regen_response.status_code}"
        
        regenerated = regen_response.json()
        
        # Should have signature
        assert regenerated["info"].get("has_signature") == True
        assert regenerated["info"].get("regenerated_part") == "drums"
        
        print(f"✓ Regenerate-part (drums): new beat {regenerated['id'][:8]}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{original['id']}")
        requests.delete(f"{BASE_URL}/api/beats/{regenerated['id']}")


class TestV6ScoreMetrics:
    """Tests for 9-metric scoring system"""
    
    def test_score_has_9_metrics(self):
        """Score should have all 9 metrics plus overall"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140,
            "duration": 60,
            "style": "dark_trap"
        }, timeout=60)
        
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
            assert 0 <= score[metric] <= 100, f"Metric {metric} out of range: {score[metric]}"
        
        print(f"✓ Score has all 9 metrics: {score}")
        
        # Cleanup
        requests.delete(f"{BASE_URL}/api/beats/{data['id']}")


class TestV6APIHealth:
    """Basic API health checks"""
    
    def test_api_root(self):
        """GET /api/ returns message"""
        response = requests.get(f"{BASE_URL}/api/")
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        print(f"✓ API root: {data['message']}")
    
    def test_presets_endpoint(self):
        """GET /api/presets returns artist presets"""
        response = requests.get(f"{BASE_URL}/api/presets")
        assert response.status_code == 200
        data = response.json()
        assert "metro_boomin" in data
        assert "travis_scott" in data
        print(f"✓ Presets: {list(data.keys())}")
    
    def test_samples_endpoint(self):
        """GET /api/samples returns sample list"""
        response = requests.get(f"{BASE_URL}/api/samples")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Samples: {len(data)} types")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
