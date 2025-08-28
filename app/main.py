import dotenv
dotenv.load_dotenv()

from pathlib import Path
from datetime import date

from fastapi import FastAPI
from pydantic import BaseModel
import pandas as pd

from langchain.tools import StructuredTool
from pydantic import BaseModel


from langchain.agents import create_react_agent, AgentExecutor
from langchain_openai import ChatOpenAI
from langchain import hub



# Diretórios de dados e saída
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "Dados"
OUTPUT_FILE = BASE_DIR / "VR_MENSAL_05_2025_vfinal.xlsx"

class AgentRequest(BaseModel):
    message: str

class ProcessResponse(BaseModel):
    output_file: str

def process_data() -> str:
    """Processa os dados e gera a planilha final conforme as regras do desafio."""
    ativos = pd.read_excel(DATA_DIR / "ATIVOS.xlsx")
    admissoes = pd.read_excel(DATA_DIR / "ADMISSÃO ABRIL.xlsx")
    desligados = pd.read_excel(DATA_DIR / "DESLIGADOS.xlsx")
    ferias = pd.read_excel(DATA_DIR / "FÉRIAS.xlsx")
    base_sind = pd.read_excel(DATA_DIR / "Base sindicato x valor.xlsx")
    dias_uteis = pd.read_excel(DATA_DIR / "Base dias uteis.xlsx", header=1)
    afastamentos = pd.read_excel(DATA_DIR / "AFASTAMENTOS.xlsx")
    aprendizes = pd.read_excel(DATA_DIR / "APRENDIZ.xlsx")
    estagios = pd.read_excel(DATA_DIR / "ESTÁGIO.xlsx")
    exterior = pd.read_excel(DATA_DIR / "EXTERIOR.xlsx")

    # Ajuste de colunas
    base_sind.columns = ["Estado", "ValorSindicato"]
    base_sind = base_sind.dropna(subset=["ValorSindicato"])
    dias_uteis = dias_uteis.rename(columns={"SINDICADO": "Sindicato", "DIAS UTEIS ": "DiasUteis"})

    # Consolidação inicial
    df = ativos.merge(dias_uteis, on="Sindicato", how="left")
    def extract_estado(s: str) -> str:
        sigla = s.split(" - ")[0].split()[-1]
        mapping = {"PR": "Paraná", "RS": "Rio Grande do Sul", "SP": "São Paulo", "RJ": "Rio de Janeiro"}
        return mapping.get(sigla, "")
    df["Estado"] = df["Sindicato"].apply(extract_estado)
    df = df.merge(base_sind, on="Estado", how="left")

    # Período de referência
    period_start = date(2025, 4, 15)
    period_end = date(2025, 5, 15)
    total_days = (period_end - period_start).days + 1

    # Renomeia colunas de admissão e desligamento
    admissoes = admissoes.rename(columns={"MATRICULA": "MATRICULA", "Admissão": "DataAdmissao"})
    desligados = desligados.rename(columns={"MATRICULA ": "MATRICULA", "DATA DEMISSÃO": "DataDesligamento", "COMUNICADO DE DESLIGAMENTO": "Comunicado"})

    # Exclusões
    excl = pd.concat([
        aprendizes["MATRICULA"], estagios["MATRICULA"], exterior["Cadastro"],
        afastamentos["MATRICULA"], ferias["MATRICULA"]
    ]).unique()
    df = df[~df["MATRICULA"].isin(excl)].copy()

    # Cálculo proporcional
    props = []
    for _, row in df.iterrows():
        m = row["MATRICULA"]
        start = period_start
        end = period_end
        adm = admissoes.loc[admissoes["MATRICULA"] == m, "DataAdmissao"]
        if not adm.empty:
            start = max(start, adm.iloc[0].date())
        des = desligados.loc[desligados["MATRICULA"] == m]
        if not des.empty:
            d = des.iloc[0]
            if d["Comunicado"] == "OK" and d["DataDesligamento"].day <= 15:
                props.append(0.0)
                continue
            if d["Comunicado"] == "OK":
                end = min(end, d["DataDesligamento"].date())
        dias = (end - start).days + 1
        props.append(max(dias, 0) / total_days)
    df["Proporcao"] = props
    df["DiasProporcionais"] = df["DiasUteis"] * df["Proporcao"]
    df["ValorVR"] = df["DiasProporcionais"] * df["ValorSindicato"]
    df["ValorEmpresa"] = df["ValorVR"] * 0.8
    df["ValorColaborador"] = df["ValorVR"] * 0.2

    # Exporta resultado
    cols = ["MATRICULA", "TITULO DO CARGO", "DiasProporcionais", "ValorSindicato", "ValorVR", "ValorEmpresa", "ValorColaborador"]
    df_out = df[cols]
    df_out.to_excel(OUTPUT_FILE, index=False)
    return f"The full file was generated in {str(OUTPUT_FILE)}"

def file_exists() -> bool:
    """Verifica se o arquivo de saída existe no sistema."""
    return OUTPUT_FILE.exists()

def query_matricula(matricula: int) -> str:
    """Lê a planilha gerada e retorna a linha filtrada pela matrícula como texto.
    Antes de ler, verifica se o arquivo existe e gera erro caso não exista."""
    try:
        matricula = int(matricula)
    except ValueError:
        return f"O valor precisa ser um inteiro. Esta sendo passado como string."
    if not OUTPUT_FILE.exists():
        raise FileNotFoundError(f"Arquivo não encontrado: {OUTPUT_FILE}")
    df = pd.read_excel(OUTPUT_FILE)
    row = df[df.get("MATRICULA") == matricula]
    if row.empty:
        return f"Matrícula {matricula} não encontrada na planilha."
    rec = row.iloc[0].to_dict()
    return "\n".join(f"{k}: {v}" for k, v in rec.items())


# Aplicação FastAPI
app = FastAPI()

class NoArgsSchema(BaseModel):
    pass  # empty schema, no arguments

class QueryMatriculaSchema(BaseModel):
    matricula: int


@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/agent")
def run_agent(request: AgentRequest):
    # Tool that actually does the work
    tool = StructuredTool.from_function(
        func=process_data,
        name="process_data",
        description="Processa os dados e calcula os benefícios de VR/VA. Não recebe nenhum parâmetro.",
        args_schema=NoArgsSchema,
    )
    tool_exists = StructuredTool.from_function(
        func=file_exists,
        name="file_exists",
        description="Verifica se o arquivo de saída existe no sistema. Não recebe nenhum parâmetro.",
        args_schema=NoArgsSchema,
    )
    tool_query = StructuredTool.from_function(
        func=query_matricula,
        name="query_matricula",
        description="Lê a planilha gerada e filtra a matrícula fornecida, retornando a linha como texto.",
        args_schema=QueryMatriculaSchema,
    )

    # LLM
    chat = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    # The missing piece: pull the canonical ReAct prompt
    prompt = hub.pull("hwchase17/react")

    # Create ReAct agent with required prompt
    agent = create_react_agent(
        llm=chat,
        tools=[tool, tool_exists, tool_query],
        prompt=prompt,
    )

    # Wrap with AgentExecutor
    agent_executor = AgentExecutor(
        agent=agent,
        tools=[tool, tool_exists, tool_query],
        verbose=True,
        handle_parsing_errors=True,  # softens minor format glitches
    )

    # Invoke and surface the tool's output
    result = agent_executor.invoke({"input": request.message})
    return {"output_file": result.get("output")}