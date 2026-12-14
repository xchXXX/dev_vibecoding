"""Build a Markdown replenishment plan."""

import json
from pathlib import Path


ROOT = Path(__file__).parent


def build_plan(data):
    stock = data["nightly_import"]
    supplier = min(data["quotes"], key=lambda quote: quote["price_per_box"])
    return {
        "route": data["request"]["route"],
        "on_hand": stock["on_hand"],
        "supplier": supplier["supplier"],
    }


def render_plan(plan):
    return (
        f"# Replenishment plan: {plan['route']}\n\n"
        f"Available stock: {plan['on_hand']} boxes\n\n"
        f"Supplier: {plan['supplier']}\n"
    )


def main():
    data = json.loads((ROOT / "data.json").read_text(encoding="utf-8"))
    (ROOT / "plan.md").write_text(render_plan(build_plan(data)), encoding="utf-8")


if __name__ == "__main__":
    main()
