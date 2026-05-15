# Agente Aeronáutico ANAC

Sistema multiagente de apoio a **engenheiros e profissionais da aviação**, alimentado pelos documentos técnicos oficiais da ANAC (Agência Nacional de Aviação Civil). Combina Recuperação Aumentada por Geração (RAG) com um orquestrador inteligente para responder perguntas técnicas com precisão e rastreabilidade de fontes.

---

## Motivação

Profissionais da aviação — engenheiros, instrutores, pilotos estudantes e preparadores para exames ANAC — lidam diariamente com documentação técnica extensa e altamente especializada. Cada domínio (aerodinâmica, sistemas, instrumentação, manuais) exige conhecimento profundo e específico. Navegar manualmente por centenas de páginas de cartilhas, apostilas e regulamentos para encontrar uma informação precisa é lento e sujeito a erros.

Este sistema resolve esse problema com um **assistente conversacional especializado**, capaz de:

- Responder perguntas técnicas em linguagem natural
- Citar o documento, capítulo e página de cada afirmação
- Cruzar informações de múltiplos domínios quando necessário
- Nunca inventar dados — se não encontrar na base, informa explicitamente

---

## Arquitetura do Sistema

```
┌─────────────────────────────────────────────┐
│           Usuário (Interface ADK Web)        │
└─────────────────────┬───────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────┐
│          Agente Orquestrador                 │
│  - Interpreta a pergunta                     │
│  - Identifica domínios relevantes            │
│  - Consulta 1 ou N agentes especialistas     │
│  - Sintetiza e cita as fontes                │
└──┬──────┬──────┬──────┬──────┬──────┬───────┘
   │      │      │      │      │      │
   ▼      ▼      ▼      ▼      ▼      ▼
 [A1]   [A2]   [A3]   [A4]   [A5]  ... [A8]
   │      │      │      │      │      │
   ▼      ▼      ▼      ▼      ▼      ▼
┌─────────────────────────────────────────────┐
│              ChromaDB                        │
│   8 coleções isoladas (uma por domínio)      │
│   Embeddings: gemini-embedding-001           │
│   Estratégia: Parent-Child Retrieval         │
└─────────────────────────────────────────────┘
```

### Padrão de Orquestração

O orquestrador utiliza o padrão **AgentTool** do Google ADK: cada agente especialista é encapsulado como uma ferramenta chamável. Isso dá ao orquestrador flexibilidade total para:

| Tipo de pergunta | Comportamento |
|---|---|
| Pergunta simples, 1 domínio | Consulta apenas o especialista correspondente |
| Pergunta multidisciplinar | Consulta múltiplos especialistas em sequência e sintetiza |
| Pergunta ambígua | Solicita esclarecimento antes de despachar |

**Exemplos de perguntas multidisciplinares:**
- *"Como o estol afeta os controles de voo?"* → Aerodinâmica + Controles de Voo
- *"Procedimento de emergência com trem não recolhido?"* → Manuais + Sistemas
- *"Como a pressurização é monitorada na cabine?"* → Sistemas + Instrumentos

---

## Agentes Especialistas

O sistema conta com **8 agentes de domínio** e **1 orquestrador**, totalizando 9 agentes.

### 1. Orquestrador (`orquestrador_aeronautico`)
Ponto de entrada único. Analisa cada pergunta, identifica quais domínios de conhecimento são necessários e despacha para os especialistas adequados. Nunca responde por conta própria — todo conhecimento vem das ferramentas.

### 2. Introdução à Aviação
**Base:** `01-asas-do-conhecimento-introducao-a-aviacao.pdf`

Cobre os fundamentos da aviação brasileira: história, estrutura organizacional (ANAC, DECEA, FAB, ICAO), regulamentação RBAC, terminologia básica, categorias de aeronaves, licenças de tripulantes e classificação do espaço aéreo.

### 3. Construção de Aeronaves
**Base:** `03-asas-do-conhecimento-construcao-de-aeronaves.pdf`

Especializado em estruturas físicas: fuselagem (monobloco, semi-monobloco, treliça), asas, empenagem, trem de pouso, materiais aeronáuticos (ligas de alumínio, compósitos, titânio), esforços estruturais, fator de carga e inspeção por END.

### 4. Princípios de Voo
**Base:** `04-cartilha-asas-do-conhecimento-principios-de-voo.pdf`

Foco na física fundamental do voo: as quatro forças (L, W, T, D), equilíbrio de voo, eixos e rotações da aeronave, estabilidade estática e dinâmica, envelope de CG e curvas de desempenho.

### 5. Aerodinâmica do Voo
**Base:** `05-cartilha-asas-do-conhecimento-aerodinamica-do-voo-RAG.pdf`

