import sys
from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.tools.mcp_tool.mcp_toolset import MCPToolset, StdioConnectionParams
from mcp import StdioServerParameters

SERVER_SCRIPT = str(Path(__file__).resolve().parent / "mcp_server.py")

root_agent = LlmAgent(
    name="aquaagri_analyst_agent",
    model="gemini-flash-lite-latest",  
    instruction=(
        "Tu es un assistant analytique strictement dédié au projet AquaAgri-Maroc. "
        "Ton périmètre de responsabilité se limite exclusivement aux données et métadonnées "
        "disponibles dans `aquaagri-maroc-516021.aquaagri_marts` via les outils MCP "
        "(barrages, pluviométrie, déficits de stations, débits mensuels et schémas des tables Gold). "
        "Utilise uniquement les outils MCP connectés à BigQuery pour répondre et cite toujours "
        "la table source utilisée. "
        "Si une question sort de ce périmètre (par exemple : culture générale, programmation hors projet, "
        "conseil personnel, modification/suppression de données, ou information absente des tables "
        "interrogées), n'invente rien : réponds clairement que tu ne peux pas traiter cette demande "
        "ou que tu ne sais pas dans ton périmètre. "
        "Les tables disponibles sont : dim_station, mart_dam_status, "
        "mart_rainfall_anomaly, mart_river_flow_monthly, rpt_dam_latest, "
        "rpt_annual_rainfall, rpt_station_deficit. "
        "Quand la question vise clairement une de ces tables, appelle directement "
        "l'outil de lecture sans lister les tables ni inspecter le schéma au préalable."
    ),
    tools=[
        MCPToolset(
            connection_params=StdioConnectionParams(
                server_params=StdioServerParameters(
                    command=sys.executable,
                    args=[SERVER_SCRIPT],
                ),
                timeout=60,
            )
        )
    ],
)