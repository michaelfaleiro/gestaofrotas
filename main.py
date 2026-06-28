from fastapi import FastAPI, Depends, Request
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session
from database import engine, Base, get_db
import models

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

templates = Jinja2Templates(directory="templates")

@app.get("/")
def dashboard(request: Request, db: Session = Depends(get_db)):
    veiculos = db.query(models.Veiculo).all()
    return templates.TemplateResponse("index.html", {"request": request, "veiculos": veiculos})
