# Piazza Quiz

Gioca in parrocchia con tre viste sulla stessa app. Serve un solo dispositivo per giocatore. Per una serata a squadre, ogni giocatore sceglie il proprio gruppo.

## Prova dal PC Windows

1. Estrai tutta la cartella in una posizione scrivibile. Occorre Python 3.12 con launcher py. Apri Avvia.cmd. Il primo avvio scarica le dipendenze da Internet.
2. Leggi la password generata nel file .streamlit/secrets.toml con Blocco note. Tienila privata. Apri il Local URL indicato nella finestra, in genere http://localhost:8501.
3. Per provare sui telefoni usa il Network URL del PC con i telefoni sulla stessa rete Wi-Fi privata. La rete deve consentire la comunicazione tra dispositivi. Lascia la finestra aperta. Per fermare usa Ctrl+C. Per la prova locale usa dati fittizi. Il collegamento locale HTTP non è cifrato.
4. Le partite restano nel file piazza.db. Non pubblicare il database o il file dei segreti. La copia locale è separata dall'app online.

## Serata

- Scegli Regia ed editor e accedi. In Editor puoi modificare la demo oppure scegliere Nuovo quiz. Ogni riga richiede domanda, tre opzioni diverse e lettera corretta. La spiegazione è facoltativa. Conferma l'ultima cella con Invio e salva prima di cambiare vista. Un titolo diverso crea una copia.
- In Partite scegli quiz, timer e modalità. Premi Crea partita. Annota il codice per riaprire la regia o rivedere la classifica. Le modifiche successive al quiz valgono solo per le nuove partite.
- Sul proiettore apri Maxischermo e digita il codice. Usa F11 su Windows. Puoi gestire la regia dal telefono aprendo lo stesso sito e riprendendo la partita con il codice.
- Condividi il link base e il codice o copia il link giocatori dalla regia. I partecipanti inseriscono un soprannome di fantasia. Chi chiude la scheda può rientrare con il codice personale visibile sotto il gioco. Un soprannome nuovo crea un nuovo giocatore.
- Attendi gli iscritti, avvia e segui le risposte ricevute. A zero il voto si blocca. Premi Chiudi e svela per mostrare risultati e spiegazione. Con timer impostato a 0 il voto rimane aperto fino alla chiusura manuale. Un punto per risposta corretta. Ogni squadra ottiene la media dei punti dei propri iscritti. Per la classifica finale premi il pulsante dopo l'ultima soluzione.
- Le viste si aggiornano ogni 1,5 secondi circa. Se cade la connessione verifica il voto registrato prima di avanzare. Il codice partita è un invito informale, non una protezione per dati riservati. I soprannomi sono visibili e le partite restano in archivio senza scadenza automatica.

## Pubblicazione su Streamlit Community Cloud

1. Crea un repository GitHub dedicato e carica app.py, gioco.py, requirements.txt e .streamlit/config.toml mantenendo la struttura. Non caricare mai secrets.toml, .venv o file .db. Il progetto non dipende da Estalia.
2. Per un archivio permanente crea un progetto Supabase dedicato. In Connect copia la stringa PostgreSQL del Session pooler, inserendo la password del database con codifica URL. Usa una connessione SSL. Al primo avvio l'app crea schema piazza_privata e tabella piazza. Non esporre lo schema alla Data API.
3. Su https://share.streamlit.io crea un'app dal repository, file app.py, Python 3.12. Nelle impostazioni Secrets inserisci i due valori reali al posto degli esempi seguenti.

```toml
REGIA_PASSWORD = "sostituisci-con-una-password-lunga-e-casuale"
DATABASE_URL = "postgresql://utente:password@host:5432/postgres?sslmode=require"
```

4. Per far giocare senza account Streamlit abilita l'accesso pubblico all'app con contenuti adatti alla condivisione. Tieni segreta la password della regia. Senza DATABASE_URL l'archivio locale sul cloud può andare perso. Accedi alla regia e verifica che non compaia l'avviso SQLite.
5. Prima della serata apri l'app in anticipo e prova da due telefoni, uno su rete mobile. Verifica voto, scadenza, soluzione, classifica e recupero dopo la chiusura della pagina.

## Verifiche

Con Python 3.12 esegui pip install -r requirements.txt e poi python prova.py. Il test usa una cartella temporanea. Sono stati verificati con SQLite 20 giocatori simultanei per 6 domande, 120 voti validi, 120 reinvii respinti, 6 tentativi fuori tempo respinti e le classifiche. Streamlit AppTest ha verificato il salvataggio della demo e un turno in tre sessioni. Non equivale a 20 telefoni connessi al cloud. Avvio Windows, Supabase e pubblicazione online restano da collaudare.
