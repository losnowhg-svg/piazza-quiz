import os, secrets, time, math, re, hmac
from html import escape as esc
import streamlit as st
from gioco import Store, TEAMS, join, advance, vote, scores, ranking

st.set_page_config(page_title="Piazza Quiz", page_icon="✳️", layout="wide")
s = st.session_state
mode = st.query_params.get("vista", "gioca")
big = mode == "sala"
st.html("""<style>
.block-container{max-width:860px;padding:3rem 1rem}
header[data-testid=stHeader]{background:transparent}
.stButton button,.stFormSubmitButton button{min-height:3.2rem;border-radius:16px}
.stButton button p,.stFormSubmitButton button p{font-size:1.07rem;font-weight:650}
.hero{background:#251852;color:white;border-radius:24px;padding:1.4rem 1.65rem;position:relative;overflow:hidden}
.hero:after{content:"✳";position:absolute;color:#ffb753;right:-.04em;top:-.32em;font:11rem Arial;transform:rotate(12deg)}
.hero b{color:#bbf6d5;font:800 .85rem Arial;letter-spacing:.14em}
.hero div{font:bold clamp(1.75rem,4vw,3rem)/1.1 Arial;letter-spacing:-.04em;margin-top:.4rem;width:78%;overflow-wrap:anywhere}
.row{background:white;border:1px solid #e6e1f4;border-radius:16px;padding:.8rem 1rem;margin:.5rem 0;font-weight:650;overflow-wrap:anywhere}
.row i{display:inline-block;background:#ede8ff;padding:.25rem .7rem;border-radius:10px;font-style:normal;margin-right:1rem}
.hit{background:#c9f8dd;border-color:#24a06b}
.bar{height:9px;background:#6948dd;border-radius:7px;margin-top:.5rem;animation:grow .55s ease-out;transform-origin:left}
@keyframes grow{from{transform:scaleX(0)}}
.right{float:right;padding-left:.5rem}
</style>""")
if big:
    st.html(
        "<style>.block-container{max-width:1300px}.row{font-size:clamp(20px,2.1vw,36px)}</style>"
    )


def banner(label, title):
    st.html(
        f'<div class="hero"><b>PIAZZA QUIZ &nbsp; / &nbsp; {esc(label)}</b><div>{esc(title)}</div></div>'
    )


def config(key):
    try:
        return os.getenv(key) or st.secrets.get(key, "")
    except FileNotFoundError:
        return ""


@st.cache_resource
def database():
    return Store(config("DATABASE_URL"))


db = database()
password = config("REGIA_PASSWORD")


def button(label, key, primary=False, **kw):
    return st.button(
        label,
        key=key,
        type="primary" if primary else "secondary",
        width="stretch",
        **kw,
    )


def code_ok(code):
    return bool(re.fullmatch("[0-9]{4}", code))


def go(view, code=""):
    st.query_params.from_dict({"vista": view, "codice": code})
    st.rerun()


def room(code):
    if not code_ok(code):
        raise ValueError("Inserisci le quattro cifre della partita.")
    return db.get(code)


def editor(catalog):
    names = ["＋ Nuovo quiz"] + list(catalog)
    selected = st.selectbox("Quiz da modificare", names, index=1)
    cols = ["Domanda", "A", "B", "C", "Esatta", "Spiegazione"]
    rows = [
        dict(zip(cols, [*q[:4], "ABC"[q[4]], q[5]])) for q in catalog.get(selected, [])
    ]
    with st.form("edit" + selected):
        title = st.text_input(
            "Titolo", selected if selected in catalog else "", max_chars=70
        )
        st.caption(
            "Aggiungi righe con + e scegli la lettera esatta. Cambia titolo per salvare una copia."
        )
        import pandas as pd

        data = st.data_editor(
            pd.DataFrame(rows, columns=cols).astype("string"),
            num_rows="dynamic",
            hide_index=True,
            width="stretch",
            column_config={
                "Esatta": st.column_config.SelectboxColumn(options=list("ABC")),
                "Domanda": st.column_config.TextColumn(width="large"),
            },
        )
        if st.form_submit_button("Salva quiz", type="primary"):
            title = title.strip()
            if not title or title == names[0] or data.empty:
                raise ValueError("Inserisci titolo e almeno una domanda.")
            questions = []
            for n, row in enumerate(data.fillna("").values.tolist(), 1):
                q, a, b, c, k, note = [str(x).strip() for x in row]
                if not all([q, a, b, c]) or k not in list("ABC") or len({a, b, c}) < 3:
                    raise ValueError(f"Riga {n} incompleta o con risposte identiche.")
                questions.append([q, a, b, c, "ABC".index(k), note])

            def save(cat):
                if title != selected and title in cat:
                    raise ValueError("Questo titolo esiste già.")
                cat[title] = questions

            db.get("catalogo", save)
            st.success("Quiz salvato. Apri Partite per giocare.")


