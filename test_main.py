import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_create_job():
    job_data = {
        "id": "job1",
        "title": "Software Engineer",
        "description": "Develop and maintain software applications."
    }
    response = client.post("/jobs", json=job_data)
    assert response.status_code == 201
    assert response.json()['job1'] == 'job1'

def test_list_jobs():
    client.post("/jobs", json={
        "id": "job2",
        "title": "Software Engineer",
        "description": "Develop and maintain software applications."
    })
    
    response = client.get("/jobs")
    assert response.status_code == 200
    assert len(response.json()) >= 1  # At least one job should exist
    
def test_match_jobs():
    from main import jobs_db
    jobs_db.clear()  # Clear existing jobs for a clean test environment
    
    # First, create some jobs
    client.post("/jobs", json={
        "id": "job3",
        "title": "Data Scientist",
        "description": "Analyze data to gain insights."
    })
    client.post("/jobs", json={
        "id": "job4",
        "title": "Backend Developer",
        "description": "Build and maintain backend services."
    })
    
    # Now, test matching
    match_request = {
        "resume_text": "Experienced in data analysis and machine learning.",
        "top_n": 2
    }
    
    response = client.post("/match", json=match_request)
    assert response.status_code == 200
    matches = response.json()
    assert len(matches) <= 2  # Should return at most top_n matches
    for match in matches:
        assert match['score'] >= 0.0
        assert match['score'] <= 1.0
    
def test_match_no_jobs():
    from main import jobs_db
    jobs_db.clear()  # Ensure no jobs exist
    
    match_request = {
        "resume_text": "Looking for opportunities in software development.",
        "top_n": 3
    }
    
    response = client.post("/match", json=match_request)
    assert response.status_code == 200
    matches = response.json()
    assert len(matches.json()) <= 10
    # Should return an empty list when no jobs are available