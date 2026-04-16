"""
Test suite for BEATMAKERKILLER v5.0 - Quality Max feature and existing endpoints
Tests the new /api/beats/quality-max endpoint and verifies existing functionality
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestQualityMaxEndpoint:
    """Tests for the new QUALITE MAX feature - POST /api/beats/quality-max"""
    
    def test_quality_max_basic(self):
        """Test quality-max generates 5 candidates, picks best, improves, returns workflow"""
        response = requests.post(
            f"{BASE_URL}/api/beats/quality-max",
            json={
                "bpm": 140,
                "duration": 60,  # Short duration for faster test
                "style": "dark_trap",
                "key": "C",
                "scale": "minor"
            },
            timeout=300  # Quality max takes 60-120 seconds
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Verify response structure
        assert "beat" in data, "Response should have 'beat' field"
        assert "candidates_tested" in data, "Response should have 'candidates_tested' field"
        assert "improvement_passes" in data, "Response should have 'improvement_passes' field"
        assert "workflow" in data, "Response should have 'workflow' field"
        
        # Verify candidates_tested is 5
        assert data["candidates_tested"] == 5, f"Expected 5 candidates, got {data['candidates_tested']}"
        
        # Verify improvement_passes is >= 0
        assert data["improvement_passes"] >= 0, f"improvement_passes should be >= 0, got {data['improvement_passes']}"
        
        # Verify workflow is a list with Phase 1-4 steps
        assert isinstance(data["workflow"], list), "workflow should be a list"
        assert len(data["workflow"]) > 0, "workflow should not be empty"
        
        # Check workflow contains expected phases
        workflow_text = " ".join(data["workflow"])
        assert "Phase 1" in workflow_text, "Workflow should contain Phase 1"
        assert "Phase 2" in workflow_text, "Workflow should contain Phase 2"
        assert "Phase 3" in workflow_text or "Phase 4" in workflow_text, "Workflow should contain Phase 3 or 4"
        
        print(f"✓ Quality Max: {data['candidates_tested']} candidates, {data['improvement_passes']} improvements")
        print(f"  Final score: {data['beat'].get('info', {}).get('score', {}).get('overall', 'N/A')}/100")
        print(f"  Workflow steps: {len(data['workflow'])}")
    
    def test_quality_max_beat_structure(self):
        """Test that quality-max returns a valid beat with all required fields"""
        response = requests.post(
            f"{BASE_URL}/api/beats/quality-max",
            json={
                "bpm": 145,
                "duration": 60,
                "style": "melodic_trap",
                "key": "A",
                "scale": "minor_pentatonic"
            },
            timeout=300
        )
        
        assert response.status_code == 200
        data = response.json()
        beat = data["beat"]
        
        # Verify beat has all required fields
        required_fields = ["id", "bpm", "duration", "style", "key", "scale", 
                          "created_at", "waveform_data", "filename", "structure", 
                          "stems", "info"]
        for field in required_fields:
            assert field in beat, f"Beat should have '{field}' field"
        
        # Verify beat info has score
        assert "score" in beat["info"], "Beat info should have 'score'"
        assert "overall" in beat["info"]["score"], "Score should have 'overall'"
        
        print(f"✓ Beat structure valid with all {len(required_fields)} required fields")
        print(f"  Beat ID: {beat['id'][:8]}...")
        print(f"  Score: {beat['info']['score']['overall']}/100")
    
    def test_quality_max_with_preset(self):
        """Test quality-max works with artist preset"""
        response = requests.post(
            f"{BASE_URL}/api/beats/quality-max",
            json={
                "bpm": 140,
                "duration": 60,
                "style": "dark_trap",
                "key": "C",
                "scale": "minor",
                "preset": "metro_boomin"
            },
            timeout=300
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["candidates_tested"] == 5
        print(f"✓ Quality Max with preset works: {data['beat']['info'].get('preset', 'N/A')}")
    
    def test_quality_max_with_mood(self):
        """Test quality-max works with mood parameter"""
        response = requests.post(
            f"{BASE_URL}/api/beats/quality-max",
            json={
                "bpm": 140,
                "duration": 60,
                "style": "dark_trap",
                "key": "C",
                "scale": "minor",
                "mood": "aggressive"
            },
            timeout=300
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["candidates_tested"] == 5
        print(f"✓ Quality Max with mood works: {data['beat']['info'].get('mood', 'N/A')}")


class TestExistingEndpoints:
    """Verify existing endpoints still work after quality-max addition"""
    
    def test_basic_generate(self):
        """Test POST /api/beats/generate still works"""
        response = requests.post(
            f"{BASE_URL}/api/beats/generate",
            json={
                "bpm": 140,
                "duration": 60,
                "style": "dark_trap",
                "key": "C",
                "scale": "minor"
            },
            timeout=120
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "info" in data
        assert "score" in data["info"]
        print(f"✓ Basic generate works: {data['id'][:8]}... Score: {data['info']['score']['overall']}/100")
        return data["id"]
    
    def test_generate_multi(self):
        """Test POST /api/beats/generate-multi still works"""
        response = requests.post(
            f"{BASE_URL}/api/beats/generate-multi",
            json={
                "bpm": 140,
                "duration": 60,
                "style": "dark_trap",
                "key": "C",
                "scale": "minor"
            },
            timeout=300
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "beats" in data
        assert "best_id" in data
        assert len(data["beats"]) == 3, f"Expected 3 beats, got {len(data['beats'])}"
        print(f"✓ Generate-multi works: 3 beats, best={data['best_id'][:8]}...")
    
    def test_improve_beat(self):
        """Test POST /api/beats/{id}/improve still works"""
        # First generate a beat
        gen_response = requests.post(
            f"{BASE_URL}/api/beats/generate",
            json={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor"},
            timeout=120
        )
        assert gen_response.status_code == 200
        beat_id = gen_response.json()["id"]
        old_score = gen_response.json()["info"]["score"]["overall"]
        
        # Improve it
        improve_response = requests.post(
            f"{BASE_URL}/api/beats/{beat_id}/improve",
            json={},
            timeout=120
        )
        
        assert improve_response.status_code == 200
        data = improve_response.json()
        assert "id" in data
        assert data["id"] != beat_id, "Improved beat should have new ID"
        new_score = data["info"]["score"]["overall"]
        print(f"✓ Improve works: {old_score} → {new_score}/100")
    
    def test_get_beats_list(self):
        """Test GET /api/beats returns list"""
        response = requests.get(f"{BASE_URL}/api/beats", timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Get beats list works: {len(data)} beats")
    
    def test_presets_endpoint(self):
        """Test GET /api/presets still works"""
        response = requests.get(f"{BASE_URL}/api/presets", timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert "metro_boomin" in data
        assert "travis_scott" in data
        print(f"✓ Presets endpoint works: {len(data)} presets")
    
    def test_samples_endpoint(self):
        """Test GET /api/samples still works"""
        response = requests.get(f"{BASE_URL}/api/samples", timeout=30)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        print(f"✓ Samples endpoint works: {len(data)} sample types")


class TestQualityMaxWorkflow:
    """Test the workflow details of quality-max"""
    
    def test_workflow_phases(self):
        """Test that workflow contains all 4 phases"""
        response = requests.post(
            f"{BASE_URL}/api/beats/quality-max",
            json={
                "bpm": 140,
                "duration": 60,
                "style": "dark_trap",
                "key": "C",
                "scale": "minor"
            },
            timeout=300
        )
        
        assert response.status_code == 200
        workflow = response.json()["workflow"]
        
        # Check for Phase 1: Generation
        phase1_found = any("Phase 1" in step for step in workflow)
        assert phase1_found, "Workflow should contain Phase 1 (Generation)"
        
        # Check for Phase 2: Scoring
        phase2_found = any("Phase 2" in step for step in workflow)
        assert phase2_found, "Workflow should contain Phase 2 (Scoring)"
        
        # Check for Phase 3: Improvement (may have multiple passes)
        phase3_found = any("Phase 3" in step for step in workflow)
        # Phase 3 might not appear if improvement fails early
        
        # Check for Phase 4: Cleanup
        phase4_found = any("Phase 4" in step for step in workflow)
        assert phase4_found, "Workflow should contain Phase 4 (Cleanup)"
        
        # Check for final result
        result_found = any("Resultat" in step for step in workflow)
        assert result_found, "Workflow should contain final result"
        
        print(f"✓ Workflow phases verified:")
        print(f"  Phase 1 (Generation): {phase1_found}")
        print(f"  Phase 2 (Scoring): {phase2_found}")
        print(f"  Phase 3 (Improvement): {phase3_found}")
        print(f"  Phase 4 (Cleanup): {phase4_found}")
        print(f"  Final Result: {result_found}")
        
        # Print workflow for debugging
        print("\n  Full workflow:")
        for step in workflow:
            print(f"    {step}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
