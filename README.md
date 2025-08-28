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

Em seguida, execute o endpoint de processamento para (re)gerar a planilha completa:
```bash
curl -X POST http://127.0.0.1:8000/process
```
Isso irá gerar (ou sobrescrever) o arquivo `VR_MENSAL_05_2025_vfinal.xlsx` na raiz do projeto.

### 2. Interagir com o agente ReAct

O endpoint `/agent` aceita um JSON com o campo `message` em formato livre. O agente é configurado com três ferramentas:

- `file_exists()`: checa se o arquivo já existe.
- `process_data()`: gera a planilha completa de VR/VA.
- `query_matricula(matricula: int)`: filtra a planilha pelo número de matrícula e retorna a linha como texto.

O agente irá, automaticamente, chamar `file_exists()`, depois `process_data()` caso o arquivo não exista, e então `query_matricula()` para retornar o registro solicitado.

#### Exemplos de uso do agente

- **Gerar a planilha completa**
```bash
curl -X POST http://127.0.0.1:8000/agent \
     -H "Content-Type: application/json" \
     -d '{"message":"Gerar planilha final de VR"}'
```

- **Verificar existência do arquivo**
```bash
curl -X POST http://127.0.0.1:8000/agent \
     -H "Content-Type: application/json" \
     -d '{"message":"Verificar se o arquivo de VR já foi gerado"}'
```

- **Consultar dados de uma matrícula específica**
```bash
curl -X POST http://127.0.0.1:8000/agent \
     -H "Content-Type: application/json" \
     -d '{"message":"Consultar matrícula 12345"}'
```

### 3. Observação

Ao usar o agente para consultar por matrícula, o servidor garante que a planilha completa seja (re)gerada caso ainda não exista.

## Dados

Os arquivos de entrada estão na pasta `Dados` conforme fornecido.