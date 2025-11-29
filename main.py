from fastapi import FastAPI, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional
from functools import lru_cache
from sentence_transformers import SentenceTransformer, util
import torch
import numpy as np
from uuid import uuid4
import uvicorn


app = FastAPI()

jobs_db: List[dict] = []
model = None

class JobCreation(BaseModel):
    id: str
    title: str
    description: str

class MatchRequest(BaseModel):
    resume_text: str # The text of the resume to match against job descriptions
    top_n: Optional[int] = 5
    
class MatchResponse(BaseModel):
    id: str
    title: str
    # description: str
    score: float


@lru_cache(maxsize=1)
def load_model():
    return SentenceTransformer('all-MiniLM-L6-v2')


@app.on_event("startup")
async def startup_event():
    global model
    model = load_model()


@app.post("/jobs", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_jobs(jobs: JobCreation):
    '''Create a new job posting'''
    if any(job['id'] == jobs.id for job in jobs_db):
        return {"error": "Job with this ID already exists."}
    job_entry = jobs.dict()
    jobs_db.append(job_entry)
    return JSONResponse(status_code=status.HTTP_201_CREATED, content=job_entry)


@app.get("/jobs", status_code=status.HTTP_200_OK ,response_model=List[JobCreation])
async def get_jobs():
    '''List all job postings'''
    return JSONResponse(status_code=status.HTTP_200_OK, content=jobs_db)

@app.post("/match", status_code=status.HTTP_200_OK, response_model=List[MatchResponse])
async def match_jobs(request: MatchRequest):
    '''Match a resume against job postings'''
    if not model:
        return JSONResponse(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, content={"error": "Model not loaded."})
    
    if not jobs_db:
        return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"error":"no jobs found."})
    
    resume_embedding = model.encode(request.resume_text, convert_to_tensor=True)
    
    similarities = []
    for job in jobs_db:
        job_embedding = model.encode(job['description'], convert_to_tensor=True)
        similarity = util.pytorch_cos_sim(resume_embedding, job_embedding).item()
        similarities.append((similarity, job))
        
        similarities.sort(key=lambda x: x[0], reverse=True)
        
        top_n = min(request.top_n, len(similarities))
        results = []
        
        for job, score in similarities[:top_n]:
            results.append(MatchResponse(
                id=job['id'],
                title=job['title'],
                # description=job['description']
                score = round(max(score, 0.0), 4)
            ))
        
        return JSONResponse(status_code=status.HTTP_200_OK, content=[result.dict() for result in results])
    return JSONResponse(status_code=status.HTTP_400_BAD_REQUEST, content={"error":"no jobs found."})

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)