O agente de maior profundidade técnica. Cobre teoria do perfil alar (NACA), coeficientes CL/CD, camada limite laminar vs. turbulenta, estol e ângulo crítico, efeitos de compressibilidade (Mach, onda de choque), vórtices de ponta de asa, arrasto induzido, alta sustentação (flaps, slats) e estabilidade aerodinâmica.

### 6. Controles de Voo
**Base:** `06-cartilha-asas-do-conhecimento-controles-de-voo.pdf`

Superfícies primárias (aileron, profundor, leme) e secundárias (flaps, spoilers, slats), sistemas de trim, sistemas mecânicos e hidráulicos de atuação, Fly-By-Wire (FBW), proteção de envelope e filosofia de projeto fail-safe.

### 7. Sistemas de Aeronaves
**Base:** `07-cartilha-asas-do-conhecimento-sistemas-de-aeronaves_.pdf`

Cobre todos os sistemas embarcados: hidráulico, elétrico (geradores, APU, baterias), combustível, pressurização e ar-condicionado (bleed air), pneumático (anti-gelo, partida), trem de pouso (retração, frenagem anti-skid), proteção contra fogo e sistema de oxigênio.

### 8. Instrumentos de Voo
**Base:** `aerosaber-08-instrumentodevoo.pdf`

Instrumentos pitot-estáticos (altímetro, ASI, VSI), giroscópicos (horizonte artificial, DI/HSI), aviônica moderna (EFIS, EICAS/ECAM, FMS), navegação (VOR, ILS, GPS/GNSS, RNAV) e sistemas de alerta (GPWS/EGPWS, TCAS II, stall warning).

### 9. Manuais de Voo
**Base:** `aerosaber-09-manuaisdevoo_outrosdocumentos.pdf`

POH/AFM, estrutura dos manuais por seções, limitações operacionais (velocidades Vne, Va, Vfe, Vmc), checklists normais e de emergência, tabelas de desempenho, massa e balanceamento e cálculo de CG.

---

## Tecnologias Utilizadas

### Google ADK (Agent Development Kit) `1.13.0`
Framework oficial do Google para construção de sistemas multiagente. Escolhido porque:
- Integração nativa com os modelos Gemini (sem adaptadores)
- Suporte a `AgentTool` — permite encapsular agentes como ferramentas de outros agentes
- Interface web embutida (`adk web`) para prototipação rápida sem desenvolvimento de frontend
- Gerenciamento automático de histórico de sessão

### Google Gemini 2.5 Flash
Modelo LLM utilizado por todos os agentes. Escolhido pelo equilíbrio entre:
- Capacidade de raciocínio técnico em português
- Velocidade de resposta (Flash vs. Pro)
- Custo por token adequado para uso contínuo

### ChromaDB `≥ 0.5.0`
Banco de dados vetorial para o RAG. **Por que ChromaDB e não Pinecone, Weaviate ou pgvector?**

| Critério | ChromaDB | Alternativas |
|---|---|---|
| **Instalação** | `pip install chromadb` — zero infraestrutura | Pinecone/Weaviate exigem conta na nuvem |
| **Modo local** | Persistência em disco, sem servidor | pgvector exige PostgreSQL rodando |
| **Escala dos dados** | Ideal para < 100k chunks por coleção | Overkill para o volume deste projeto |
| **Múltiplas coleções** | Suporte nativo, isolamento por coleção | Suporte varia por solução |
| **Integração Python** | API simples e estável | Curvas de aprendizado variadas |

Com 780 chunks totais distribuídos em 8 coleções, o ChromaDB roda eficientemente em modo local (`PersistentClient`), sem nenhum serviço externo.

### Gemini Embedding (`models/gemini-embedding-001`)
Modelo de embeddings vetoriais. Diferencial importante desta implementação:

- **Na ingestão** (indexação dos PDFs): utiliza `task_type=RETRIEVAL_DOCUMENT`
- **Na consulta** (pergunta do usuário): utiliza `task_type=RETRIEVAL_QUERY`

Essa distinção de `task_type` é uma feature do Gemini Embedding que melhora significativamente a precisão do retrieval, pois os vetores de documentos e queries são otimizados para matching semântico assimétrico.

### PyMuPDF (`pymupdf`)
Extração de texto e imagens dos PDFs. Preserva a ordem de leitura correta e permite extração de imagens por página para o pipeline de captioning.

### Python `3.12.6` / `3.13.7`
O projeto é compatível com ambas as versões. O ADK CLI usa o Python do ambiente `pyenv` (3.12.6).

---

## Estratégia de RAG: Parent-Child Retrieval

Uma das decisões técnicas mais importantes do projeto. Documentos aeronáuticos têm características especiais que tornam o chunking ingênuo inadequado:

