#!/usr/bin/env python3
"""
Balanced audit of GPT-3.5 Turbo event code specificity.

This script samples 50 records from each rule-based theme and evaluates whether the
pre-existing GPT event code maps to the same analytical theme, to another analytical
theme, or remains generic.
"""

from pathlib import Path
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
PROCESSED = OUT / "processed_records_with_theme_labels.csv"
OUT.mkdir(exist_ok=True)

THEMES = [
    "Vulnerabilities and exploits",
    "Malware and botnets",
    "AI security",
    "Nation state and APT",
    "Phishing and social engineering",
    "Cloud and identity",
    "Data breach or leak",
    "Ransomware",
    "Critical infrastructure",
    "Supply chain compromise",
    "Cryptocurrency and Web3"
]

def map_gpt_event(code):
    c = str(code or "").lower().strip()
    labels = set()

    if any(x in c for x in ["nation state hacking", "international espionage", "espionage", "nation state"]):
        labels.add("Nation state and APT")
    if any(x in c for x in ["artificial intelligence", "machine learning", " ai ", "ai advancement", "ai impersonation", "using ai"]):
        labels.add("AI security")
    if any(x in c for x in ["data dump", "leak/hack", "government data dump", "data breach"]):
        labels.add("Data breach or leak")
    if "ransomware" in c:
        labels.add("Ransomware")
    if any(x in c for x in ["cryptocurrency", "blockchain", "web3"]):
        labels.add("Cryptocurrency and Web3")
    if any(x in c for x in ["impersonation", "fraud", "fake call", "duping", "cyber fraud", "phishing"]):
        labels.add("Phishing and social engineering")
    if any(x in c for x in ["critical tech vulnerabilities", "vulnerabilit", "exploit"]):
        labels.add("Vulnerabilities and exploits")
    if any(x in c for x in ["malware", "botnet", "trojan"]):
        labels.add("Malware and botnets")
    if any(x in c for x in ["critical infrastructure", "power grid", "healthcare", "utility"]):
        labels.add("Critical infrastructure")
    if any(x in c for x in ["supply chain", "vendor", "third party"]):
        labels.add("Supply chain compromise")
    if any(x in c for x in ["cloud", "identity", "credential"]):
        labels.add("Cloud and identity")

    generic_patterns = [
        "cybersecurity news", "cybersecurity news/threat", "cyber attack", "cyber threat",
        "cybersecurity", "internet regulation", "information"
    ]
    is_generic = any(p in c for p in generic_patterns) and not labels
    return labels, is_generic

def main():
    df = pd.read_csv(PROCESSED)
    if "Event Code" not in df.columns:
        raise ValueError("Column 'Event Code' not found in processed file.")

    rng_seed = 42
    samples = []
    summary = []

    for theme in THEMES:
        subset = df[df[theme] == 1].copy()
        n = min(50, len(subset))
        sample = subset.sample(n=n, random_state=rng_seed).copy()
        sample["validation_theme"] = theme

        direct = 0
        mappable = 0
        generic = 0
        mapped_labels_all = []

        for _, row in sample.iterrows():
            labels, is_generic = map_gpt_event(row.get("Event Code", ""))
            mapped_labels_all.append("; ".join(sorted(labels)))
            if labels:
                mappable += 1
            if theme in labels:
                direct += 1
            if is_generic or not labels:
                generic += 1

        sample["mapped_gpt_themes"] = mapped_labels_all
        samples.append(sample)

        summary.append({
            "Rule-based validation theme": theme,
            "Sample n": n,
            "Direct agreement n": direct,
            "Direct agreement percent": direct / n * 100 if n else 0,
            "GPT mappable n": mappable,
            "GPT mappable percent": mappable / n * 100 if n else 0,
            "Generic GPT code n": generic,
            "Generic GPT code percent": generic / n * 100 if n else 0,
        })

    audit_sample = pd.concat(samples, ignore_index=True)
    summary_df = pd.DataFrame(summary)

    audit_sample.to_csv(OUT / "balanced_validation_sample_550.csv", index=False)
    summary_df.to_csv(OUT / "balanced_validation_summary.csv", index=False)

    print(summary_df.to_string(index=False))

if __name__ == "__main__":
    main()
