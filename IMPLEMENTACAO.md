# Gestão de Frota Municipal - Design do Protótipo (Hackathon)

## 1. Visão Geral
Protótipo para gestão de frota municipal, com foco em manutenção preventiva e controle unificado.

## 2. Tecnologias
- **Backend:** Python com FastAPI
- **Frontend:** Jinja2 (SSR - Server Side Rendering)
- **Banco de Dados:** SQLite (para facilidade no protótipo)

## 3. Arquitetura Modular (Simplificada para Protótipo)
- **Frontend (Web):** Painel renderizado com Jinja2.
- **Backend (API/Serviço):** FastAPI gerenciando entidades e lógica de negócio.
- **Brain Engine:** Integrado ao módulo administrativo como cadastro de regras de manutenção preventiva.
- **Serviço de Notificação:** Simulação de envio (exibição de logs/avisos na UI) para e-mail e WhatsApp.

## 4. Modelo de Dados
### Veículos
- `id`, `placa`, `modelo`, `tipo`, `setor_id`, `km_atual`, `media_diaria_km`.

### Regras Preventivas (Cadastro de Guia)
- `id`, `nome_servico`, `intervalo_km`, `intervalo_meses`, `tipo_veiculo_vinculado`.

### Manutenções
- `id`, `veiculo_id`, `data`, `km_execucao`, `descricao`, `proxima_revisao_planejada`.

### Abastecimentos
- `id`, `veiculo_id`, `data`, `km_informado`, `litros`.

## 5. Motor de Previsão de KM
O cálculo da previsão unifica dados de:
1. Histórico de Manutenção.
2. Abastecimentos.

## 6. Dashboard do Gestor
- **KPIs (Cards):** Frota Ativa, Em Manutenção, Alertas Críticos.
- **Grid de Veículos:** Filtros por Setor e Status. Exibição de Placa, Modelo, KM Atual, Status, Data última revisão e Previsão próxima revisão.
- **Ações:** "Registrar Manutenção" para cada veículo.
