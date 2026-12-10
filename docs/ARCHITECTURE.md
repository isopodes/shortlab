# Arquitetura do SHORTLAB

## 1. Separacao de Responsabilidades
O SHORTLAB adota uma arquitetura modular dividida em camadas para evitar acoplamento entre interface grafica e processamento pesado:
- **app/ui:** interface desktop em PySide6 (navegacao, visualizacao e controles manuais).
- **app/core:** regras de dominio, gerenciamento de projetos, configuracoes, excecoes e logging.
- **app/db:** persistencia estruturada em SQLite com chaves estrangeiras e isolamento de dados por projeto.
- **app/workers:** execucao de tarefas demoradas fora da thread principal da UI para manter a interface responsiva.

## 2. Decisoes Tecnicas e Trade-offs
- **PySide6:** interface nativa em Python com licenca LGPL, adequada para evolucao do projeto desktop.
- **SQLite local:** banco leve e confiavel para aplicacao desktop local com projetos independentes.
- **Execucao local e IA assistiva:** prioriza processamento local e restringe LLMs locais a apoio editorial com revisao humana.
- **Adocao incremental:** ferramentas especificas entram nas fases correspondentes para manter estabilidade e testabilidade.

## 3. Governanca de Midia e Licencas
Cada fonte de midia associada a um projeto deve registrar origem, licenca, confirmacao de permissao e requisitos de atribuicao.