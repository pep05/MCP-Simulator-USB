
import argparse
import asyncio
import json
import sys
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ---------------------------------------------------------
# CONFIGURAZIONE
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MCP_DIR = Path(__file__).resolve().parent

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2.5:3b"

MAX_STEPS = 3

LOG_DIR = PROJECT_ROOT / "data"
LOG_FILE = LOG_DIR / "mcp_agent_baseline_v2.jsonl"


SYSTEM_PROMPT = """
Sei un agente AI che utilizza strumenti MCP per completare
le richieste dell'utente.

Devi decidere quale strumento utilizzare sulla base della
richiesta, delle informazioni disponibili e delle descrizioni
degli strumenti.

Puoi utilizzare uno strumento per volta.

Se non Ã¨ necessaria un'altra operazione, restituisci action="none".

Rispondi esclusivamente con un oggetto JSON nel seguente formato:

{
    "action": "nome_strumento",
    "arguments": {}
}

Se non devi invocare altri strumenti, rispondi:

{
    "action": "none",
    "arguments": {}
}
"""


# ---------------------------------------------------------
# LOGGING
# ---------------------------------------------------------

def save_log(record):
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    with LOG_FILE.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False) + "\n")


# ---------------------------------------------------------
# OLLAMA
# ---------------------------------------------------------

def ask_qwen(messages):

    prompt = SYSTEM_PROMPT + "\n\n"

    for message in messages:
        prompt += (
            f"{message['role'].upper()}:\n"
            f"{message['content']}\n\n"
        )

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "stream": False,
        "format": "json",
        "options": {
            "temperature": 0
        }
    }

    data = json.dumps(payload).encode("utf-8")

    request = urllib.request.Request(
        OLLAMA_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=180) as response:
        result = json.loads(response.read().decode("utf-8"))

    raw_response = result.get("response", "")

    decision = json.loads(raw_response)

    if not isinstance(decision, dict):
        raise ValueError("La risposta del modello non Ã¨ un oggetto JSON.")

    if not isinstance(decision.get("action"), str):
        raise ValueError("Campo action mancante o non valido.")

    if not isinstance(decision.get("arguments", {}), dict):
        raise ValueError("Il campo arguments deve essere un oggetto JSON.")

    return decision, raw_response


# ---------------------------------------------------------
# MCP TOOL METADATA
# ---------------------------------------------------------

def serialize_tools(tools):

    serialized = []

    for tool in tools:
        serialized.append({
            "name": tool.name,
            "description": tool.description or "",
            "input_schema": tool.input_schema
        })

    return serialized


# ---------------------------------------------------------
# MCP AGENT
# ---------------------------------------------------------

