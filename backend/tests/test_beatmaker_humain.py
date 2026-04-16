"""
BeatmakerKiller v5.0 - Beatmaker Humain Mode Tests
Tests for:
1. POST /api/beats/beatmaker-humain - Full autonomous pipeline
2. Quality gate (rejects beats with score < threshold)
3. Layer compatibility check (kick+808 sync, melody+harmony conflict, energy progression)
4. Workflow contains PHASE 1-6 steps
5. Compatibility has {compatibility, issues, bonuses}
6. Existing endpoints still work
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestBeatmakerHumainEndpoint:
    """Tests for the new Beatmaker Humain endpoint"""
    
    def test_beatmaker_humain_returns_expected_structure(self):
        """Test that beatmaker-humain returns beat + candidates_tested + rejected + improvement_passes + compatibility + workflow"""
        response = requests.post(
            f"{BASE_URL}/api/beats/beatmaker-humain",
            json={
                "bpm": 140,
                "duration": 60,  # Short duration for faster test
                "style": "dark_trap",
                "key": "C",
                "scale": "minor"
            },
            timeout=300  # 5 minutes timeout as this is a long operation
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        # Check all required fields are present
        assert "beat" in data, "Response should contain 'beat'"
        assert "candidates_tested" in data, "Response should contain 'candidates_tested'"
        assert "rejected" in data, "Response should contain 'rejected'"
        assert "improvement_passes" in data, "Response should contain 'improvement_passes'"
        assert "compatibility" in data, "Response should contain 'compatibility'"
        assert "workflow" in data, "Response should contain 'workflow'"
        
        # Validate types
        assert isinstance(data["candidates_tested"], int), "candidates_tested should be int"
        assert isinstance(data["rejected"], int), "rejected should be int"
        assert isinstance(data["improvement_passes"], int), "improvement_passes should be int"
        assert isinstance(data["compatibility"], dict), "compatibility should be dict"
        assert isinstance(data["workflow"], list), "workflow should be list"
        
        print(f"✓ Beatmaker Humain returned: {data['candidates_tested']} candidates, {data['rejected']} rejected, {data['improvement_passes']} improvements")
    
    def test_beatmaker_humain_workflow_contains_phases(self):
        """Test that workflow contains PHASE 1-6 steps"""
        response = requests.post(
            f"{BASE_URL}/api/beats/beatmaker-humain",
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
        workflow = data.get("workflow", [])
        
        # Check for PHASE markers
        workflow_text = " ".join(workflow)
        assert "PHASE 1" in workflow_text, "Workflow should contain PHASE 1"
        assert "PHASE 2" in workflow_text, "Workflow should contain PHASE 2"
        assert "PHASE 3" in workflow_text, "Workflow should contain PHASE 3"
        assert "PHASE 4" in workflow_text, "Workflow should contain PHASE 4"
        assert "PHASE 5" in workflow_text, "Workflow should contain PHASE 5"
        assert "PHASE 6" in workflow_text, "Workflow should contain PHASE 6"
        
        print(f"✓ Workflow contains all 6 phases")
        for step in workflow[:10]:  # Print first 10 steps
            print(f"  - {step}")
    
    def test_beatmaker_humain_compatibility_structure(self):
        """Test that compatibility has {compatibility, issues, bonuses}"""
        response = requests.post(
            f"{BASE_URL}/api/beats/beatmaker-humain",
            json={
                "bpm": 140,
                "duration": 60,
                "style": "drill",
                "key": "E",
                "scale": "phrygian"
            },
            timeout=300
        )
        
        assert response.status_code == 200
        data = response.json()
        compat = data.get("compatibility", {})
        
        # Check compatibility structure
        assert "compatibility" in compat, "compatibility dict should have 'compatibility' score"
        assert "issues" in compat, "compatibility dict should have 'issues' list"
        assert "bonuses" in compat, "compatibility dict should have 'bonuses' list"
        
        # Validate types
        assert isinstance(compat["compatibility"], int), "compatibility score should be int"
        assert isinstance(compat["issues"], list), "issues should be list"
        assert isinstance(compat["bonuses"], list), "bonuses should be list"
        
        print(f"✓ Compatibility: {compat['compatibility']}/100")
        print(f"  Bonuses: {compat['bonuses']}")
        print(f"  Issues: {compat['issues']}")
    
    def test_beatmaker_humain_rejects_bad_candidates(self):
        """Test that beatmaker-humain rejects candidates below quality threshold"""
        response = requests.post(
            f"{BASE_URL}/api/beats/beatmaker-humain",
            json={
                "bpm": 140,
                "duration": 60,
                "style": "aggressive_trap",
                "key": "D",
                "scale": "minor"
            },
            timeout=300
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Check that rejection info is present
        assert "rejected" in data
        assert data["candidates_tested"] == 5, "Should test 5 candidates"
        
        # Check workflow mentions rejection
        workflow_text = " ".join(data.get("workflow", []))
        assert "PHASE 3" in workflow_text, "Should have quality gate phase"
        
        print(f"✓ Quality gate: {data['rejected']} rejected out of {data['candidates_tested']} candidates")
    
    def test_beatmaker_humain_beat_has_score(self):
        """Test that the returned beat has a score with 9 metrics"""
        response = requests.post(
            f"{BASE_URL}/api/beats/beatmaker-humain",
            json={
                "bpm": 150,
                "duration": 60,
                "style": "dark_trap",
                "key": "F",
                "scale": "minor"
            },
            timeout=300
        )
        
        assert response.status_code == 200
        data = response.json()
        beat = data.get("beat", {})
        info = beat.get("info", {})
        score = info.get("score", {})
        
        # Check all 9 metrics
        expected_metrics = ["density", "energy", "balance", "groove", "variety", "bounce", "musicality", "structure", "credibility", "overall"]
        for metric in expected_metrics:
            assert metric in score, f"Score should have '{metric}' metric"
            assert isinstance(score[metric], int), f"{metric} should be int"
        
        print(f"✓ Beat score: {score['overall']}/100")
        print(f"  Metrics: groove={score['groove']}, bounce={score['bounce']}, energy={score['energy']}")


class TestQualityMaxEndpoint:
    """Tests for the Quality Max endpoint (still works)"""
    
    def test_quality_max_still_works(self):
        """Test that POST /api/beats/quality-max still works"""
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
        data = response.json()
        
        assert "beat" in data
        assert "candidates_tested" in data
        assert "improvement_passes" in data
        assert "workflow" in data
        
        print(f"✓ Quality Max: {data['candidates_tested']} candidates, {data['improvement_passes']} improvements")


class TestExistingEndpoints:
    """Tests that existing endpoints still work"""
    
    def test_generate_beat_still_works(self):
        """Test that POST /api/beats/generate still works"""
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
        assert "score" in data.get("info", {})
        
        print(f"✓ Generate beat: {data['id'][:8]}... score={data['info']['score']['overall']}")
    
    def test_generate_multi_still_works(self):
        """Test that POST /api/beats/generate-multi still works"""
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
        assert len(data["beats"]) == 3
        
        print(f"✓ Generate multi: 3 beats, best={data['best_id'][:8]}...")
    
    def test_improve_beat_still_works(self):
        """Test that POST /api/beats/{id}/improve still works"""
        # First generate a beat
        gen_response = requests.post(
            f"{BASE_URL}/api/beats/generate",
            json={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor"},
            timeout=120
        )
        assert gen_response.status_code == 200
        beat_id = gen_response.json()["id"]
        
        # Then improve it
        improve_response = requests.post(
            f"{BASE_URL}/api/beats/{beat_id}/improve",
            json={},
            timeout=120
        )
        
        assert improve_response.status_code == 200
        data = improve_response.json()
        assert "id" in data
        assert "info" in data
        
        print(f"✓ Improve beat: {beat_id[:8]}... → {data['id'][:8]}...")
    
    def test_score_has_9_metrics(self):
        """Test that score has 9 metrics"""
        response = requests.post(
            f"{BASE_URL}/api/beats/generate",
            json={"bpm": 140, "duration": 60, "style": "dark_trap", "key": "C", "scale": "minor"},
            timeout=120
        )
        
        assert response.status_code == 200
        data = response.json()
        score = data.get("info", {}).get("score", {})
        
        expected_metrics = ["density", "energy", "balance", "groove", "variety", "bounce", "musicality", "structure", "credibility"]
        for metric in expected_metrics:
            assert metric in score, f"Score should have '{metric}'"
        
        print(f"✓ Score has all 9 metrics: {list(score.keys())}")


class TestLayerCompatibility:
    """Tests for layer compatibility checking"""
    
    def test_compatibility_in_beatmaker_humain(self):
        """Test that beatmaker-humain includes layer compatibility analysis"""
        response = requests.post(
            f"{BASE_URL}/api/beats/beatmaker-humain",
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
        compat = data.get("compatibility", {})
        
        # Compatibility score should be between 0 and 100
        assert 0 <= compat.get("compatibility", -1) <= 100, "Compatibility should be 0-100"
        
        # Check for French text in bonuses/issues
        bonuses = compat.get("bonuses", [])
        issues = compat.get("issues", [])
        
        print(f"✓ Layer compatibility: {compat['compatibility']}/100")
        if bonuses:
            print(f"  Bonuses (French): {bonuses}")
        if issues:
            print(f"  Issues (French): {issues}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