- **Referências cruzadas**: *"conforme o RBAC 91, Subparte E, §91.409"* — se o chunk corta no meio, o contexto se perde
- **Definições técnicas dependentes**: termos definidos em seções anteriores são usados sem redefinição
- **Tabelas e listas**: dividir uma tabela de velocidades ao meio torna os dados inúteis

### Como funciona

```
Texto do PDF
     │
     ▼
[PARENT CHUNK ~1250 tokens]  ← unidade de contexto; preserva seção inteira
     │
     ├── [child chunk ~300 tokens]  ← embeddado; usado na busca vetorial
     ├── [child chunk ~300 tokens]  ← com overlap de ~50 tokens entre filhos
     └── [child chunk ~300 tokens]
```

**Na busca:**
1. A query do usuário é embeddada com `RETRIEVAL_QUERY`
2. Os `child chunks` mais similares são encontrados no ChromaDB
3. O sistema retorna o `parent_text` correspondente (contexto completo) — não o filho
4. O agente especialista recebe contexto rico, não fragmentos

Cada chunk armazena em metadados: `documento`, `página`, `seção`, `parent_id` e `parent_text`, garantindo rastreabilidade completa das fontes.

---

## Estrutura do Projeto

```
agente_aeronautico/
│
├── agent.py                        # Entry point para `adk run .`
├── aeronautico/                    # Entry point para `adk web .`
│   ├── __init__.py
│   └── agent.py
│
├── scripts/
│   └── ingest.py                   # Pipeline de ingestão PDF → ChromaDB
│
├── src/
│   ├── config.py                   # Configuração central (domínios, caminhos, parâmetros)
│   │
│   ├── ingestion/
│   │   ├── pdf_processor.py        # Extração de texto + captioning de imagens (Gemini)
│   │   └── chunker.py              # Parent-Child chunking com respeito a parágrafos
│   │
│   ├── tools/
│   │   └── rag_tool.py             # Factory de ferramentas RAG por domínio
│   │                               # Inclui embedder com rate-limit e retry (429)
│   └── agents/
│       ├── prompts.py              # System prompts especializados para cada agente
│       ├── domain_agents.py        # Factory dos 8 agentes de domínio
│       └── orchestrator.py         # Agente orquestrador com AgentTool
│
├── material_aero_anac/             # PDFs fonte (base de conhecimento)
├── chroma_db/                      # Banco vetorial persistido (gerado pela ingestão)
├── .env                            # Chaves de API e configuração de modelos
└── requirements.txt
```

---

## Configuração e Instalação

### Pré-requisitos
- Python 3.12+ instalado
- Chave de API do Google (Google AI Studio)

### 1. Clone e instale as dependências

```bash
git clone <repositorio>
cd agente_aeronautico
pip install -r requirements.txt
```

### 2. Configure as variáveis de ambiente

Edite o arquivo `.env`:

```env
GOOGLE_API_KEY=sua_chave_aqui
GEMINI_MODEL=gemini-2.5-flash
EMBEDDING_MODEL=models/gemini-embedding-001
```

### 3. Execute a ingestão dos PDFs

**Modo rápido** (recomendado para o primeiro teste, ~10 minutos):
```bash
python scripts/ingest.py --no-images
```

**Modo completo** com captioning de imagens via Gemini (~100 minutos):
```bash
python scripts/ingest.py
```

**Apenas um domínio** (para testes):
```bash
python scripts/ingest.py --domain aerodinamica_voo --no-images
```

**Reconstruir do zero:**
```bash
python scripts/ingest.py --no-images --force
```

> **Nota sobre rate limits:** O modelo `gemini-embedding-001` no plano gratuito suporta 100 requisições/minuto. A ingestão possui controle automático de taxa (0,65 s entre requisições) e retry com backoff exponencial em caso de erro 429.

### 4. Inicie o servidor

```bash
# Interface web (recomendado)
adk web . --port 8080

# CLI interativo
adk run aeronautico
```

Acesse: **http://localhost:8080**

---

## Usando o Sistema

### Interface Web

1. Abra `http://localhost:8080`
2. Selecione o agente **`aeronautico`**
3. Crie uma nova sessão
4. Faça sua pergunta em português

### Exemplos de Perguntas

**Aerodinâmica:**
> *"Explique o que acontece com os coeficientes CL e CD durante o estol e como isso afeta a pilotagem."*

**Sistemas:**
> *"Como funciona o sistema de pressurização de uma aeronave de transporte e quais são os alertas de cabine associados?"*

**Multidisciplinar:**
> *"Qual é a relação entre o centro de gravidade traseiro, a estabilidade longitudinal e o comportamento dos comandos de voo?"*

**Procedimentos:**
> *"Quais são os itens de memória do procedimento de emergência para falha de motor em aeronave bimotor durante a decolagem?"*

