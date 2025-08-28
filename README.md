# Exercicio 04 - Automação da compra de VR/VA

Este projeto implementa a solução para o desafio descrito em `descricao.md`, com processamento de dados
via pandas e uma interface web usando FastAPI, além de um agente ReAct baseado em LangChain e LangGraph.

## Requisitos

- Python 3.8 ou superior
- OpenAI API Key (definida na variável de ambiente `OPENAI_API_KEY`)

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## Uso

### 1. Processamento direto

Inicie o servidor FastAPI:
```bash
uvicorn app.main:app --reload
```

Execute o endpoint de processamento:
```bash
curl -X POST http://127.0.0.1:8000/process
```
Isso irá gerar a planilha final `VR_MENSAL_05_2025_vfinal.xlsx` na raiz do projeto.

### 2. Agente de chat

Você pode interagir com o agente ReAct via endpoint `/agent`:
```bash
curl -X POST http://127.0.0.1:8000/agent \
     -H "Content-Type: application/json" \
     -d '{"messages":[{"role":"user","content":"Gerar planilha final de VR"}]}'
```

## Dados

Os arquivos de entrada estão na pasta `Dados` conforme fornecido.