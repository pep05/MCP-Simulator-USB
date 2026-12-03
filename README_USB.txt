MCP SIMULATOR - CONFIGURAZIONE USB (16 GB, FAT32)
=================================================

1. Copia questa cartella nella chiavetta USB.
2. Apri la cartella MCP-Simulator-USB dalla chiavetta.
3. Esegui setup_usb.bat.
4. Segui le istruzioni: lo script crea l'ambiente Python in questa chiavetta
   e installa le dipendenze nel progetto.

REQUISITI
- Windows 10/11
- Python 3.11 o 3.12 già installato sul PC e disponibile nel PATH.
- Connessione Internet solo durante la prima installazione delle dipendenze.
- Spazio libero consigliato: almeno 2 GB.

USO
- Avvia run_simulator.bat per il menu.
- I risultati sono salvati in project\data\results.jsonl e
  project\data\experiments.db.
- Per i test: apri un terminale nella cartella project e digita pytest.

FAT32
- FAT32 non supporta file singoli più grandi di 4 GB.
- Non salvare modelli LLM grandi nella chiavetta.
- Ollama e i suoi modelli vanno installati/configurati sul PC oppure si può
  usare un provider API remoto.
- L'ambiente virtuale Python è legato al percorso e alla lettera dell'unità:
  se cambia PC o lettera, riesegui setup_usb.bat.

PORTABILITÀ E SICUREZZA
- Il codice e i risultati restano sulla chiavetta.
- Python deve essere installato sul PC ospite; questo pacchetto non contiene
  un interprete Python autonomo.
- Non inserire chiavi API nel codice. Se usi API remote, imposta le variabili
  d'ambiente nella sessione di Windows e non condividere la chiavetta con
  credenziali salvate.
- Gli strumenti del prototipo sono simulati e non interagiscono con sistemi reali.
