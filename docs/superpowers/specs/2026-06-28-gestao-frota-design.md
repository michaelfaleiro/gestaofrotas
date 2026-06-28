# Gestão de Frota Municipal - Design do Sistema

## 1. Visão Geral
Este sistema visa unificar a gestão da frota municipal de Florianópolis, saindo de um modelo reativo (corretivo) para um modelo preventivo e inteligente.

## 2. Arquitetura Modular
O sistema será estruturado para permitir evolução independente da inteligência do motor de regras.
- **Frontend (Web):** Painel de controle para gestores.
- **Backend (API):** Gerencia entidades (Veículos, Manutenções, Abastecimentos).
- **Brain Engine (Motor de Regras):** Serviço independente que processa os dados e gera alertas.
- **Serviço de Notificação:** Envia alertas via E-mail/WhatsApp.

## 3. Modelo de Dados
### Veículos
- `id`, `placa`, `modelo`, `tipo` (carro/moto/caminhão), `setor_id`, `km_atual`, `media_diaria_km` (calculado).

### Regras Preventivas
- `id`, `nome_servico`, `intervalo_km`, `intervalo_meses`, `tipo_veiculo_vinculado`.

### Manutenções
- `id`, `veiculo_id`, `data`, `km_execucao`, `descricao`, `proxima_revisao_planejada`.

### Abastecimentos
- `id`, `veiculo_id`, `data`, `km_informado`, `litros`.

## 4. Motor de Previsão de KM (Unified Engine)
A previsão da próxima data de manutenção será calculada utilizando duas fontes:
1. **Histórico de Manutenção:** Pontos de ancoragem de alta confiabilidade.
2. **Abastecimentos:** Frequentes, captam mudanças de rotina rapidamente.

O sistema calcula a média diária de KM baseada em ambas as fontes, utiliza a média ponderada e detecta anomalias caso haja discrepâncias entre as fontes.

## 5. Dashboard do Gestor
- **KPIs (Cards):** Frota Ativa, Em Manutenção, Alertas Críticos.
- **Grid de Veículos:** Filtros por Setor e Status. Exibição de Placa, Modelo, KM Atual, Status, Data última revisão e Previsão próxima revisão.
- **Ações:** "Registrar Manutenção" para cada veículo.