def admin():
    if not password or len(password) < 12:
        st.warning(
            "Configura REGIA_PASSWORD con almeno 12 caratteri. Consulta la guida."
        )
        return
    if not s.get("admin"):
        banner("REGIA", "Area organizzatori")
        with st.form("login", clear_on_submit=True):
            entered = st.text_input("Password", type="password")
            if st.form_submit_button("Accedi", type="primary"):
                if hmac.compare_digest(entered.encode(), password.encode()):
                    s.admin = True
                    st.rerun()
                time.sleep(1)
                st.error("Password errata.")
        if button("Torna al gioco", "home"):
            go("gioca")
        return
    if button("Esci dalla regia", "logout"):
        s.clear()
        go("gioca")
    if s.get("host"):
        if button("Tutte le partite", "back"):
            del s.host
            st.rerun()
        live(s.host, "regia")
        return
    banner("REGIA", "Organizza la serata")
    if not db.pool:
        st.caption(
            "Archivio locale SQLite · Su Streamlit Cloud configura Supabase per conservare i dati."
        )
    catalog = db.get("catalogo")
    if st.radio("Area", ["Partite", "Editor"], horizontal=True) == "Editor":
        editor(catalog)
        return
    title = st.selectbox("Scegli il quiz", list(catalog))
    seconds = st.select_slider(
        "Secondi per domanda · 0 per chiusura manuale",
        [0, 10, 15, 20, 30, 45, 60, 90, 120],
        value=30,
    )
    teams = st.toggle("Gioco a squadre")
    if button(f"Crea partita · {len(catalog[title])} domande", "create", True):
        s.host = db.create(title, catalog[title], seconds, teams)
        st.rerun()
    code = st.text_input(
        "Riprendi una partita o rivedi i risultati con il codice", max_chars=4
    )
    if button("Apri partita", "resume"):
        room(code)
        s.host = code
        st.rerun()


def board(g, teams):
    st.subheader("Squadre · media punti" if teams else "Classifica individuale")
    lines = ""
    last = None
    for i, (name, points) in enumerate(ranking(g, teams), 1):
        if points != last:
            rank = i
        last = points
        lines += f'<div class="row {"hit" if rank==1 else ""}"><span class="right">{points} pt</span><i>{rank}°</i>{esc(name)}</div>'
    if lines:
        st.html(lines)


@st.fragment(run_every=1.5)
def live(code, role):
    try:
        display(code, role)
    except ValueError as e:
        st.warning(str(e))


