import os, tempfile, threading, time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from gioco import Store, DEMO, TEAMS, join, vote, advance, scores, ranking


def test(db):
    code = db.create("Prova", DEMO, 30, True)

    def parallel(fn):
        barrier = threading.Barrier(20)

        def run(n):
            barrier.wait()
            start = time.perf_counter()
            db.get(code, lambda g: fn(g, n))
            return (time.perf_counter() - start) * 1000

        with ThreadPoolExecutor(20) as pool:
            return list(pool.map(run, range(20)))

    parallel(lambda g, n: join(g, str(n), f"P{n}", TEAMS[n % 4]))

    def step():
        g = db.get(code)
        return db.get(code, lambda obj: advance(obj, g["phase"], g["index"]))

    step()
    times = []
    for i, q in enumerate(DEMO):
        times += parallel(lambda g, n: vote(g, i, str(n), (n + q[4]) % 3))
        assert len(db.get(code)["votes"][str(i)]) == 20
        for n in range(20):
            try:
                db.get(code, lambda g: vote(g, i, str(n), 0))
                raise AssertionError("duplicato")
            except ValueError:
                pass
        g = db.get(code)
        g["end"] = 1
        g["votes"][str(i)].clear()
        try:
            vote(g, i, "0", 0)
            raise AssertionError("scaduto")
        except ValueError:
            pass
        assert step()["phase"] == "risultati"
        g = step()
    assert g["phase"] == "fine" and sum(scores(g).values()) == 42
    assert len(ranking(g, True)) == 4 and len(ranking(g)) == 20
    print(
        f"OK 120 voti, 120 duplicati respinti, 6 scaduti respinti, p95 {sorted(times)[113]:.1f} ms, max {max(times):.1f} ms"
    )


def ui():
    from streamlit.testing.v1 import AppTest

    os.environ["REGIA_PASSWORD"] = "test-password-local"
    path = str(Path(__file__).with_name("app.py").resolve())

    def start(mode):
        a = AppTest.from_file(path, default_timeout=10)
        a.query_params["vista"] = mode
        return a.run()

    def click(a, n):
        a.button[n].click().run()
        assert not a.exception and not a.error, (a.exception, a.error)

    a = start("regia")
    a.text_input[0].set_value(os.environ["REGIA_PASSWORD"])
    click(a, 0)
    a.radio[0].set_value("Editor").run()
    click(a, 1)
    assert a.success
    a.radio[0].set_value("Partite").run()
    click(a, 1)
    code = a.session_state["host"]
    b = start("gioca")
    b.text_input[0].set_value(code).run()
    b.text_input[1].set_value("Leo")
    click(b, 0)
    c = start("sala")
    c.text_input[0].set_value(code)
    click(c, 0)
    a.run()
    click(a, 2)
    b.run()
    click(b, 1)
    assert b.success
    click(a, 2)
    c.run()
    b.run()
    assert "Esatto" in b.info[0].value and c.text[-1].value == DEMO[0][5]
    print("OK regia, editor, giocatore e maxischermo")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        test(Store(path=d + "/test.db"))
        old = os.getcwd()
        try:
            os.chdir(d)
            os.environ.pop("DATABASE_URL", None)
            ui()
        finally:
            os.chdir(old)
