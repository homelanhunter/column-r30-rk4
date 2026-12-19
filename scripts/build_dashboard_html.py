from __future__ import annotations

import json as _cfg_json
from pathlib import Path as _CfgPath
_CFG_PATH = _CfgPath(__file__).resolve().parent.parent / "optics_config.json"
_CFG = _cfg_json.loads(_CFG_PATH.read_text(encoding="utf-8-sig")) if _CFG_PATH.exists() else {}
_AI_CFG = _CFG.get("local_ai", {})

import json
import pathlib
import urllib.request
from typing import Any, Dict

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
TEMPLATE_HTML = ROOT / "eo4_spot_check_dashboard.html"
OUT_HTML = RESULTS / "eo4_spot_check_dashboard_latest.html"

OLLAMA_URL = _AI_CFG.get("ollama_url", "http://localhost:11434/api/generate")
OLLAMA_MODEL = _AI_CFG.get("model", "qwen3-coder:30b-a3b")


def load_json_safe(path: pathlib.Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def ask_local_ai_summary(payload: Dict[str, Any]) -> str:
    prompt = (
        "你是電子光學工程師。請根據以下 JSON 模擬結果，用繁體中文寫 2 到 3 句簡短的工程判讀："
        "指出 5000V 與 2500V 的 aborted_rays 是否為 0、z* 與 rms_rho* 是否收斂，"
        "以及 base_ez_true 與 cand_ez_true 是否有差異。不要捏造沒有的數字。\n\n"
        f"{json.dumps(payload, ensure_ascii=False, indent=2)}"
    )
    req_data = json.dumps({
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
    }).encode("utf-8")

    req = urllib.request.Request(
        OLLAMA_URL,
        data=req_data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=int(_AI_CFG.get("timeout_sec", 180))) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return data.get("response", "").strip()
    except Exception as exc:
        return f"（未連線至本地 Ollama：{exc}；請先確認 Ollama 服務已啟動）"


def main() -> None:
    spot = load_json_safe(RESULTS / "spot_focus_eval.json")
    ez_eval = load_json_safe(RESULTS / "ez_coupling_eval.json")
    rk4_repro = load_json_safe(RESULTS / "rk4_bz_baseline_repro.json")

    if not TEMPLATE_HTML.exists():
        raise FileNotFoundError(f"找不到模板檔案：{TEMPLATE_HTML}")

    summary_input = {
        "spot_focus_cases": spot.get("cases", {}),
        "ez_audit": spot.get("audit", ez_eval.get("audit", {})),
    }
    ai_note = ask_local_ai_summary(summary_input)

    html = TEMPLATE_HTML.read_text(encoding="utf-8")
    data_script = (
        "<script>\n"
        f"window.__PROJECT_SPOT_FOCUS__ = {json.dumps(spot, ensure_ascii=False)};\n"
        f"window.__PROJECT_EZ_EVAL__ = {json.dumps(ez_eval, ensure_ascii=False)};\n"
        f"window.__PROJECT_RK4_REPRO__ = {json.dumps(rk4_repro, ensure_ascii=False)};\n"
        f"window.__LOCAL_AI_NOTE__ = {json.dumps(ai_note, ensure_ascii=False)};\n"
        "</script>\n"
    )

    if "</body>" in html:
        html = html.replace("</body>", f"{data_script}</body>", 1)
    else:
        html += data_script

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    print("LOCAL_AI_NOTE:", ai_note)
    print("GENERATED:", OUT_HTML)


if __name__ == "__main__":
    main()
