# Gestão de Frotas — Manutenção Preventiva

Protótipo para gestão de frota municipal com foco em manutenção preventiva. Calcula automaticamente o status de cada veículo (OK / Atenção / Crítico) baseado em KM percorrido e tempo decorrido desde a última manutenção, usando a média KM/mês dos abastecimentos para estimar vencimentos futuros.

---

## Tecnologias

- Python 3.10+
- FastAPI
- Jinja2 (Server-Side Rendering)
- SQLAlchemy
- SQLite

---

## Entidades e Relacionamentos

```
┌─────────────┐     N:N     ┌───────────────────┐
│   Veículo   │◄───────────►│  Regra Manutenção │
│─────────────│             │───────────────────│
│ placa       │             │ nome_servico      │
│ modelo      │             │ intervalo_km      │
│ tipo        │             │ intervalo_meses   │
│ setor       │             │ tipo_veiculo      │
│ km_atual    │             └───────────────────┘
└──────┬──────┘
       │
       │ 1:N          1:N
       ├───────────────────┐
       ▼                   ▼
┌──────────────┐   ┌──────────────┐
│ Abastecimento│   │  Manutenção  │
│──────────────│   │──────────────│
│ data         │   │ data         │
│ km_informado │   │ km_execucao  │
│ litros       │   │ descricao    │
└──────────────┘   │ prox_revisao │
                   └──────────────┘
```

### Veículo
Campos: `placa`, `modelo`, `tipo` (carro/moto/caminhão), `setor`, `km_atual`.  
Vinculado a N regras de manutenção via tabela associativa `veiculo_regras`.

### Regra de Manutenção
Define um serviço preventivo com intervalo por KM (`intervalo_km`) e/ou por meses (`intervalo_meses`).  
Ex: "Troca de Óleo" — a cada 5.000 km ou 6 meses.

### Abastecimento
Registros de abastecimento com data, KM informado e litros. Usados para calcular a **média KM/mês** de cada veículo, que alimenta as estimativas de vencimento futuro.

### Manutenção
Histórico de manutenções realizadas. Cada registro contém data, KM de execução e descrição do serviço (que deve corresponder ao `nome_servico` de uma regra para permitir projeção automática).

---

## Funcionalidades

### Dashboard (`/`)
- KPIs: Frota Ativa, Em Manutenção, Alertas Críticos
- Grid com todos os veículos: status, KM atual, última revisão, próxima revisão
- Filtro por setor
- Log de notificações simuladas (e-mail + WhatsApp)

### Listagem de Veículos (`/veiculos`)
- Todas as colunas com **cabeçalhos clicáveis** para ordenação
- Filtros combinados: setor, tipo, status (OK/Atenção/Crítico), busca por placa ou modelo
- Badge **Crítico** clicável → navega para a aba Próximas Revisões com filtro aplicado
- Coluna **Média KM/mês** calculada a partir dos abastecimentos
- Coluna **Próxima Revisão** com KM + mês/ano estimado

### Detalhes do Veículo (`/veiculo/{id}`)
Três abas:

| Aba | Conteúdo |
|-----|----------|
| **Abastecimentos** | Histórico com edição |
| **Manutenções** | Histórico com edição |
| **Próximas Revisões** | Projeção por regra com estimativa em dias, filtro por status (Todas/Crítico/Agendar/Em Dias) e badges coloridos |

### Regras Preventivas (`/admin/regras`)
CRUD completo de regras com intervalo em KM e meses. Associação N:N com veículos no formulário de cadastro/edição de veículo.

### Status dos Veículos

O **Brain Engine** (`calcular_status_veiculo`) avalia cada regra vinculada:

| Badge | Classe CSS | Quando |
|-------|-----------|--------|
| **Crítico** | `status-critico` | KM ou tempo vencido |
| **Agendar** | `status-atencao` | Dentro dos 10% do intervalo |
| **Em Dias** | `status-ok` | Dentro do prazo |
| `-` | — | Sem dados para estimar |

Critérios combinados: o pior status entre KM e tempo define o alerta.  
Para estimativa de dias: usa `dias_restantes` (tempo real) ou `km_restante / media_diaria_km` (quando só há intervalo por KM).

### KM como Fonte da Verdade
O sistema compara o maior valor entre:
- Último abastecimento
- Última manutenção

Exibe a origem do KM (abastecimento / manutenção / cadastro) com a data.

---

## Como Rodar

```bash
# 1. Instalar dependências
pip install -r requirements.txt

# 2. Seed (dados de demonstração)
python3 seed.py

# 3. Iniciar servidor
uvicorn main:app --reload
```

Acessar: [http://localhost:8000](http://localhost:8000)

### Seed

O comando `python3 seed.py` recria o banco `fleet.db` com:

| Placa | Modelo | Setor | KM | Geral | Óleo | Correia Dentada |
|-------|--------|-------|-----|-------|------|----------------|
| ABC1A23 | Gol | Saúde | 35.000 | 🔴 Crítico | 🔴 Crítico | 🟢 Em Dias |
| ABC2B34 | Onix | Saúde | 25.000 | 🔴 Crítico | 🟡 Agendar | 🔴 Crítico |
| ABC3C45 | Fiesta | Admin | 15.000 | 🟢 OK | 🟢 Em Dias | — |
| ABC4D56 | Cruze | Obras | 48.000 | 🔴 Crítico | 🟢 Em Dias | 🔴 Crítico |
| ABC5E67 | Celta | Admin | 5.500 | 🟡 Atenção | 🟡 Agendar | — |

**Regras criadas:**
| Regra | KM | Meses |
|-------|----|-------|
| Troca de Óleo | 5.000 | 6 |
| Correia Dentada | 40.000 | 48 |

Cada veículo tem 6 registros de abastecimento distribuídos no último ano.

---

## Estrutura de Arquivos

```
├── main.py              Rotas FastAPI + brain engine
├── models.py            Modelos SQLAlchemy
├── database.py          Conexão SQLite + sessão
├── seed.py              Dados de demonstração
├── requirements.txt     Dependências
├── IMPLEMENTACAO.md     Documentação de design
└── templates/
    ├── base.html            Layout principal
    ├── index.html           Dashboard
    ├── veiculos_list.html   Listagem com filtros
    ├── veiculo_form.html    Cadastro/edição de veículo
    ├── veiculo_detalhes.html Detalhes com 3 abas
    ├── manutencao_form.html Cadastro/edição de manutenção
    ├── abastecimento_form.html Cadastro/edição de abastecimento
    ├── regras_list.html     Listagem de regras
    └── regra_form.html      Cadastro/edição de regra
```

---

## Próximos Passos (Features Planejadas)

### Importação de Dados (CSV / JSON)
Upload de planilhas para importar veículos, abastecimentos e manutenções em lote. Suporte a CSV e JSON com detecção automática de formato.

### Geração de Relatórios
Relatórios print-friendly: geral da frota, histórico de manutenções (por período) e abastecimentos (com total de litros gastos).

### Webhook WhatsApp
Endpoint para disparo de alertas via webhook quando um veículo entrar em estado crítico. Configurável por variável de ambiente + painel de teste manual.

### Cadastro de Setores (Secretarias, Guarda Municipal)
Tabela própria de setores com CRUD, substituindo o campo texto livre por um select no formulário de veículos.

---

## Licença

Protótipo para hackathon — uso interno.
