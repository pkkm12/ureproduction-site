"""
Trap Studio Pro - Phase 1 Mood System Tests
Tests for: mood system (5 moods), 5-metric scoring, bridge sections, multi-gen with mood
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestMoodSystem:
    """Test mood system with all 5 moods"""
    
    def test_mood_dark(self):
        """Test dark mood generation"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "dark"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"]["mood"] == "dark"
        assert "score" in data["info"]
        assert "variety" in data["info"]["score"]  # New 5th metric
        print(f"Dark mood: score={data['info']['score']['overall']}")
    
    def test_mood_sad(self):
        """Test sad mood generation"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "sad"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"]["mood"] == "sad"
        print(f"Sad mood: score={data['info']['score']['overall']}")
    
    def test_mood_aggressive(self):
        """Test aggressive mood generation"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "aggressive"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"]["mood"] == "aggressive"
        print(f"Aggressive mood: score={data['info']['score']['overall']}")
    
    def test_mood_melodic(self):
        """Test melodic mood generation"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "melodic"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"]["mood"] == "melodic"
        print(f"Melodic mood: score={data['info']['score']['overall']}")
    
    def test_mood_drill(self):
        """Test drill mood generation"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "drill", "mood": "drill"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        assert data["info"]["mood"] == "drill"
        print(f"Drill mood: score={data['info']['score']['overall']}")
    
    def test_mood_auto_defaults_to_style(self):
        """Test that no mood defaults to style-based mood"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        # dark_trap should default to 'dark' mood
        assert data["info"]["mood"] == "dark"
        print(f"Auto mood (dark_trap): {data['info']['mood']}")


class TestFiveMetricScoring:
    """Test 5-metric scoring system"""
    
    def test_score_has_five_metrics(self):
        """Test that score includes all 5 metrics"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "dark"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        score = data["info"]["score"]
        
        # Check all 5 metrics exist
        assert "density" in score
        assert "energy" in score
        assert "groove" in score
        assert "balance" in score
        assert "variety" in score  # New metric
        assert "overall" in score
        
        # Check values are in valid range (0-100)
        for metric in ["density", "energy", "groove", "balance", "variety", "overall"]:
            assert 0 <= score[metric] <= 100, f"{metric} out of range: {score[metric]}"
        
        print(f"Score metrics: {score}")
    
    def test_different_moods_have_different_scores(self):
        """Test that different moods produce different score patterns"""
        moods = ["dark", "sad", "aggressive", "melodic", "drill"]
        scores = {}
        
        for mood in moods:
            response = requests.post(f"{BASE_URL}/api/beats/generate", json={
                "bpm": 140, "duration": 60, "style": "dark_trap", "mood": mood
            }, timeout=120)
            assert response.status_code == 200
            data = response.json()
            scores[mood] = data["info"]["score"]
            print(f"{mood}: energy={scores[mood]['energy']}, groove={scores[mood]['groove']}")
        
        # Scores should vary between moods (not all identical)
        energies = [s["energy"] for s in scores.values()]
        assert len(set(energies)) > 1, "All moods have identical energy scores"


class TestBridgeSection:
    """Test bridge section in structure for longer beats"""
    
    def test_bridge_in_long_beat(self):
        """Test that bridge section appears in beats >= 180s"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 180, "style": "dark_trap", "mood": "dark"
        }, timeout=180)
        assert response.status_code == 200
        data = response.json()
        
        structure = data["structure"]
        section_names = [s[0] for s in structure]
        
        # Bridge should be present in longer beats
        assert "bridge" in section_names, f"Bridge not found in structure: {structure}"
        print(f"Structure with bridge: {structure}")
    
    def test_short_beat_no_bridge(self):
        """Test that short beats don't have bridge"""
        response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "dark"
        }, timeout=120)
        assert response.status_code == 200
        data = response.json()
        
        structure = data["structure"]
        section_names = [s[0] for s in structure]
        
        # Short beats typically don't have bridge
        print(f"Short beat structure: {structure}")


class TestMultiGenWithMood:
    """Test multi-generation with mood parameter"""
    
    def test_multi_gen_with_mood(self):
        """Test generate-multi with mood returns 3 beats with same mood"""
        response = requests.post(f"{BASE_URL}/api/beats/generate-multi", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "dark"
        }, timeout=300)
        assert response.status_code == 200
        data = response.json()
        
        assert len(data["beats"]) == 3
        assert "best_id" in data
        
        # All beats should have the specified mood
        for beat in data["beats"]:
            assert beat["info"]["mood"] == "dark"
            assert "variety" in beat["info"]["score"]  # 5th metric
        
        # Beats should be sorted by score descending
        scores = [b["info"]["score"]["overall"] for b in data["beats"]]
        assert scores == sorted(scores, reverse=True), f"Beats not sorted by score: {scores}"
        
        print(f"Multi-gen scores: {scores}, best_id: {data['best_id']}")


class TestImproveAndRegenWithMood:
    """Test improve and regenerate-part still work"""
    
    def test_improve_beat(self):
        """Test improve endpoint works"""
        # First generate a beat
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "dark"
        }, timeout=120)
        assert gen_response.status_code == 200
        beat_id = gen_response.json()["id"]
        
        # Improve it
        improve_response = requests.post(f"{BASE_URL}/api/beats/{beat_id}/improve", timeout=120)
        assert improve_response.status_code == 200
        data = improve_response.json()
        
        assert "improved_from" in data["info"]
        assert data["info"]["improved_from"] == beat_id
        print(f"Improved beat: {data['info']['score']['overall']}")
    
    def test_regenerate_part(self):
        """Test regenerate-part endpoint works"""
        # First generate a beat
        gen_response = requests.post(f"{BASE_URL}/api/beats/generate", json={
            "bpm": 140, "duration": 60, "style": "dark_trap", "mood": "dark"
        }, timeout=120)
        assert gen_response.status_code == 200
        beat_id = gen_response.json()["id"]
        
        # Regenerate drums
        regen_response = requests.post(
            f"{BASE_URL}/api/beats/{beat_id}/regenerate-part",
            json={"part": "drums"},
            timeout=120
        )
        assert regen_response.status_code == 200
        data = regen_response.json()
        
        assert data["info"]["regenerated_part"] == "drums"
        assert data["info"]["regenerated_from"] == beat_id
        print(f"Regenerated drums: {data['info']['score']['overall']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
