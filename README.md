# SHORTLAB

**SHORTLAB** e um estudio desktop para Windows voltado a producao de **YouTube Shorts** a partir de materiais audiovisuais internacionais devidamente autorizados, combinando edicao audiovisual profissional, adaptacao narrativa para o portugues, identidade visual propria e inteligencia artificial assistiva local.

> **Principio central:** a IA atua como assistente editorial e tecnico — nunca substitui a direcao criativa, a revisao humana nem a conformidade de licencas e direitos de uso.

---

## Principais Caracteristicas

- **Curadoria e Conformidade de Direitos (Finder):** organizacao de fontes, categorias e registro explicito de origem, licenca, permissao de uso e atribuicao (dar credito nao substitui autorizacao).
- **Analise de Video (Video Analyzer):** deteccao de cenas, geracao de miniaturas, analise de audio/silencio, transcricao e apoio na selecao de trechos.
- **Inteligencia Editorial (Editorial Engine):** estruturacao de narrativas curtas em portugues preservando a veracidade dos fatos, sem inventar informacoes ou dialogos.
- **Motor de Edicao e Identidade Visual (Editor):** composicoes orientadas a narrativa com estilos configuraveis iniciais:
  - THE UNKNOWN FILES — curiosidades, misterios e descobertas
  - ODD STORIES — historias curtas e situacoes incomuns
  - VISUAL EXPERIMENTS — desafios visuais, ilusoes e composicoes graficas
  - LIVING PLANET — natureza, ciencia e documentarios curtos
- **Projetos Isolados e Exportacao (Export Studio):** cada video e gerenciado como projeto independente com historico e exportacao configuravel (1080x1920, 9:16, 30 fps, MP4, H.264, AAC).

---

## Stack e Hardware Alvo

- **Linguagem e Base:** Python (ambiente virtual .venv no Windows)
- **Interface Desktop:** PySide6
- **Persistencia:** SQLite
- **Processamento de Midia (etapas seguintes):** FFmpeg, OpenCV, PySceneDetect, faster-whisper
- **IA Local (etapas seguintes):** Ollama (modelos locais sem dependencia obrigatoria de APIs pagas)
- **Ambiente de Desenvolvimento Atual:** Windows, Intel Core i5-10400F, NVIDIA RTX 3060 (12 GB VRAM), 16 GB RAM, SSD 1 TB

---

## Roadmap de Desenvolvimento

- [x] **Fase 1 — Fundacao:** preparacao do ambiente, estrutura modular, documentacao inicial, configuracao, logs, SQLite e base do gerenciador de projetos (em andamento)
- [ ] **Fase 2 — Importacao:** importacao de midia, metadados tecnicos, miniaturas e biblioteca por projeto
- [ ] **Fase 3 — Analise:** deteccao de cenas, analise de audio, transcricao e sugestao de trechos
- [ ] **Fase 4 — Edicao:** linha do tempo, montagem, tipografia, composicao visual e mixagem de audio
- [ ] **Fase 5 — Inteligencia Editorial:** organizacao narrativa e adaptacao fiel para o portugues
- [ ] **Fase 6 — Finder:** descoberta organizada e rastreamento de licencas/autorizacoes
- [ ] **Fase 7 — Exportacao:** renderizacao em 1080x1920 (9:16, 30 fps, MP4 / H.264 / AAC) e revisao final
- [ ] **Fase 8 — Aprimoramento:** otimizacao, testes, novos estilos visuais e refinamento de UI

---

## Como Executar Localmente (Desenvolvimento)

1. Clonar o repositorio e entrar na pasta shortlab.
2. Criar o ambiente virtual: python -m venv .venv
3. Ativar o ambiente virtual: .\.venv\Scripts\Activate.ps1
4. Atualizar o pip e instalar dependencias: pip install -r requirements.txt

---

## Status do Projeto

Projeto em desenvolvimento ativo e incremental. Foco atual: **Fase 1 (Fundacao)**.