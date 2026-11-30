import asyncio
import json
import threading
import time
from dataclasses import dataclass, field

import streamlit as st
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agent_mcp.agent import root_agent

APP_NAME = "aquaagri"
USER_ID = "user"


@dataclass
class Reply:
    text: str
    tools: list = field(default_factory=list)   # [{"outil", "args"}]
    tables: list = field(default_factory=list)  # [{"titre", "rows"}]


@st.cache_resource
def _loop() -> asyncio.AbstractEventLoop:
    """Une boucle asyncio unique en arriere-plan : la session MCP y reste ouverte."""
    loop = asyncio.new_event_loop()
    threading.Thread(target=loop.run_forever, daemon=True).start()
    return loop


def _extract_rows(resp) -> list[dict]:
    """Extrait une liste de dict depuis les formats de reponse MCP courants."""
    if not isinstance(resp, dict):
        return []
    for key in ("result", "structuredContent"):
        val = resp.get(key)
        if isinstance(val, dict):
            val = val.get("result")
        if isinstance(val, list) and val and isinstance(val[0], dict):
            return val
    content = resp.get("content")
    if isinstance(content, list):
        rows = []
        for block in content:
            try:
                obj = json.loads(block.get("text", ""))
            except (ValueError, AttributeError):
                continue
            rows.extend(obj if isinstance(obj, list) else [obj])
        if rows and isinstance(rows[0], dict):
            return rows
    return []


class AgentClient:
    def __init__(self) -> None:
        self.service = InMemorySessionService()
        self.runner = Runner(
            agent=root_agent, app_name=APP_NAME, session_service=self.service
        )
        self._known: set[str] = set()

    async def _ask(self, session_id: str, question: str) -> Reply:
        if session_id not in self._known:
            await self.service.create_session(
                app_name=APP_NAME, user_id=USER_ID, session_id=session_id
            )
            self._known.add(session_id)

        msg = types.Content(role="user", parts=[types.Part(text=question)])
        reply = Reply(text="")
        last_args: dict = {}

        async for event in self.runner.run_async(
            user_id=USER_ID, session_id=session_id, new_message=msg
        ):
            for call in event.get_function_calls() or []:
                last_args = dict(call.args or {})
                reply.tools.append({"outil": call.name, "args": last_args})
            for fr in event.get_function_responses() or []:
                rows = _extract_rows(fr.response)
                if rows:
                    reply.tables.append(
                        {"titre": last_args.get("table_name", fr.name), "rows": rows}
                    )
            if event.is_final_response() and event.content and event.content.parts:
                reply.text = "".join(p.text or "" for p in event.content.parts)

        reply.text = reply.text or "Aucune réponse produite."
        return reply

    def ask(self, session_id: str, question: str, retries: int = 3) -> Reply:
        for attempt in range(retries):
            try:
                return asyncio.run_coroutine_threadsafe(
                    self._ask(session_id, question), _loop()
                ).result()
            except Exception as exc:
                if "503" in str(exc) and attempt < retries - 1:
                    time.sleep(2 * (attempt + 1))  # attend 2 s, puis 4 s
                    continue
                raise


@st.cache_resource
def get_client() -> AgentClient:
    return AgentClient()