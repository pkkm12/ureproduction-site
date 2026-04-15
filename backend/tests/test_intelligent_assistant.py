"""
Test suite for Trap Studio Pro - Intelligent Assistant Features
Tests: generate-multi, improve, regenerate-part endpoints
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://trap-beat-generator-1.preview.emergentagent.com').rstrip('/')

class TestBeatGenerationWithScore:
    """Test basic beat generation returns score object"""
    
    def test_generate_beat_returns_score(self):
        """POST /api/beats/generate should return beat with score object"""
        response = requests.post(
            f"{BASE_URL}/api/beats/generate",
            json={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor"},
            timeout=120
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "id" in data, "Response should have id"
        assert "info" in data, "Response should have info"
        assert "score" in data["info"], "Info should have score object"
        
        score = data["info"]["score"]
        assert "density" in score, "Score should have density"
        assert "energy" in score, "Score should have energy"
        assert "groove" in score, "Score should have groove"
        assert "balance" in score, "Score should have balance"
        assert "overall" in score, "Score should have overall"
        
        # Verify score values are in valid range (0-100)
        for key in ["density", "energy", "groove", "balance", "overall"]:
            assert 0 <= score[key] <= 100, f"Score {key} should be 0-100, got {score[key]}"
        
        print(f"✓ Beat generated with score: {score}")
        return data["id"]


class TestMultiGeneration:
    """Test multi-generation endpoint (x3 button)"""
    
    def test_generate_multi_returns_3_beats(self):
        """POST /api/beats/generate-multi should return 3 beats with best_id"""
        response = requests.post(
            f"{BASE_URL}/api/beats/generate-multi",
            json={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor"},
            timeout=300  # 3 beats can take up to 60s each
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "beats" in data, "Response should have beats array"
        assert "best_id" in data, "Response should have best_id"
        
        beats = data["beats"]
        assert len(beats) == 3, f"Should have 3 beats, got {len(beats)}"
        
        # Verify each beat has score
        scores = []
        for i, beat in enumerate(beats):
            assert "id" in beat, f"Beat {i} should have id"
            assert "info" in beat, f"Beat {i} should have info"
            assert "score" in beat["info"], f"Beat {i} should have score"
            scores.append(beat["info"]["score"]["overall"])
            print(f"  Beat {i+1}: score={beat['info']['score']['overall']}")
        
        # Verify best_id matches highest score beat
        best_beat = beats[0]  # Should be sorted by score descending
        assert data["best_id"] == best_beat["id"], "best_id should match first beat (highest score)"
        
        # Verify beats are sorted by score (descending)
        assert scores == sorted(scores, reverse=True), "Beats should be sorted by score descending"
        
        print(f"✓ Multi-generation returned 3 beats, best score: {scores[0]}")
        return data


class TestBeatImprovement:
    """Test AI improvement endpoint"""
    
    @pytest.fixture
    def generated_beat_id(self):
        """Generate a beat to improve"""
        response = requests.post(
            f"{BASE_URL}/api/beats/generate",
            json={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor"},
            timeout=120
        )
        assert response.status_code == 200
        return response.json()["id"]
    
    def test_improve_beat(self, generated_beat_id):
        """POST /api/beats/{id}/improve should return improved beat"""
        response = requests.post(
            f"{BASE_URL}/api/beats/{generated_beat_id}/improve",
            json={},
            timeout=120
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "id" in data, "Response should have id"
        assert data["id"] != generated_beat_id, "Improved beat should have new id"
        assert "info" in data, "Response should have info"
        assert "improved_from" in data["info"], "Info should have improved_from field"
        assert data["info"]["improved_from"] == generated_beat_id, "improved_from should match original beat id"
        assert "score" in data["info"], "Improved beat should have score"
        
        print(f"✓ Beat improved: {generated_beat_id} → {data['id']}, score: {data['info']['score']['overall']}")
        return data
    
    def test_improve_nonexistent_beat(self):
        """POST /api/beats/nonexistent-id/improve should return 404"""
        response = requests.post(
            f"{BASE_URL}/api/beats/nonexistent-id-12345/improve",
            json={},
            timeout=30
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Improve nonexistent beat returns 404")


class TestPartialRegeneration:
    """Test partial regeneration endpoint"""
    
    @pytest.fixture
    def generated_beat_id(self):
        """Generate a beat to regenerate parts"""
        response = requests.post(
            f"{BASE_URL}/api/beats/generate",
            json={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor"},
            timeout=120
        )
        assert response.status_code == 200
        return response.json()["id"]
    
    def test_regenerate_drums(self, generated_beat_id):
        """POST /api/beats/{id}/regenerate-part with part='drums' should work"""
        response = requests.post(
            f"{BASE_URL}/api/beats/{generated_beat_id}/regenerate-part",
            json={"part": "drums"},
            timeout=120
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "id" in data, "Response should have id"
        assert data["id"] != generated_beat_id, "Regenerated beat should have new id"
        assert "info" in data, "Response should have info"
        assert "regenerated_part" in data["info"], "Info should have regenerated_part"
        assert data["info"]["regenerated_part"] == "drums", "regenerated_part should be 'drums'"
        assert "regenerated_from" in data["info"], "Info should have regenerated_from"
        assert data["info"]["regenerated_from"] == generated_beat_id
        assert "score" in data["info"], "Regenerated beat should have score"
        
        print(f"✓ Drums regenerated: {generated_beat_id} → {data['id']}")
        return data
    
    def test_regenerate_melody(self, generated_beat_id):
        """POST /api/beats/{id}/regenerate-part with part='melody' should work"""
        response = requests.post(
            f"{BASE_URL}/api/beats/{generated_beat_id}/regenerate-part",
            json={"part": "melody"},
            timeout=120
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["info"]["regenerated_part"] == "melody"
        print(f"✓ Melody regenerated: {generated_beat_id} → {data['id']}")
    
    def test_regenerate_bass(self, generated_beat_id):
        """POST /api/beats/{id}/regenerate-part with part='bass' should work"""
        response = requests.post(
            f"{BASE_URL}/api/beats/{generated_beat_id}/regenerate-part",
            json={"part": "bass"},
            timeout=120
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["info"]["regenerated_part"] == "bass"
        print(f"✓ Bass regenerated: {generated_beat_id} → {data['id']}")
    
    def test_regenerate_harmony(self, generated_beat_id):
        """POST /api/beats/{id}/regenerate-part with part='harmony' should work"""
        response = requests.post(
            f"{BASE_URL}/api/beats/{generated_beat_id}/regenerate-part",
            json={"part": "harmony"},
            timeout=120
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["info"]["regenerated_part"] == "harmony"
        print(f"✓ Harmony regenerated: {generated_beat_id} → {data['id']}")
    
    def test_regenerate_fx(self, generated_beat_id):
        """POST /api/beats/{id}/regenerate-part with part='fx' should work"""
        response = requests.post(
            f"{BASE_URL}/api/beats/{generated_beat_id}/regenerate-part",
            json={"part": "fx"},
            timeout=120
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["info"]["regenerated_part"] == "fx"
        print(f"✓ FX regenerated: {generated_beat_id} → {data['id']}")
    
    def test_regenerate_invalid_part(self, generated_beat_id):
        """POST /api/beats/{id}/regenerate-part with invalid part should return 400"""
        response = requests.post(
            f"{BASE_URL}/api/beats/{generated_beat_id}/regenerate-part",
            json={"part": "invalid_part"},
            timeout=30
        )
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        print("✓ Invalid part returns 400")
    
    def test_regenerate_nonexistent_beat(self):
        """POST /api/beats/nonexistent-id/regenerate-part should return 404"""
        response = requests.post(
            f"{BASE_URL}/api/beats/nonexistent-id-12345/regenerate-part",
            json={"part": "drums"},
            timeout=30
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print("✓ Regenerate nonexistent beat returns 404")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
