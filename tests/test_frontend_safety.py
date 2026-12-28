"""Frontend safety tests guarding static JavaScript against DOM XSS patterns."""

from pathlib import Path


def test_no_innerhtml_or_eval_in_static_js():
    js_dir = Path(__file__).resolve().parent.parent / "static/js"
    files = sorted(js_dir.glob("*.js"))
    assert len(files) >= 4
    for js_file in files:
        content = js_file.read_text(encoding="utf-8")
        assert ".innerHTML" not in content, f"Unsafe .innerHTML in {js_file.name}"
        assert "eval(" not in content


def test_charts_uses_svg_namespace():
    js = (Path(__file__).resolve().parent.parent / "static/js/charts.js").read_text(encoding="utf-8")
    assert "createElementNS" in js and "replaceChildren" in js
