from sqlalchemy import Column, Integer, String, Float, DateTime, Table, ForeignKey
from sqlalchemy.orm import relationship
from database import Base
import datetime

veiculo_regras = Table(
    "veiculo_regras",
    Base.metadata,
    Column("veiculo_id", Integer, ForeignKey("veiculos.id"), primary_key=True),
    Column("regra_id", Integer, ForeignKey("regras_manutencao.id"), primary_key=True),
)

class Veiculo(Base):
    __tablename__ = "veiculos"
    id = Column(Integer, primary_key=True, index=True)
    placa = Column(String, unique=True, index=True)
    modelo = Column(String)
    tipo = Column(String)
    setor = Column(String)
    km_atual = Column(Float)
    regras = relationship("RegraManutencao", secondary=veiculo_regras, lazy="selectin")

class Manutencao(Base):
    __tablename__ = "manutencoes"
    id = Column(Integer, primary_key=True, index=True)
    veiculo_id = Column(Integer)
    data = Column(DateTime, default=datetime.datetime.utcnow)
    km_execucao = Column(Float)
    descricao = Column(String)
    proxima_revisao_planejada = Column(Float, nullable=True)

class Abastecimento(Base):
    __tablename__ = "abastecimentos"
    id = Column(Integer, primary_key=True, index=True)
    veiculo_id = Column(Integer)
    data = Column(DateTime, default=datetime.datetime.utcnow)
    km_informado = Column(Float)
    litros = Column(Float)

class RegraManutencao(Base):
    __tablename__ = "regras_manutencao"
    id = Column(Integer, primary_key=True, index=True)
    nome_servico = Column(String)
    intervalo_km = Column(Float)
    intervalo_meses = Column(Integer)
    tipo_veiculo = Column(String)