def display(code, role):
    g = room(code)
    phase, idx = g["phase"], g["index"]
    host = role == "regia"
    token = s.get("token") if role == "gioca" else None
    players = g["players"]
    votes = g["votes"].get(str(idx), {})
    if host:
        st.markdown(
            f"**Codice {code}** · [Apri maxischermo](?vista=sala&codice={code}) · [Link giocatori](?vista=gioca&codice={code})"
        )
        st.caption(f"{len(players)} iscritti · {len(votes)} risposte ricevute")
        if phase != "fine":
            label = {
                "attesa": "Inizia il quiz",
                "voto": "Chiudi e svela",
                "risultati": (
                    "Prossima domanda"
                    if idx + 1 < len(g["questions"])
                    else "Mostra classifica finale"
                ),
            }[phase]
            if button(label, f"step{code}{phase}{idx}", True, disabled=not players):
                db.get(code, lambda obj: advance(obj, phase, idx))
                st.rerun()
    if token in players:
        name, team = players[token]
        st.text(f"{name}   {team}   ·   {scores(g)[token]} pt")
    if phase == "attesa":
        banner("CODICE PARTITA", code)
        st.text(g["title"])
        st.write(f"{len(players)} iscritti · In attesa del via")
        st.text("   •   ".join(p[0] for p in players.values()))
        return
    if phase == "fine":
        banner("FINALE", "Classifica finale")
        if g["teams"]:
            board(g, True)
        if not big or not g["teams"]:
            board(g, False)
        return
    q = g["questions"][idx]
    reveal = phase == "risultati"
    left = max(0, math.ceil(g["end"] - time.time())) if g["end"] else None
    tag = "SOLUZIONE" if reveal else ("VOTO APERTO" if left is None else f"{left} s")
    banner(f"{idx+1} DI {len(g['questions'])}   ·   {tag}", q[0])
    if not reveal and left is not None:
        st.progress(left / g["seconds"])
    if token and not reveal and token not in votes and left != 0:
        for i, answer in enumerate(q[1:4]):
            if button(f"{'ABC'[i]}   ·   {esc_md(answer)}", f"vote{code}{idx}{i}"):
                db.get(code, lambda obj: vote(obj, idx, token, i))
                st.rerun()
        return
    lines = ""
    for i, answer in enumerate(q[1:4]):
        hit = reveal and i == q[4]
        pct = round(100 * list(votes.values()).count(i) / max(1, len(votes)))
        bar = f'<div class="bar" style="width:{pct}%"></div>' if reveal else ""
        value = f"{pct}%" if reveal else ""
        lines += f'<div class="row {"hit" if hit else ""}"><span class="right">{value}</span><i>{"ABC"[i]}</i>{"✓ " if hit else ""}{esc(answer)}{bar}</div>'
    st.html(lines)
    if reveal:
        if token:
            st.info(
                "Esatto! +1 punto"
                if votes.get(token) == q[4]
                else "Nessun punto in questo turno."
            )
        if q[5]:
            st.text(q[5])
    elif token in votes:
        st.success("Voto registrato · " + "ABC"[votes[token]])
    elif left == 0:
        st.info("Tempo scaduto. In attesa della soluzione.")


def esc_md(value):
    return re.sub(r"([\\*_$~\[\]<>\x60])", r"\\\1", value)


def main():
    if mode == "regia":
        admin()
        return
    if big and code_ok(st.query_params.get("codice", "")):
        live(st.query_params.codice, "sala")
        return
    if s.get("player") and not big:
        live(s.player, "gioca")
        st.caption(f"Codice personale per rientrare · {s.token} · Conservalo per te.")
        if button("Lascia la partita", "leave"):
            s.clear()
            go("gioca")
        return
    banner("MAXISCHERMO" if big else "GIOCA INSIEME", "Entra in partita")
    code = st.text_input(
        "Codice partita",
        st.query_params.get("codice", "")[:4],
        max_chars=4,
        placeholder="4 cifre",
    )
    if code_ok(code) and not big:
        g = room(code)
        st.text(g["title"])
        with st.form("join"):
            name = st.text_input("Soprannome", max_chars=20)
            team = st.selectbox("Squadra", TEAMS) if g["teams"] else ""
            if st.form_submit_button("Entra", type="primary", width="stretch"):
                token = secrets.token_hex(5)
                db.get(code, lambda obj: join(obj, token, name, team))
                s.player, s.token = code, token
                st.rerun()
        with st.expander("Hai chiuso la pagina? Rientra"):
            recovery = st.text_input("Codice personale", type="password", max_chars=10)
            if button("Recupera punteggio", "recover"):
                if recovery.lower() not in g["players"]:
                    raise ValueError("Codice personale errato.")
                s.player, s.token = code, recovery.lower()
                st.rerun()
    elif button("Continua", "check", True):
        room(code)
        if big:
            go("sala", code)
    if button("Gioca" if big else "Maxischermo", "switch"):
        go("gioca" if big else "sala")
    if button("Regia ed editor", "admin"):
        go("regia")


try:
    main()
except ValueError as e:
    st.error(str(e))
    if button("Torna indietro", "retry"):
        go(mode)
