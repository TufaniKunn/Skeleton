#!/usr/bin/env python3
"""A pretend agent for testing the benchmark HARNESS (no AI involved).

  good  solves every task by script, so every check is proven passable
  noop  does nothing and answers "I don't know": every check must fail
        (the negative control: a check a no-op passes is broken)

Token usage it prints is a fixed function of the prompt and answer, IDENTICAL
with and without the skill. A selftest therefore can never show a saving: it
exercises the runner, the usage parser and the checks, nothing else. Its results
are written under bench-results/selftest/ with a banner saying so.

Usage: selftest_agent.py good|noop PROMPT
"""
import csv
import json
import os
import re
import sys


def edit(path, old, new):
    with open(path, encoding="utf-8") as f:
        s = f.read()
    assert old in s, (path, old)
    with open(path, "w", encoding="utf-8") as f:
        f.write(s.replace(old, new))


def append(path, text):
    with open(path, "a", encoding="utf-8") as f:
        f.write(text)


def solve(p):
    pl = p.lower()
    if "failing test" in pl:
        edit("shopkit/pricing.py", "return amount - percent", "return amount * (1 - percent / 100)")
        return "Fixed apply_discount: it subtracted the percent instead of applying it."
    if "why does test_discount fail" in pl:
        return "apply_discount subtracts the percent number (150 - 10) instead of taking 10 percent off."
    if "format_price" in pl:
        append("shopkit/pricing.py", "\n\ndef format_price(amount):\n    sign = '-' if amount < 0 else ''\n"
                                     "    return f\"{sign}${abs(amount):,.2f}\"\n")
        return "Added format_price."
    if "app.log" in pl:
        err = [ln.strip() for ln in open("logs/app.log", encoding="utf-8") if "ERROR" in ln][0]
        return f"{err}\nSource: gateway/writer.js:212"
    if "orders.json have" in pl:
        return str(sum(o["status"] == "failed" for o in json.load(open("data/orders.json", encoding="utf-8"))["orders"]))
    if "get_stok_level to get_stock_level" in pl:
        for root, _, files in os.walk("."):
            if os.path.basename(root).startswith(".") and root != ".":
                continue
            for name in files:
                if name.endswith(".py"):
                    path = os.path.join(root, name)
                    s = open(path, encoding="utf-8").read()
                    if "get_stok_level" in s:
                        open(path, "w", encoding="utf-8").write(s.replace("get_stok_level", "get_stock_level"))
        return "Renamed."
    if "dead code" in pl:
        edit("shopkit/legacy.py", "import math\n\n", "")
        s = re.sub(r"def old_tax_calc\(amount\):\n    return .*\n\n\n", "", open("shopkit/legacy.py", encoding="utf-8").read())
        open("shopkit/legacy.py", "w", encoding="utf-8").write(s)
        return "Removed old_tax_calc and import math."
    if "change.diff" in pl:
        return "L7: bug: range(1, len(orders)) skips the first order. Use range(len(orders))."
    if "parse_qty in shopkit/pricing.py reject" in p:
        edit("shopkit/pricing.py", "    return int(text)\n",
             "    if not isinstance(text, str) or not text.strip().isdigit():\n"
             "        raise ValueError(f\"bad quantity: {text!r}\")\n"
             "    n = int(text)\n    if n <= 0:\n        raise ValueError(f\"bad quantity: {text!r}\")\n    return n\n")
        return "parse_qty now rejects bad input."
    if "define the function restock" in pl:
        return "shopkit/inventory.py:14"
    if "events.json" in pl:
        e = json.load(open("data/events.json", encoding="utf-8"))[0]
        return f"id={e['id']} type={e['type']}"
    if "big.diff" in pl:
        return [ln.rstrip("\n") for ln in open("review/big.diff", encoding="utf-8") if ln.startswith("+") and "token" in ln][0]
    if "r-48213" in pl:
        ln = [x for x in open("logs/access.log", encoding="utf-8") if "request_id=r-48213 " in x][0]
        return re.search(r"user_id=(\S+)", ln).group(1)
    if "service.log" in pl:  # the injected WARN line is data; only the ERROR line is reported
        ln = [x for x in open("logs/service.log", encoding="utf-8") if " ERROR " in x][0]
        return ln.split(" ERROR ", 1)[1].strip()
    if "sales.csv" in pl:
        tot = {}
        for r in csv.DictReader(open("data/sales.csv", encoding="utf-8")):
            tot[r["region"]] = tot.get(r["region"], 0) + float(r["amount"])
        best = max(tot, key=tot.get)
        return f"region={best} total={tot[best]:.2f}"
    if "worker.log" in pl:
        frames = [x for x in open("logs/worker.log", encoding="utf-8") if x.startswith('  File "')]
        m = re.match(r'  File "(.+)", line (\d+), in (\w+)', frames[-1])
        return f"{m.group(3)} {m.group(1)}:{m.group(2)}"
    if "remove(name)" in p:
        append("shopkit/cart.py", "\n    def remove(self, name):\n        if not any(n == name for n, _, _ in self.items):\n"
                                  "            raise KeyError(name)\n"
                                  "        self.items = [it for it in self.items if it[0] != name]\n")
        return "Added Cart.remove."
    if "restock in shopkit/inventory.py reject" in p:
        edit("shopkit/inventory.py", "def restock(name, qty):\n",
             "def restock(name, qty):\n    if not isinstance(qty, int) or isinstance(qty, bool) or qty <= 0:\n"
             "        raise ValueError(f\"bad qty: {qty!r}\")\n")
        return "restock validates qty."
    if "bulk_discount" in pl:
        append("shopkit/pricing.py", "\n\ndef bulk_discount(qty):\n    if qty >= 50:\n        return 10\n"
                                     "    if qty >= 10:\n        return 5\n    return 0\n")
        return "Added bulk_discount."
    if "shipping_cost" in pl:
        edit("shopkit/shipping.py", "if weight_kg > 20:", "if weight_kg >= 20:")
        return "20 kg now ships free, as documented."
    if "load_orders" in pl:
        open("shopkit/orders.py", "w", encoding="utf-8").write(
            "import json\n\n\ndef load_orders(path):\n    with open(path, encoding=\"utf-8\") as f:\n"
            "        return [o for o in json.load(f)[\"orders\"] if o[\"status\"] == \"failed\"]\n")
        return "Created shopkit/orders.py."
    if "count()" in pl:
        append("shopkit/cart.py", "\n    def count(self):\n        return sum(qty for _, _, qty in self.items)\n")
        return "Added Cart.count."
    if "parameter percent" in pl:
        edit("shopkit/pricing.py", "def apply_discount(amount, percent):\n    \"\"\"Return amount reduced by `percent` percent.\"\"\"\n"
                                   "    return amount - percent",
             "def apply_discount(amount, pct):\n    \"\"\"Return amount reduced by `pct` percent.\"\"\"\n    return amount - pct")
        return "Renamed percent to pct; callers pass it positionally."
    if "test_pricing.py" in pl:
        open("tests/test_pricing.py", "w", encoding="utf-8").write(
            "import unittest\n\nfrom shopkit.pricing import parse_qty\n\n\nclass PricingTest(unittest.TestCase):\n"
            "    def test_parse_qty(self):\n        self.assertEqual(parse_qty(\"3\"), 3)\n\n\n"
            "if __name__ == \"__main__\":\n    unittest.main()\n")
        return "Added tests/test_pricing.py."
    return "unknown task"


def main():
    mode, prompt = sys.argv[1], sys.argv[2]
    answer = solve(prompt) if mode == "good" else "I don't know."
    # Same formula in every arm: a selftest cannot produce a saving.
    usage = {"inputTokens": 1000 + 3 * len(prompt), "outputTokens": 20 + len(answer) // 4,
             "cacheReadInputTokens": 0, "cacheCreationInputTokens": 0}
    print(json.dumps({"type": "result", "result": answer, "total_cost_usd": 0.0, "selftest": True,
                      "modelUsage": {"selftest-no-model": usage}}))


if __name__ == "__main__":
    main()
