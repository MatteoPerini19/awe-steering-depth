"""rate_agy.py, with the check of check_agy.py made right after every call. rate_agy.py and check_agy.py are imported and do not change.
If the request archived for an answer differs in anything from the rule, the answer is not used: its files move to judging_gemini/<set>/non_conformi/ and the
same message is sent again. It happens when the network is unstable: Antigravity then leaves out the line that names the model.
A call set aside is not an attempt. The answer is not read before the check. Usage: as rate_agy.py; --sposta <set> sets aside the results already kept that fail."""
import importlib.util, json, shutil, sys, time
from pathlib import Path
sys.dont_write_bytecode = True; H = Path(__file__).resolve().parents[1]
def load(n): s = importlib.util.spec_from_file_location(n, H / "codice" / f"{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
C = load("check_agy"); A = C.agy; cli = A.cli; CALL = A.call_agy; REPEATS = 8


def aside(rawbase: Path, why) -> None:
    """Move every file of the call, except its message, to non_conformi/<instrument>/<rater>/A/<tag>/<n>/."""
    rel = rawbase.relative_to(cli.OUT).parts; base = cli.OUT / rel[0] / "non_conformi" / Path(*rel[2:]); n = 1 + len(list(base.glob("[0-9]*"))); d = base / str(n); d.mkdir(parents=True)
    for f in rawbase.parent.glob(rawbase.name + ".try*"): shutil.move(str(f), d / f.name)
    (d / "motivo.json").write_text(json.dumps({"when": time.strftime("%Y-%m-%d %H:%M:%S"), "why": why}, ensure_ascii=False), encoding="utf-8")


def call_checked(R, prompt, rawbase):
    rater = next(k for k, v in A.RATERS.items() if v is R or v["model"] == R["model"]); rawbase = Path(rawbase); errs = None
    for i in range(REPEATS):
        text, meta, err = CALL(R, prompt, rawbase)
        if err: return text, meta, err
        b = f"{rawbase}.try{meta['tries']}"; errs = C.check(json.loads(Path(f"{b}.request.json").read_text(encoding="utf-8")), A.read_stream(Path(f"{b}.stdout.jsonl").read_text(encoding="utf-8")), prompt, rater)
        if not errs: return text, meta, None
        cli.log(f"{rater} {rawbase.name}: request set aside, sent again: {errs}"); aside(rawbase, errs); time.sleep(min(60, 10 * (i + 1)))
    return "", meta, f"call error: {REPEATS} requests set aside: {errs}"


def sposta(set_):
    """Checks the archived request of every kept answer again: those that fail are set aside, with the answer."""
    for f in sorted((cli.OUT / set_ / "results").glob("*/*/A/*.json")):
        inst, rater = f.parts[-4], f.parts[-3]; c = json.loads(f.read_text(encoding="utf-8"))["_call"]; raw = cli.OUT / set_ / "raw" / inst / rater / "A" / c["raw_tag"]
        t = max(raw.parent.glob(raw.name + ".try*.request.json"), key=lambda p: int(p.name.split(".try")[1].split(".")[0])); b = str(t).removesuffix(".request.json")
        errs = C.check(json.loads(t.read_text(encoding="utf-8")), A.read_stream(Path(f"{b}.stdout.jsonl").read_text(encoding="utf-8")), C.base.message_for(set_, "A", f.stem, inst), rater)
        if errs: aside(raw, errs); d = max((cli.OUT / set_ / "non_conformi" / inst / rater / "A" / raw.name).glob("[0-9]*"), key=lambda p: int(p.name)); shutil.move(str(f), d / "risultato.json"); print("set aside", inst, rater, f.stem, errs)


cli.call_claude = call_checked
if __name__ == "__main__":
    if sys.argv[1:2] == ["--sposta"]: sposta(sys.argv[2])
    else: A.main()
