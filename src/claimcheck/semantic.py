"""Optional semantic layer: an NLI cross-encoder (ONNX Runtime, CPU) behind the existing Issue interface.

Install with `pip install -e ".[semantic]"`. Everything is imported lazily; if the dependencies or the model are not
available, `get_verifier()` returns None plus a reason and the pipeline falls back to rules only.

Environment variables:
  CLAIMCHECK_NLI_MODEL      Hugging Face repo id, or a local directory (default cross-encoder/nli-deberta-v3-xsmall)
  CLAIMCHECK_NLI_ONNX       ONNX file inside the model repo/dir (default onnx/model.onnx)
  CLAIMCHECK_NLI_CONTRA     min contradiction probability to emit a SEMANTIC contradicted issue (default 0.99)
  CLAIMCHECK_NLI_NEUTRAL    min neutral probability to emit a SEMANTIC unsupported issue (default 0.999; neutral is noisy, see README)
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from .verify import Issue

DEFAULT_MODEL = "cross-encoder/nli-deberta-v3-xsmall"
DEFAULT_ONNX = "onnx/model.onnx"


def _f(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return default


@dataclass
class NLIResult:
    label: str          # entailment | contradiction | neutral
    score: float        # probability of that label
    probs: dict[str, float]


class NLIVerifier:
    def __init__(self, model: str, onnx_file: str):
        import json
        import numpy as np  # noqa: F401
        import onnxruntime as ort
        from tokenizers import Tokenizer

        if Path(model).is_dir():
            root = Path(model)
            get = lambda f: str(root / f)
        else:
            from huggingface_hub import hf_hub_download
            get = lambda f: hf_hub_download(model, f)
        self.model_name = model
        cfg = json.load(open(get("config.json")))
        self.labels = [cfg["id2label"][str(i)].lower() for i in range(len(cfg["id2label"]))]
        for need in ("entailment", "contradiction", "neutral"):
            if need not in self.labels:
                raise ValueError(f"model labels {self.labels} lack '{need}'; not an NLI model")
        self.tok = Tokenizer.from_file(get("tokenizer.json"))
        so = ort.SessionOptions()
        so.log_severity_level = 3
        self.sess = ort.InferenceSession(get(onnx_file), so, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.sess.get_inputs()}

    def predict(self, premise: str, hypothesis: str) -> NLIResult:
        import numpy as np
        # clip by characters (about 400 tokens in total) so the 512-token model limit is never exceeded
        enc = self.tok.encode(premise[:1200], hypothesis[:500])
        feed = {"input_ids": np.array([enc.ids], dtype=np.int64),
                "attention_mask": np.array([enc.attention_mask], dtype=np.int64)}
        if "token_type_ids" in self.inputs:
            feed["token_type_ids"] = np.array([enc.type_ids], dtype=np.int64)
        logits = self.sess.run(None, feed)[0][0].astype("float64")
        e = np.exp(logits - logits.max())
        p = e / e.sum()
        probs = {lab: float(p[i]) for i, lab in enumerate(self.labels)}
        best = max(probs, key=probs.get)
        return NLIResult(best, probs[best], probs)

    def judge(self, claim: str, evidence: list[str]) -> NLIResult | None:
        """Score the claim against each evidence sentence and against all of them joined.

        Entailment by any premise wins (the claim is supported somewhere). Otherwise report the strongest
        contradiction or neutral. Returns None without evidence."""
        if not evidence:
            return None
        premises = list(evidence)
        if len(evidence) > 1:
            premises.append(" ".join(evidence))
        results = [self.predict(p, claim) for p in premises]
        ent = max(results, key=lambda r: r.probs["entailment"])
        if ent.probs["entailment"] >= 0.5:
            return NLIResult("entailment", ent.probs["entailment"], ent.probs)
        con = max(results, key=lambda r: r.probs["contradiction"])
        if con.probs["contradiction"] >= max(r.probs["neutral"] for r in results):
            return NLIResult("contradiction", con.probs["contradiction"], con.probs)
        best_neu = max(results, key=lambda r: r.probs["neutral"])
        return NLIResult("neutral", best_neu.probs["neutral"], best_neu.probs)


_CACHE: dict[str, object] = {}


def get_verifier() -> tuple[NLIVerifier | None, str | None]:
    """Return (verifier, None) or (None, reason). Loaded once per (model, file); failures are cached too."""
    model = os.environ.get("CLAIMCHECK_NLI_MODEL", DEFAULT_MODEL)
    onnx_file = os.environ.get("CLAIMCHECK_NLI_ONNX", DEFAULT_ONNX)
    key = f"{model}|{onnx_file}"
    if key not in _CACHE:
        try:
            _CACHE[key] = NLIVerifier(model, onnx_file)
        except ImportError as e:
            _CACHE[key] = f"semantic dependencies not installed ({e.name or e}); install with pip install -e \".[semantic]\""
        except Exception as e:  # missing model, offline, bad files
            _CACHE[key] = f"semantic model '{model}' could not be loaded ({type(e).__name__}: {str(e)[:120]})"
    v = _CACHE[key]
    return (v, None) if isinstance(v, NLIVerifier) else (None, str(v))


def semantic_issue(res: NLIResult | None) -> Issue | None:
    """Map an NLI result to a SEMANTIC Issue, or None (entailment, or below threshold)."""
    if res is None:
        return None
    if res.label == "contradiction" and res.score >= _f("CLAIMCHECK_NLI_CONTRA", 0.99):
        return Issue("SEMANTIC", "contradicted", "major",
                     f"Semantic check: the source evidence contradicts this claim (p={res.score:.2f}).")
    if res.label == "neutral" and res.score >= _f("CLAIMCHECK_NLI_NEUTRAL", 0.999):
        return Issue("SEMANTIC", "unsupported", "minor",
                     f"Semantic check: the source evidence does not support this claim (p={res.score:.2f}).")
    return None
