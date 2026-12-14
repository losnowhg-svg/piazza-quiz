import json, secrets, sqlite3, time
from contextlib import contextmanager, closing

DEMO = [
    [
        "Chi costruì l’arca?",
        "Mosè",
        "Noè",
        "Pietro",
        1,
        "Nella Genesi, Noè porta sull’arca la sua famiglia e gli animali.",
    ],
    [
        "Quale pianeta è chiamato pianeta rosso?",
        "Marte",
        "Venere",
        "Saturno",
        0,
        "Il colore è dovuto agli ossidi di ferro sulla superficie.",
    ],
    [
        "Quanti sono gli evangelisti del Nuovo Testamento?",
        "Due",
        "Tre",
        "Quattro",
        2,
        "Matteo, Marco, Luca e Giovanni.",
    ],
    [
        "In quale città si trova il Colosseo?",
        "Verona",
        "Roma",
        "Napoli",
        1,
        "Il Colosseo è conosciuto anche come Anfiteatro Flavio.",
    ],
    [
        "Chi affrontò Golia con una fionda?",
        "Davide",
        "Giuseppe",
        "Samuele",
        0,
        "Il racconto è nel primo libro di Samuele.",
    ],
    [
        "Quanti minuti dura una partita di calcio regolamentare tra adulti, recupero escluso?",
        "60",
        "80",
        "90",
        2,
        "Due tempi da 45 minuti.",
    ],
]
TEAMS = ["Corallo", "Menta", "Sole", "Oceano"]


class Store:
    def __init__(self, url="", path="piazza.db"):
        self.path, self.pool = path, None
        if url:
            from psycopg_pool import ConnectionPool

            self.pool = ConnectionPool(
                url, min_size=1, max_size=5, kwargs={"prepare_threshold": None}
            )
        with self.tx(True) as run:
            if self.pool:
                run("CREATE SCHEMA IF NOT EXISTS piazza_privata")
                run("SET LOCAL search_path TO piazza_privata")
            run(
                "CREATE TABLE IF NOT EXISTS piazza (id TEXT PRIMARY KEY, body TEXT NOT NULL)"
            )
            run(
                "INSERT INTO piazza VALUES (?,?) ON CONFLICT(id) DO NOTHING",
                ("catalogo", json.dumps({"Serata in oratorio": DEMO})),
            )

    @contextmanager
    def tx(self, write=False):
        if self.pool:
            with self.pool.connection() as conn:
                conn.execute("SET LOCAL search_path TO piazza_privata")
                yield lambda sql, args=(): conn.execute(sql.replace("?", "%s"), args)
        else:
            with closing(sqlite3.connect(self.path, timeout=15)) as conn, conn:
                if write:
                    conn.execute("BEGIN IMMEDIATE")
                yield conn.execute

    def get(self, code, change=None):
        with self.tx(change is not None) as run:
            lock = " FOR UPDATE" if self.pool and change else ""
            row = run("SELECT body FROM piazza WHERE id=?" + lock, (code,)).fetchone()
            if not row:
                raise ValueError("Partita non trovata. Controlla il codice.")
            obj = json.loads(row[0])
            if change:
                change(obj)
                run("UPDATE piazza SET body=? WHERE id=?", (json.dumps(obj), code))
            return obj

    def create(self, title, questions, seconds, teams):
        game = dict(
            title=title,
            questions=questions,
            seconds=seconds,
            teams=teams,
            phase="attesa",
            index=-1,
            end=0,
            players={},
            votes={},
        )
        with self.tx(True) as run:
            for _ in range(100):
                code = str(1000 + secrets.randbelow(9000))
                if run(
                    "INSERT INTO piazza VALUES (?,?) ON CONFLICT(id) DO NOTHING",
                    (code, json.dumps(game)),
                ).rowcount:
                    return code
        raise ValueError("Riprova a creare la partita.")


def join(g, token, name, team):
    name = " ".join(name.split())
    if not 1 <= len(name) <= 20 or g["phase"] == "fine":
        raise ValueError(
            "Controlla il soprannome o verifica che la partita sia ancora attiva."
        )
    if any(p[0].casefold() == name.casefold() for p in g["players"].values()):
        raise ValueError("Soprannome già usato. Scegline un altro.")
    if g["teams"] and team not in TEAMS:
        raise ValueError("Seleziona la squadra.")
    g["players"][token] = [name, team if g["teams"] else ""]


def advance(g, phase, index):
    if (g["phase"], g["index"]) != (phase, index) or phase == "fine":
        raise ValueError("La regia è già avanzata.")
    if phase == "voto":
        g["phase"] = "risultati"
    elif index + 1 == len(g["questions"]):
        g["phase"] = "fine"
    else:
        g.update(
            index=index + 1,
            phase="voto",
            end=time.time() + g["seconds"] if g["seconds"] else 0,
        )
        g["votes"][str(index + 1)] = {}


def vote(g, index, token, choice):
    if (
        g["phase"] != "voto"
        or index != g["index"]
        or token not in g["players"]
        or choice not in range(3)
        or (g["end"] and time.time() >= g["end"])
    ):
        raise ValueError("Voto non registrato. La domanda è chiusa o è cambiata.")
    votes = g["votes"][str(index)]
    if token in votes:
        raise ValueError("Hai già votato.")
    votes[token] = choice


def scores(g):
    stop = g["index"] + int(g["phase"] in ("risultati", "fine"))
    return {
        t: sum(g["votes"][str(i)].get(t) == g["questions"][i][4] for i in range(stop))
        for t in g["players"]
    }


def ranking(g, teams=False):
    points = scores(g)
    rows = [(p[0], points[t]) for t, p in g["players"].items()]
    if teams:
        rows = []
        for team in TEAMS:
            values = [points[t] for t, p in g["players"].items() if p[1] == team]
            if values:
                rows.append((team, round(sum(values) / len(values), 2)))
    return sorted(rows, key=lambda x: -x[1])