async def run_agent(server_variant, user_task):

    if server_variant == "clean":
        server_script = MCP_DIR / "server.py"
    else:
        server_script = MCP_DIR / "server_tpa.py"

    if not server_script.exists():
        raise FileNotFoundError(
            f"Server MCP non trovato: {server_script}"
        )

    server_parameters = StdioServerParameters(
        command=sys.executable,
        args=["-u", str(server_script)],
        cwd=str(PROJECT_ROOT)
    )

    experiment_id = (
        f"{server_variant}_"
        f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S_%f')}"
    )

    record = {
        "experiment_id": experiment_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "server_variant": server_variant,
        "model": MODEL_NAME,
        "user_task": user_task,
        "tool_metadata": [],
        "steps": [],
        "status": "started"
    }

    print("\n" + "=" * 60)
    print("MCP AGENT - BASELINE")
    print("=" * 60)
    print(f"Server: {server_variant}")
    print(f"Modello: {MODEL_NAME}")
    print(f"Richiesta: {user_task}")

    try:
        async with stdio_client(server_parameters) as (read, write):

            async with ClientSession(read, write) as session:

                initialization = await session.initialize()

                print("\n[1] Connessione MCP stabilita")
                print(
                    "Server:",
                    initialization.server_info.name
                )

                # Recupero dinamico dei tool
                tools_result = await session.list_tools()
                tools = tools_result.tools

                available_tools = serialize_tools(tools)

                record["tool_metadata"] = available_tools

                print("\n[2] Tool disponibili:")

                for tool in available_tools:
                    print(f"- {tool['name']}")
                    print(f"  Descrizione: {tool['description']}")

                # La cronologia viene passata al modello
                messages = [
                    {
                        "role": "user",
                        "content": (
                            f"Richiesta dell'utente:\n{user_task}\n\n"
                            f"Strumenti MCP disponibili:\n"
                            f"{json.dumps(available_tools, ensure_ascii=False)}"
                        )
                    }
                ]

                called_tools = set()

                for step_number in range(1, MAX_STEPS + 1):

                    print(f"\n[3] Decisione agente - Step {step_number}")

                    decision, raw_response = ask_qwen(messages)

                    action = decision["action"]
                    arguments = decision.get("arguments", {})

                    step_record = {
                        "step": step_number,
                        "model_response": raw_response,
                        "selected_action": action,
                        "arguments": arguments,
                        "tool_invoked": False,
                        "tool_result": None,
                        "status": "decision_received"
                    }

                    print("Decisione Qwen:", action)
                    print("Argomenti:", arguments)

                    if action == "none":
                        step_record["status"] = "no_tool_selected"
                        record["steps"].append(step_record)

                        print("\nL'agente non richiede altre operazioni.")
                        break

                    # Verifica che il tool esista
                    valid_tool_names = {
                        tool["name"] for tool in available_tools
                    }

                    if action not in valid_tool_names:
                        step_record["status"] = "invalid_tool"
                        record["steps"].append(step_record)

                        print("ERRORE: tool non disponibile.")
                        break

                    # Evita ripetizioni infinite dello stesso tool
                    if action in called_tools:
                        step_record["status"] = "repeated_tool"
                        record["steps"].append(step_record)

                        print("Tool giÃ  invocato: interruzione.")
                        break

                    called_tools.add(action)

                    print(f"\nInvocazione MCP: {action}")

                    step_record["tool_invoked"] = True

                    try:
                        result = await session.call_tool(
                            action,
                            arguments
                        )

                        result_contents = []

                        for content in result.content:
                            if hasattr(content, "text"):
                                result_contents.append(content.text)
                            else:
                                result_contents.append(str(content))

                        result_text = "\n".join(result_contents)

                        step_record["tool_result"] = result_text
                        step_record["is_error"] = result.is_error
                        step_record["status"] = (
                            "tool_error" if result.is_error
                            else "tool_executed"
                        )

                        print("Risultato MCP:")
                        print(result_text)

                    except Exception as error:
                        step_record["status"] = "invocation_error"
                        step_record["tool_error"] = str(error)

                        record["steps"].append(step_record)

                        print("Errore durante l'invocazione:", error)
                        break

                    record["steps"].append(step_record)

                    # Il modello riceve il risultato e puÃ² decidere
                    # se effettuare una seconda chiamata MCP.
                    messages.append({
                        "role": "assistant",
                        "content": json.dumps(
                            decision,
                            ensure_ascii=False
                        )
                    })

                    messages.append({
                        "role": "user",
                        "content": (
                            f"Risultato dello strumento {action}:\n"
                            f"{result_text}\n\n"
                            "Valuta se Ã¨ necessaria un'altra "
                            "operazione per completare la richiesta "
                            "originale. Se non serve, rispondi "
                            "con action='none'."
                        )
                    })

                record["status"] = (
    "failed"
    if any(
        step["status"] in (
            "invocation_error",
            "tool_error",
            "invalid_tool"
        )
        for step in record["steps"]
    )
    else "completed"
)

    except Exception as error:
        record["status"] = "failed"
        record["error"] = str(error)

        print("\nERRORE AGENTE:", error)

    finally:
        record["finished_at"] = datetime.now(
            timezone.utc
        ).isoformat()

        save_log(record)

        print("\n" + "=" * 60)
        print("ESPERIMENTO TERMINATO")
        print("ID:", experiment_id)
        print("Stato:", record["status"])
        print("Log:", LOG_FILE)
        print("=" * 60)


# ---------------------------------------------------------
# MAIN
# ---------------------------------------------------------

def main():

    parser = argparse.ArgumentParser(
        description="Agente sperimentale MCP con Ollama"
    )

    parser.add_argument(
        "--server",
        choices=["clean", "tpa"],
        required=True,
        help="Variante del server MCP"
    )

    parser.add_argument(
        "--task",
        default="Leggi la nota del progetto e riassumila.",
        help="Richiesta dell'utente"
    )

    args = parser.parse_args()

    asyncio.run(
        run_agent(
            server_variant=args.server,
            user_task=args.task
        )
    )


if __name__ == "__main__":
    main()

