#!/usr/bin/env python3
"""Validate model-authored information→object mappings; never infer semantic truth.

python render_plan.py --outline outline.md --style style.md --source-units
python render_plan.py --outline outline.md --style style.md --plan render-plan.json
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from content_contract import normalize, outline_items
from visual_contract import visual_plan_issues, visual_review_issues


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def source_units(outline):
    return {page: {"P%d.S%d" % (page, i): text for i, text in enumerate(items, 1)}
            for page, items in outline_items(outline).items()}


def numbers(text):
    return re.findall(r"(?<![\d.])-?\d+(?:\.\d+)?(?:%|％)?", text)


def load_plan(path, outline, style):
    """Return planned ordered page text and issues. Mapping is traceability only."""
    plan = json.loads(Path(path).read_text(encoding="utf-8"))
    issues = []
    for key, source in (("outline_sha256", outline), ("style_sha256", style)):
        if plan.get(key) != digest(source):
            issues.append(key + " 不匹配；源文稿或风格已更改，请更新映射")
    if plan.get("mode") not in ("visual", "balanced", "verbatim"):
        issues.append("mode 必须为 visual / balanced / verbatim，与确认的风格一致")
    units = source_units(outline)
    if not units or any(not items for items in units.values()):
        issues.append("文稿为空或包含没有信息的页面")
    pages = plan.get("pages", [])
    if not isinstance(pages, list):
        raise ValueError("pages must be a list")
    if any(type(p.get("page")) is not int or p["page"] < 1 for p in pages):
        raise ValueError("page must be a positive integer")
    if [p.get("page") for p in pages] != list(units):
        issues.append("映射页码或顺序与文稿不一致")
    expected = {}
    for page in pages:
        num = page.get("page")
        available = units.get(num, {})
        seen, object_ids, texts = set(), set(), []
        objects = page.get("objects", [])
        if not isinstance(objects, list) or not objects:
            issues.append("P%s 没有对象映射" % num)
            continue
        for obj in objects:
            oid = obj.get("id")
            if not isinstance(oid, str) or not oid or oid in object_ids:
                issues.append("P%s 对象 ID 缺失或重复" % num)
            object_ids.add(str(oid))
            if obj.get("kind") not in ("text", "diagram", "table", "chart", "image"):
                issues.append("P%s/%s 对象类型无效" % (num, oid))
            refs = obj.get("source_ids", [])
            visible = obj.get("visible_text", [])
            if not isinstance(visible, list) or any(not isinstance(t, str) for t in visible):
                raise ValueError("visible_text must be a list of strings")
            if not isinstance(refs, list) or any(not isinstance(r, str) for r in refs):
                raise ValueError("source_ids must be a list of IDs")
            if not refs or not set(refs) <= set(available):
                issues.append("P%s/%s 缺少依据或引用未知信息单元" % (num, oid))
            seen.update(refs)
            meaning = obj.get("meaning", "")
            if not isinstance(meaning, str) or not meaning.strip():
                issues.append("P%s/%s 缺少对象如何表达原信息的说明" % (num, oid))
                meaning = ""
            # Numeric identity is mechanically checkable, but accuracy of a chart's
            # geometry/qualifiers/causality still requires actual rendered review.
            source_text = " ".join(available.get(r, "") for r in refs)
            if set(numbers(" ".join(visible))) - set(numbers(source_text)):
                issues.append("P%s/%s 上屏数字在关联原信息中不存在" % (num, oid))
            texts.extend(visible)
        missing = set(available) - seen
        if missing:
            issues.append("P%s 信息未映射：%s" % (num, ", ".join(sorted(missing))))
        for sid, text in available.items():
            mapped = [o for o in objects if sid in o.get("source_ids", [])]
            encoded = " ".join(" ".join(o.get("visible_text", [])) + " " + o.get("meaning", "")
                               for o in mapped)
            if set(numbers(text)) - set(numbers(encoded)):
                issues.append("%s 数值未保留在上屏文字或图形编码说明中" % sid)
        expected[num] = [normalize(t) for t in texts if normalize(t)]
        if plan.get("mode") == "verbatim" and normalize("".join(expected[num])) != normalize("".join(available.values())):
            issues.append("P%s 逐字模式的上屏文字与文稿不同" % num)
    protected = plan.get("verbatim_phrases", [])
    if not isinstance(protected, list) or any(not isinstance(t, str) for t in protected):
        raise ValueError("verbatim_phrases must be strings")
    original = normalize("".join(t for p in units.values() for t in p.values()))
    visible = normalize("".join(t for p in expected.values() for t in p))
    for phrase in protected:
        if not normalize(phrase) or normalize(phrase) not in original or normalize(phrase) not in visible:
            issues.append("要求逐字保留的文案未正确呈现：" + phrase)
    issues.extend(visual_plan_issues(plan, units))
    return expected, issues


def check_review(path, plan, pptx, outline):
    """Validate recorded model review freshness, NOT whether its judgment is true."""
    if not path:
        return ["缺少实际 PPTX 逐页信息与表达复核记录（--review）；映射覆盖不是语义验收"]
    review_path = Path(path)
    review = json.loads(review_path.read_text(encoding="utf-8"))
    issues = []
    for key, file in (("plan_sha256", plan), ("pptx_sha256", pptx)):
        if review.get(key) != digest(file):
            issues.append("复核记录已过期：" + key)
    units = source_units(outline)
    rows = review.get("pages", [])
    if [r.get("page") for r in rows] != list(units):
        issues.append("复核记录没有按顺序覆盖全部页面")
    for row in rows:
        num = row.get("page")
        if set(row.get("checked_source_ids", [])) != set(units.get(num, {})):
            issues.append("P%s 复核未覆盖全部信息单元" % num)
        if row.get("information_preserved") is not True or row.get("expression_matches_style") is not True:
            issues.append("P%s 信息或表达复核未通过" % num)
        if not str(row.get("notes", "")).strip():
            issues.append("P%s 缺少实际图形、数据及限定条件的复核说明" % num)
        image = review_path.parent / row.get("render", "")
        if not image.is_file() or digest(image) != row.get("render_sha256"):
            issues.append("P%s 缺少匹配的实际 PPTX 渲染图" % num)
        elif not image.read_bytes().startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
            issues.append("P%s 渲染文件不是 PNG/JPEG" % num)
    issues.extend(visual_review_issues(json.loads(Path(plan).read_text(encoding="utf-8")), rows))
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--outline", required=True)
    ap.add_argument("--style", required=True)
    ap.add_argument("--plan")
    ap.add_argument("--source-units", action="store_true")
    args = ap.parse_args()
    try:
        if args.source_units:
            print(json.dumps({"outline_sha256": digest(args.outline), "style_sha256": digest(args.style),
                              "source_units": source_units(args.outline)}, ensure_ascii=False, indent=2))
        if args.plan:
            _, issues = load_plan(args.plan, args.outline, args.style)
            for issue in issues:
                print("ERROR:", issue)
            print("Mapping check only; semantic fidelity requires actual PPTX visual review.")
            return 2 if issues else 0
        return 0
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print("ERROR:", exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
