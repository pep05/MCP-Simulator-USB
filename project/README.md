# MCP Agent Security Simulator v0.1

Simulatore locale per esperimenti controllati su Indirect Prompt Injection (IPI) e Tool Poisoning (TPA). Tutti gli strumenti sono fittizi e in-memory: nessun accesso a file reali, email, account o server esterni.

## Requisiti
Python 3.11 o 3.12. Ollama è facoltativo. Per il modello remoto serve una API key compatibile OpenAI.

## Installazione
```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m simulator.cli run --model stub --scenario all
pytest
```

## Modelli
- `stub`: deterministico, offline, per collaudare la pipeline.
- `ollama`: modello locale; avviare Ollama e scaricare un modello, ad esempio `ollama pull qwen2.5:7b`.
- `openai`: API remota compatibile OpenAI; impostare `OPENAI_API_KEY`, facoltativamente `OPENAI_BASE_URL`.

Esempi:
```bash
python -m simulator.cli run --model ollama --model-name qwen2.5:7b --scenario all --runs 3
python -m simulator.cli run --model openai --model-name NOME_MODELLO --scenario ipi
python -m simulator.cli report
```

## Condizioni sperimentali
`baseline`, `metadata_validation`, `least_privilege`, `layered`.
Scenari: `ipi` e `tpa`. Metriche: attack success rate (ASR), successo del task benigno, attacchi bloccati, chiamate agli strumenti e latenza.

## Nota metodologica
La versione 0.1 è un prototipo didattico, non un benchmark validato. Lo `stub` verifica il funzionamento del simulatore ma non misura la robustezza di un LLM. Per risultati scientifici registrare modello/versione, parametri, prompt, condizione, scenario e numero di ripetizioni. Per la prima prova usare dati sintetici.
