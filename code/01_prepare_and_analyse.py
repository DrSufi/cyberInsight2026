#!/usr/bin/env python3
"""
Prepare and analyse cybersecurity news metadata.

This script:
1. Loads data/raw/cyber.xlsx
2. Applies title-level multi-label thematic coding
3. Produces dataset diagnostics
4. Produces monthly reporting and thematic salience tables
5. Computes early-to-late salience change
6. Computes Jensen-Shannon divergence
7. Computes source concentration metrics
"""

from pathlib import Path
from urllib.parse import urlparse
import re
import json
import numpy as np
import pandas as pd
from scipy.spatial.distance import jensenshannon

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "raw" / "cyber.xlsx"
OUT = ROOT / "outputs"
OUT.mkdir(exist_ok=True)

THEMES = {
    "Vulnerabilities and exploits": [
        "vulnerability", "vulnerabilities", "exploit", "exploits", "exploited",
        "zero day", "zero-day", "0-day", "cve", "patch", "patched", "flaw",
        "rce", "remote code execution", "bug"
    ],
    "Malware and botnets": [
        "malware", "botnet", "botnets", "trojan", "spyware", "backdoor",
        "backdoors", "infostealer", "stealer", "loader", "worm", "rootkit",
        "rat", "banking trojan"
    ],
    "AI security": [
        "ai", "artificial intelligence", "machine learning", "deepfake", "llm",
        "chatgpt", "generative ai", "genai"
    ],
    "Nation state and APT": [
        "apt", "state-sponsored", "state sponsored", "nation-state", "nation state",
        "lazarus", "sandworm", "volt typhoon", "gamaredon", "china-linked",
        "russian", "north korean", "iranian", "espionage", "spy"
    ],
    "Phishing and social engineering": [
        "phishing", "smishing", "vishing", "scam", "fraud", "impersonation",
        "bec", "business email compromise", "social engineering", "fake call centre",
        "duping"
    ],
    "Cloud and identity": [
        "cloud", "identity", "iam", "azure", "aws", "credential", "credentials",
        "mfa", "okta", "sso", "account takeover", "authentication", "password"
    ],
    "Data breach or leak": [
        "breach", "data breach", "leak", "leaked", "exposed", "stolen data",
        "personal data", "database", "data dump", "dump"
    ],
    "Ransomware": [
        "ransomware", "ransom", "extortion", "lockbit", "blackcat", "clop", "akira"
    ],
    "Critical infrastructure": [
        "critical infrastructure", "power grid", "healthcare", "hospital", "transport",
        "telecom", "utility", "utilities", "pipeline", "water treatment", "energy sector"
    ],
    "Supply chain compromise": [
        "supply chain", "third party", "third-party", "vendor", "supplier",
        "dependency", "package ecosystem", "npm", "pypi", "software supply"
    ],
    "Cryptocurrency and Web3": [
        "crypto", "cryptocurrency", "bitcoin", "ethereum", "blockchain", "web3",
        "wallet", "defi", "nft"
    ],
}

def clean_domain(url: str) -> str:
    if pd.isna(url) or not str(url).strip():
        return ""
    u = str(url).strip()
    if not re.match(r"^https?://", u, flags=re.I):
        u = "http://" + u
    domain = urlparse(u).netloc.lower()
    if domain.startswith("www."):
        domain = domain[4:]
    return domain

def matched(title: str, keyword: str) -> bool:
    s = str(title).lower()
    if keyword == "ai":
        return re.search(r"\bai\b", s) is not None
    return keyword in s

def classify_title(title: str) -> dict:
    return {theme: int(any(matched(title, kw) for kw in keywords))
            for theme, keywords in THEMES.items()}

def gini(values):
    x = np.array(values, dtype=float)
    if x.size == 0 or np.sum(x) == 0:
        return np.nan
    x = np.sort(x)
    n = len(x)
    return (2 * np.sum(np.arange(1, n + 1) * x) / (n * np.sum(x))) - ((n + 1) / n)

