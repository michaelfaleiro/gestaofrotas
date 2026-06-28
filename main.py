from fastapi import FastAPI, Depends
from database import engine, Base
import models

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.get("/")
def read_root():
    return {"message": "Fleet Management API"}
