# Product recommendations from association rules (mlxtend CSV export)
# Each rule says: if the cart has ALL "antecedents", suggest the "consequents"

import ast
import csv
import os
from pydantic import BaseModel
from decimal import Decimal


class Recommendation(BaseModel):
    id: int
    name: str
    price: Decimal
    confidence: float   # chance the customer also buys it, e.g. 0.6 = 60%
    lift: float         # how much more likely than usual, e.g. 5.1 = 5x


def parse_frozenset(text):
    # "frozenset({'Milk', 'Bread'})"  ->  {"milk", "bread"}
    text = text.strip()
    if text.startswith("frozenset(") and text.endswith(")"):
        text = text[len("frozenset("):-1]
    if text == "":
        return set()
    return {name.strip().lower() for name in ast.literal_eval(text)}


def load_rules(path):
    # read the CSV once; returns a list of rules
    if not os.path.exists(path):
        print(f"WARNING: {path} not found, recommendations are turned off")
        return []

    rules = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            rules.append({
                "antecedents": parse_frozenset(row["antecedents"]),
                "consequents": parse_frozenset(row["consequents"]),
                "confidence": float(row["confidence"]),
                "lift": float(row["lift"]),
            })
    print(f"Loaded {len(rules)} association rules from {path}")
    return rules


def recommend(rules, cart_names):
    # cart_names: set of lowercase product names in the cart
    # returns {product name: (confidence, lift)}, keeping the best rule per product
    best = {}
    for rule in rules:
        # the rule applies only if every antecedent is in the cart
        if not rule["antecedents"] or not rule["antecedents"] <= cart_names:
            continue
        for name in rule["consequents"]:
            if name in cart_names:
                continue   # already in the cart
            score = (rule["confidence"], rule["lift"])
            if name not in best or score > best[name]:
                best[name] = score
    return best