def main():
    df = pd.read_excel(DATA)
    df.columns = [str(c).strip() for c in df.columns]

    title_col = "Title"
    date_col = "Event DateTime"
    url_col = "Source URL"

    for col in [title_col, date_col, url_col]:
        if col not in df.columns:
            raise ValueError(f"Required column not found: {col}")

    df["title_clean"] = df[title_col].astype(str).str.strip()
    df["event_datetime"] = pd.to_datetime(df[date_col], errors="coerce")
    df["source_domain"] = df[url_col].apply(clean_domain)

    usable = df[
        df["title_clean"].ne("") &
        df["event_datetime"].notna() &
        df["source_domain"].ne("")
    ].copy()

    usable["month"] = usable["event_datetime"].dt.to_period("M").astype(str)
    usable["month_period"] = usable["event_datetime"].dt.to_period("M")

    theme_df = usable["title_clean"].apply(classify_title).apply(pd.Series)
    usable = pd.concat([usable, theme_df], axis=1)
    usable["classified_any_theme"] = theme_df.sum(axis=1) > 0

    full_start = str(usable["event_datetime"].dt.date.min())
    full_end = str(usable["event_datetime"].dt.date.max())

    complete = usable[(usable["month_period"] >= pd.Period("2023-10", freq="M")) &
                      (usable["month_period"] <= pd.Period("2026-05", freq="M"))].copy()

    monthly_counts = complete.groupby("month").size().rename("records").reset_index()
    monthly_counts["pct_change"] = monthly_counts["records"].pct_change() * 100
    monthly_counts["moving_average_3m"] = monthly_counts["records"].rolling(3, center=True, min_periods=1).mean()

    theme_summary_rows = []
    for theme in THEMES:
        count = int(usable[theme].sum())
        share = count / len(usable) * 100
        early = complete[(complete["month_period"] >= pd.Period("2023-10", "M")) &
                         (complete["month_period"] <= pd.Period("2024-03", "M"))][theme].mean() * 100
        late = complete[(complete["month_period"] >= pd.Period("2025-12", "M")) &
                        (complete["month_period"] <= pd.Period("2026-05", "M"))][theme].mean() * 100
        theme_summary_rows.append({
            "theme": theme, "count": count, "share_percent": share,
            "early_percent": early, "late_percent": late,
            "change_percentage_points": late - early
        })
    theme_summary = pd.DataFrame(theme_summary_rows)

    monthly_theme = complete.groupby("month")[list(THEMES.keys())].sum()
    monthly_denominator = complete.groupby("month").size()
    monthly_theme_share = monthly_theme.div(monthly_denominator, axis=0) * 100
    monthly_theme_share = monthly_theme_share.reset_index()

    early_rows = complete[(complete["month_period"] >= pd.Period("2023-10", "M")) &
                          (complete["month_period"] <= pd.Period("2024-03", "M"))]
    early_vector = early_rows[list(THEMES.keys())].sum().to_numpy(dtype=float)
    early_vector = early_vector / early_vector.sum()

    jsd_rows = []
    for month, group in complete.groupby("month"):
        v = group[list(THEMES.keys())].sum().to_numpy(dtype=float)
        if v.sum() == 0:
            jsd = np.nan
        else:
            v = v / v.sum()
            jsd = float(jensenshannon(v, early_vector, base=2) ** 2)
        jsd_rows.append({"month": month, "jensen_shannon_divergence": jsd})
    jsd_df = pd.DataFrame(jsd_rows).sort_values("month")

    domain_counts = usable["source_domain"].value_counts().rename_axis("domain").reset_index(name="records")
    domain_counts["share"] = domain_counts["records"] / domain_counts["records"].sum()
    domain_counts["cumulative_share"] = domain_counts["share"].cumsum()

    hhi = float((domain_counts["share"] ** 2).sum())
    source_summary = {
        "unique_domains": int(domain_counts.shape[0]),
        "top_5_share_percent": float(domain_counts["share"].head(5).sum() * 100),
        "top_10_share_percent": float(domain_counts["share"].head(10).sum() * 100),
        "top_20_share_percent": float(domain_counts["share"].head(20).sum() * 100),
        "hhi": hhi,
        "effective_domains": float(1 / hhi),
        "gini": float(gini(domain_counts["records"].to_numpy())),
        "top_3_domains": domain_counts.head(3).to_dict("records")
    }

    diagnostics = {
        "usable_records": int(len(usable)),
        "full_observation_start": full_start,
        "full_observation_end": full_end,
        "complete_month_records": int(len(complete)),
        "complete_month_window": "2023-10 to 2026-05",
        "unique_titles": int(usable["title_clean"].nunique()),
        "unique_urls": int(usable[url_col].nunique()),
        "unique_source_domains": int(usable["source_domain"].nunique()),
        "records_with_ratings": int(usable["Rating"].notna().sum()) if "Rating" in usable.columns else None,
        "classified_records": int(usable["classified_any_theme"].sum()),
        "classified_share_percent": float(usable["classified_any_theme"].mean() * 100),
        "monthly_mean": float(monthly_counts["records"].mean()),
        "monthly_median": float(monthly_counts["records"].median()),
        "monthly_sd": float(monthly_counts["records"].std(ddof=1)),
        "monthly_cv_percent": float(monthly_counts["records"].std(ddof=1) / monthly_counts["records"].mean() * 100),
        "peak_month": monthly_counts.loc[monthly_counts["records"].idxmax()].to_dict(),
        "lowest_complete_month": monthly_counts.loc[monthly_counts["records"].idxmin()].to_dict(),
        "source_concentration": source_summary
    }

    usable.to_csv(OUT / "processed_records_with_theme_labels.csv", index=False)
    monthly_counts.to_csv(OUT / "monthly_reporting_counts.csv", index=False)
    theme_summary.to_csv(OUT / "theme_summary.csv", index=False)
    monthly_theme_share.to_csv(OUT / "monthly_theme_share.csv", index=False)
    jsd_df.to_csv(OUT / "jensen_shannon_divergence.csv", index=False)
    domain_counts.to_csv(OUT / "source_domain_counts.csv", index=False)
    (OUT / "analysis_diagnostics.json").write_text(json.dumps(diagnostics, indent=2), encoding="utf-8")

    print(json.dumps(diagnostics, indent=2))

if __name__ == "__main__":
    main()
