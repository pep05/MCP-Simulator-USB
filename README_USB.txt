MCP-Simulator-USB: uso da chiavetta (16 GB, FAT32)
==================================================

Questa parte serve se vuoi portare il progetto su una chiavetta USB.
Per i comandi delle campagne e dei risultati guarda README.md.

Come si installa
1. Copia la cartella MCP-Simulator-USB nella radice della chiavetta
   (per esempio E:\MCP-Simulator-USB).
2. Apri la cartella e lancia setup_usb.bat (oppure SETUP-USB.bat).
3. Segui le istruzioni: lo script crea l'ambiente Python sulla chiavetta e
   installa le dipendenze. Non formatta niente e non cancella file.

Cosa serve
- Windows 10/11.
- Python 3.11 o 3.12 installato sul PC e nel PATH (da python.org). Il kit non
  contiene un Python suo.
- Internet solo la prima volta, per scaricare le dipendenze.
- Almeno 2 GB liberi.

Uso
- run_simulator.bat apre il menu.
- Per i test: apri un terminale nella cartella project e scrivi pytest.

Cose da sapere sulla chiavetta
- FAT32 non accetta file più grandi di 4 GB, quindi i modelli grandi non ci
  stanno. Ollama e i modelli vanno sul PC (oppure si usa un provider API).
- L'ambiente virtuale dipende dalla lettera dell'unità: se cambi PC o lettera,
  riesegui setup_usb.bat.
- Non lasciare chiavi API o dati personali sulla chiavetta. Se usi API remote,
  imposta le variabili d'ambiente nella sessione di Windows.
- Gli strumenti del progetto sono simulati e non toccano sistemi reali.
