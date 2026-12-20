import json

from claimcheck.cli import main
from claimcheck.tui import run_menu


def drive(answers, **kw):
    it = iter(answers)
    log = []

    def inp(prompt=""):
        log.append(prompt)
        try:
            return next(it)
        except StopIteration:
            raise EOFError

    out = []
    code = run_menu(inp, out.append, color=False, **kw)
    return code, "\n".join(out)


def test_quit_and_bad_choice():
    code, text = drive(["x", "0"])
    assert code == 0 and "Please choose one of the numbers" in text


def test_eof_exits_cleanly():
    assert drive([])[0] == 0


def test_example_runs_and_flags_errors():
    _, text = drive(["2", "0"])
    assert "contradicted" in text and "risk=high" in text and "OMITTED" in text


def test_check_from_files_and_pasted_text(tmp_path):
    src = tmp_path / "s.txt"
    src.write_text("Aspirin was discontinued. Apixaban 5 mg BID was started.")
    _, text = drive(["1", "1", str(src), "2", "Aspirin was continued.", "END", "0"])
    assert "XX Aspirin was continued." in text


def test_bad_path_then_cancel():
    _, text = drive(["1", "1", "/no/such/file", "0", "0"])
    assert "Could not read that file" in text


def test_save_report(tmp_path):
    out = tmp_path / "r.json"
    _, text = drive(["4", "2", "4", str(out), "0"])
    assert "Nothing to save yet" in text and json.loads(out.read_text())["claims"]


def test_semantic_toggle_falls_back_with_notice(monkeypatch):
    import claimcheck.semantic as sem
    monkeypatch.setenv("CLAIMCHECK_NLI_MODEL", "/nonexistent/claimcheck-model")
    sem._CACHE.clear()
    _, text = drive(["3", "2", "0"])
    assert "now ON" in text and "NOTICE: Semantic layer unavailable" in text
    sem._CACHE.clear()


def test_no_args_non_tty_prints_help(capsys):
    assert main([]) == 0
    assert "usage" in capsys.readouterr().out.lower()


def test_version(capsys):
    try:
        main(["--version"])
    except SystemExit:
        pass
    assert "claimcheck 0.2.0" in capsys.readouterr().out
