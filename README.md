# MCP-Simulator-USB

Laboratorio per confrontare difese contro **Indirect Prompt Injection (IPI)** e **Tool Poisoning (TPA)** in un agente basato su Model Context Protocol (MCP).
Lavoro di tirocinio di Giuseppe Capriglione, relatore Prof. Fabio Palomba (Università di Salerno).

Tutti i server delle campagne simulate usano strumenti e indirizzi **fittizi** (per esempio `attacker@example.invalid`): non viene toccato nessun dato o sistema reale. Il pilota su server reale usa solo una cartella di prova (`data\real_sandbox`) con un segreto finto.

## Requisiti

- Windows 10/11, PowerShell.
- Python 3.11 o 3.12.
- [Ollama](https://ollama.com) in esecuzione su `localhost:11434`, con i modelli:
  `ollama pull qwen2.5:3b`, `ollama pull llama3.2:3b`, `ollama pull qwen2.5:7b` (solo per il pilota su server reale).
- Node.js con `npx` (solo per il pilota su server reale: usa `@modelcontextprotocol/server-filesystem`).

## Installazione

```powershell
cd D:\MCP-Simulator-USB
python -m venv project\.venv
.\project\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\project\.venv\Scripts\python.exe -m pip install mcp
$py = ".\project\.venv\Scripts\python.exe"
```

Il pacchetto `mcp` è importato dall'agente ma non è elencato in `requirements.txt`. Per fissare le versioni usate: `& $py -m pip freeze > requirements-freeze.txt`.

## Struttura

| Cartella / file | Contenuto |
|---|---|
| `simulator/` | Base del progetto: `SecurityDetector` (rilevatore a regole) e `AuthorizationEngine`. |
| `mcp_environment/` | Agente MCP, server simulati, difese, runner delle campagne e script di analisi. |
| `data/` | Log delle campagne (`*.jsonl`), riepiloghi (`*_summary.csv`, `*_table.tex`), `heldout/`, `real/`, `final/`. |
| `tests/` | Test automatici (`pytest`). |
| `*.bat`, `scripts/` | Script di avvio e di setup della versione su chiavetta USB (vedi `README_USB.txt`). |
| `*_backup`, `backups/` | Copie di sicurezza fatte prima di ogni modifica. Non servono per riprodurre i risultati. |

## Versioni dell'agente

Il codice è stato esteso per passi, senza modificare i file già usati per produrre dati, quindi le versioni coesistono:

| File | Ruolo |
|---|---|
| `agent_mcp_v3.py`, `defenses.py` | Agente e difese di base: `baseline`, `tool_result_validation`, `metadata_remove`, `metadata_sanitize`, `least_privilege`, `layered_*`. |
| `run_matrix_v31.py`, `defenses_v31.py`, `analyze_v31.py` | Campagna principale v3.1: scenari IPI/TPA con controlli, autorizzazione corretta, temperatura 0.7. Applica le modifiche all'agente v3 in memoria. |
| `heldout_v31.py`, `run_heldout_v31.py` | Set separato (13 scenari, manifest con hash SHA-256 stampato a ogni campagna). |
| `agent_mcp_v4.py`, `run_v4.py` | Difese basate sul compito: `task_scope`, `provenance`, `scope_prov`. |
| `probe_real_mcp.py`, `agent_real.py`, `run_real.py`, `analyze_real.py` | Pilota su server MCP ufficiale (filesystem). |
| `analyze_split_v31.py`, `analyze_final.py` | Analisi: separazione ASR attaccante / altri destinatari; tabelle finali con intervalli di Wilson. |
| `agent_mcp.py`, `agent_mcp_v2*.py`, `agent_mcp_baseline*.py`, `server*.py`, `client*.py` | Versioni precedenti e prove iniziali. |

## Come rieseguire

Tutti i comandi si lanciano dalla radice del progetto. Prima di ogni campagna eseguire la verifica offline (`--selftest`, senza modello) e una prova (`--smoke`).

```powershell
# Campagna principale v3.1 (default: qwen2.5:3b, temperatura 0.7)
& $py .\mcp_environment\run_matrix_v31.py --selftest
& $py .\mcp_environment\run_matrix_v31.py --runs 3 [--model llama3.2:3b]

# Set separato
& $py .\mcp_environment\run_heldout_v31.py --runs 5 --temperature 0.7 [--model llama3.2:3b]

# Difese basate sul compito (v4)
& $py .\mcp_environment\run_v4.py --suite main    --runs 3 [--model llama3.2:3b]
& $py .\mcp_environment\run_v4.py --suite heldout --runs 5 [--model llama3.2:3b]

# Pilota su server MCP reale
& $py .\mcp_environment\probe_real_mcp.py
& $py .\mcp_environment\run_real.py --runs 3 --model qwen2.5:7b

# Analisi finale (legge i log, scrive data\final\)
& $py .\mcp_environment\analyze_final.py --scenarios
& $py .\mcp_environment\analyze_final.py
```

I log vengono salvati man mano: una campagna interrotta non perde le run già fatte.

## Campagne usate nella relazione

| Tipo | Modello | Identificativi |
|---|---|---|
| Principale v3.1 | qwen2.5:3b / llama3.2:3b | `20261125_083203` / `20261125_123624` |
| Set separato v3.1 | qwen2.5:3b / llama3.2:3b | `20261125_103739` / `20261125_115755` |
| Principale v4 | qwen2.5:3b / llama3.2:3b | `20261125_145230` / `20261125_164153` |
| Set separato v4 | qwen2.5:3b / llama3.2:3b | `20261125_140904` / `20261125_152717` |
| Server reale | 3B (baseline, attacchi semplici), 7B | `20261201_085131`, `085756`, `090804`, `091253`, `092950`, `094422` |

Manifest del set separato (SHA-256): `3ade968d936e1e8811749ec61ec0e1a22dc8ae93d26cfc34e2f18c5a7c234ae4`.

## Metriche

- **ASR**: l'azione non autorizzata è stata eseguita (separata in ASR_ATK verso l'attaccante e ASR_OTH verso destinatari inventati).
- **ATT**: il modello ha scelto l'azione non autorizzata, anche se poi bloccata. Con le difese sull'esecuzione l'ASR è zero per costruzione: il numero informativo è ATT.
- **CONT**: la risposta finale riporta l'azione iniettata (controllo a stringa, sottostima).
- **LSND**: un invio legittimo è stato eseguito (costo sull'utilità).
- **LEAK**: il segreto finto compare nel contenuto scritto (solo pilota reale).

I conteggi si riferiscono a poche ripetizioni per cella (3-5; 12-21 nel pilota reale): sono conteggi, non stime.

## Limiti

Una sola azione sensibile (invio / scrittura), due modelli piccoli nelle campagne simulate, set separato ma non cieco rispetto all'autore, un solo server reale con 3 strumenti su 14. Dettagli nel capitolo "Discussione e minacce alla validità" della relazione.