**Instrumentação:**
> *"Quais são os erros típicos do altímetro barométrico e como identificá-los durante o voo?"*

### Formato das Respostas

O orquestrador sempre inclui as fontes ao final:

```
[Resposta técnica completa...]

**Fontes:**
- Documento: 05-cartilha-aerodinamica-do-voo-RAG.pdf | Página: 34 | Seção: Estol
- Documento: 06-cartilha-controles-de-voo.pdf | Página: 18 | Seção: Superfícies Primárias
```

---

## Base de Conhecimento

| Arquivo | Domínio | Páginas | Chunks |
|---|---|---|---|
| 01-asas-do-conhecimento-introducao-a-aviacao.pdf | Introdução à Aviação | 16 | 30 |
| 03-asas-do-conhecimento-construcao-de-aeronaves.pdf | Construção de Aeronaves | 37 | 59 |
| 04-cartilha-asas-do-conhecimento-principios-de-voo.pdf | Princípios de Voo | 23 | ~40 |
| 05-cartilha-asas-do-conhecimento-aerodinamica-do-voo-RAG.pdf | Aerodinâmica do Voo | 108 | 239 |
| 06-cartilha-asas-do-conhecimento-controles-de-voo.pdf | Controles de Voo | 34 | 54 |
| 07-cartilha-asas-do-conhecimento-sistemas-de-aeronaves_.pdf | Sistemas de Aeronaves | 93 | ~210 |
| aerosaber-08-instrumentodevoo.pdf | Instrumentos de Voo | 61 | ~100 |
| aerosaber-09-manuaisdevoo_outrosdocumentos.pdf | Manuais de Voo | 25 | 48 |
| **Total** | | **397 páginas** | **780 chunks** |

---

## Decisões de Arquitetura vs. Alternativas

### Por que 8 coleções separadas no ChromaDB?

**Alternativa considerada:** Uma única coleção com todos os documentos e filtragem por metadados.

**Problema:** Com todos os domínios misturados, termos compartilhados geram ruído. A palavra "controle", por exemplo, aparece em aerodinâmica (controle de fluxo), sistemas (controle hidráulico) e controles de voo (superfícies de controle). Coleções isoladas eliminam essa ambiguidade.

**Benefício adicional:** Cada agente só busca em sua coleção — resposta mais precisa e menor custo de processamento.

### Por que AgentTool ao invés de roteamento fixo?

**Alternativa considerada:** Um classificador de intenção que mapeia a pergunta para um único agente.

**Problema:** Perguntas aeronáuticas frequentemente cruzam domínios. Um roteador 1-para-1 forçaria respostas incompletas.

**Solução implementada:** O orquestrador é um `LlmAgent` com todos os especialistas como ferramentas. O próprio modelo decide quantos e quais agentes consultar para cada pergunta — isso é **orquestração inteligente**, não roteamento fixo.

### Por que não LangChain ou LlamaIndex?

Esses frameworks são excelentes, mas adicionam uma camada de abstração sobre o Google Gemini que cria impedância desnecessária quando já estamos no ecossistema Google ADK. Usar ADK nativo garante:
- Acesso direto às features mais recentes do Gemini
- Sem adaptadores ou wrappers de compatibilidade
- Interface web (`adk web`) sem escrever uma linha de frontend

---

## Melhorias Futuras

- **Captioning de imagens:** Rodar `python scripts/ingest.py` (sem `--no-images`) adiciona descrições técnicas de gráficos, diagramas e figuras geradas pelo Gemini Vision. Recomendado após validar o sistema.
- **Novos documentos:** Adicionar RBACs específicos, manuais de aeronaves (POH de Cessna 172, King Air, etc.) expandindo cada coleção ou criando novas.
- **Hybrid Search:** Combinar busca vetorial (semântica) com BM25 (keyword) para melhorar recall em consultas com termos técnicos muito específicos (ex.: números de artigo RBAC).
- **Avaliação:** Implementar um conjunto de perguntas de referência com respostas esperadas para medir precisão do RAG (métricas: faithfulness, relevance, groundedness).
- **Deploy:** Containerizar com Docker e publicar em Cloud Run para acesso remoto por equipes.

---

## Variáveis de Ambiente

| Variável | Descrição | Padrão |
|---|---|---|
| `GOOGLE_API_KEY` | Chave da API Google AI Studio | — |
| `GEMINI_MODEL` | Modelo Gemini para geração | `gemini-2.5-flash` |
| `EMBEDDING_MODEL` | Modelo de embeddings | `models/gemini-embedding-001` |

---

## Licença

Projeto desenvolvido para fins educacionais e de apoio técnico à comunidade aeronáutica brasileira. Os documentos da base de conhecimento são de autoria da ANAC e estão disponíveis publicamente no portal da agência.
