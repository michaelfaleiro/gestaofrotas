# Gestão de Frota Municipal - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a functional prototype for municipal fleet management using FastAPI and Jinja2.

**Architecture:** Modular backend (FastAPI) and frontend (Jinja2 SSR). SQLite for database storage. Central dashboard for monitoring.

**Tech Stack:** Python 3.10+, FastAPI, Jinja2, SQLAlchemy (ORM), SQLite, Uvicorn.

## Global Constraints

- Python 3.10+
- FastAPI framework
- Jinja2 for templates
- SQLite database
- No real-time telematics integration (use manual inputs)

---

### Task 1: Scaffolding and Setup

**Files:**
- Create: `requirements.txt`
- Create: `main.py`
- Create: `models.py`
- Create: `database.py`

**Interfaces:**
- Produces: SQLite connection and base FastAPI app configuration.

- [ ] **Step 1: Create requirements.txt**

```text
fastapi
uvicorn
jinja2
sqlalchemy
```

- [ ] **Step 2: Create database.py**

```python
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "sqlite:///./fleet.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

- [ ] **Step 3: Create models.py**

```python
from sqlalchemy import Column, Integer, String, Float, DateTime
from database import Base
import datetime

class Veiculo(Base):
    __tablename__ = "veiculos"
    id = Column(Integer, primary_key=True, index=True)
    placa = Column(String, unique=True, index=True)
    modelo = Column(String)
    setor = Column(String)
    km_atual = Column(Float)

class Manutencao(Base):
    __tablename__ = "manutencoes"
    id = Column(Integer, primary_key=True, index=True)
    veiculo_id = Column(Integer)
    data = Column(DateTime, default=datetime.datetime.utcnow)
    km_execucao = Column(Float)
    descricao = Column(String)
```

- [ ] **Step 4: Create main.py**

```python
from fastapi import FastAPI, Depends
from database import engine, Base
import models

models.Base.metadata.create_all(bind=engine)

app = FastAPI()

@app.get("/")
def read_root():
    return {"message": "Fleet Management API"}
```

- [ ] **Step 5: Install dependencies**

```bash
pip install -r requirements.txt
```

- [ ] **Step 6: Commit**

```bash
git add .
git commit -m "feat: setup project scaffolding"
```

### Task 2: Implement Dashboard and Vehicle CRUD

**Files:**
- Modify: `main.py`
- Create: `templates/index.html`

**Interfaces:**
- Consumes: Models from models.py
- Produces: Dashboard route and vehicle listing.

- [ ] **Step 1: Update main.py for templates**

```python
from fastapi.templating import Jinja2Templates
from fastapi import Request
from sqlalchemy.orm import Session
from database import get_db
import models

templates = Jinja2Templates(directory="templates")

@app.get("/")
def dashboard(request: Request, db: Session = Depends(get_db)):
    veiculos = db.query(models.Veiculo).all()
    return templates.TemplateResponse("index.html", {"request": request, "veiculos": veiculos})
```

- [ ] **Step 2: Create templates/index.html**

```html
<!DOCTYPE html>
<html>
<body>
    <h1>Dashboard Frota</h1>
    <table border="1">
        <tr><th>Placa</th><th>Modelo</th><th>KM</th></tr>
        {% for v in veiculos %}
        <tr><td>{{ v.placa }}</td><td>{{ v.modelo }}</td><td>{{ v.km_atual }}</td></tr>
        {% endfor %}
    </table>
</body>
</html>
```

- [ ] **Step 3: Run app**

```bash
uvicorn main:app --reload
```
Expected: Visit http://localhost:8000 and see the dashboard.

- [ ] **Step 4: Commit**

```bash
git add main.py templates/index.html
git commit -m "feat: implement dashboard UI"
```

### Task 3: Implement Preventive Maintenance Logic

**Files:**
- Modify: `models.py`
- Modify: `main.py`

**Interfaces:**
- Produces: Preventive maintenance rules and simple alert logic.

- [ ] **Step 1: Add RegraManutencao model**

```python
class RegraManutencao(Base):
    __tablename__ = "regras_manutencao"
    id = Column(Integer, primary_key=True)
    nome_servico = Column(String)
    intervalo_km = Column(Float)
```

- [ ] **Step 2: Implement logic to check alerts in dashboard**

(Detailed logic for alert calculation to be implemented in main.py)

- [ ] **Step 3: Update Dashboard to show alerts**

(UI changes to highlight vehicles needing maintenance)

- [ ] **Step 4: Commit**

```bash
git add models.py main.py
git commit -m "feat: implement maintenance rules"
```
