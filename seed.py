import datetime
import random
import os

DB_PATH = "fleet.db"
if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

from database import SessionLocal, engine, Base
from models import Veiculo, RegraManutencao, Manutencao, Abastecimento

Base.metadata.create_all(bind=engine)
db = SessionLocal()

random.seed(42)
today = datetime.datetime.now()

r_oleo = RegraManutencao(nome_servico="Troca de Óleo", intervalo_km=5000, intervalo_meses=6, tipo_veiculo="carro")
r_correia = RegraManutencao(nome_servico="Correia Dentada", intervalo_km=40000, intervalo_meses=48, tipo_veiculo="carro")
db.add_all([r_oleo, r_correia])
db.commit()


def abastecimentos(veiculo_id, km_inicial, km_final, n=6):
    for i in range(n):
        frac = (i + 1) / n
        km = int(km_inicial + (km_final - km_inicial) * frac)
        dias = int((n - i) * 60 * (0.8 + random.random() * 0.4))
        data = today - datetime.timedelta(days=dias)
        litros = round(30 + random.random() * 20, 1)
        db.add(Abastecimento(veiculo_id=veiculo_id, data=data, km_informado=km, litros=litros))
    db.commit()


def manutencao(veiculo_id, dias_atras, km, servico):
    data = today - datetime.timedelta(days=dias_atras)
    db.add(Manutencao(veiculo_id=veiculo_id, data=data, km_execucao=km, descricao=servico))
    db.commit()


# ─── Carro 1: Gol / Saúde / 35000 km ────────────────────────
# Óleo: CRÍTICO — últ troca 14 meses atrás (vencido por KM e tempo)
# Correia: OK — feita 12 meses atrás
v1 = Veiculo(placa="ABC1A23", modelo="Gol", tipo="carro", setor="Saude", km_atual=35000)
v1.regras = [r_oleo, r_correia]
db.add(v1)
db.commit()
abastecimentos(v1.id, km_inicial=31000, km_final=35000)
manutencao(v1.id, dias_atras=420, km=30000, servico="Troca de Óleo")
manutencao(v1.id, dias_atras=360, km=10000, servico="Correia Dentada")

# ─── Carro 2: Onix / Saúde / 25000 km ───────────────────────
# Óleo: AGENDAR — últ troca 5.5 meses atrás (tempo próximo do limite)
# Correia: CRÍTICO — nunca feita (25k rodados, tempo vencido)
v2 = Veiculo(placa="ABC2B34", modelo="Onix", tipo="carro", setor="Saude", km_atual=25000)
v2.regras = [r_oleo, r_correia]
db.add(v2)
db.commit()
abastecimentos(v2.id, km_inicial=22000, km_final=25000)
manutencao(v2.id, dias_atras=165, km=22000, servico="Troca de Óleo")

# ─── Carro 3: Fiesta / Admin / 15000 km ──────────────────────
# Óleo: OK — troca recente (2 meses atrás)
# Sem Correia
v3 = Veiculo(placa="ABC3C45", modelo="Fiesta", tipo="carro", setor="Admin", km_atual=15000)
v3.regras = [r_oleo]
db.add(v3)
db.commit()
abastecimentos(v3.id, km_inicial=12000, km_final=15000)
manutencao(v3.id, dias_atras=60, km=11000, servico="Troca de Óleo")

# ─── Carro 4: Cruze / Obras / 48000 km ───────────────────────
# Óleo: OK — troca 1 mês atrás
# Correia: CRÍTICO — nunca feita (48k > 40k do intervalo)
v4 = Veiculo(placa="ABC4D56", modelo="Cruze", tipo="carro", setor="Obras", km_atual=48000)
v4.regras = [r_oleo, r_correia]
db.add(v4)
db.commit()
abastecimentos(v4.id, km_inicial=45000, km_final=48000)
manutencao(v4.id, dias_atras=30, km=46000, servico="Troca de Óleo")

# ─── Carro 5: Celta / Admin / 5500 km ────────────────────────
# Óleo: AGENDAR — últ troca 9 meses atrás (tempo vencendo, km baixo)
# Sem Correia
v5 = Veiculo(placa="ABC5E67", modelo="Celta", tipo="carro", setor="Admin", km_atual=5500)
v5.regras = [r_oleo]
db.add(v5)
db.commit()
abastecimentos(v5.id, km_inicial=3000, km_final=5500)
manutencao(v5.id, dias_atras=175, km=2500, servico="Troca de Óleo")

db.close()

print("Seed concluído!")
print(f"  5 veículos, 2 regras, {6*5} abastecimentos, {5} manutenções")
