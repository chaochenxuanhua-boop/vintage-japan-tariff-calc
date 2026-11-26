# J-Vault: Japanese Craft Jargon Decoder & Post-De-Minimis US DDP Arbitrage Engine

**Venture 04 (`04_vintage_tariff_arb`)** — Cross-border English appraisal & landed-margin web application built for overseas vintage guitar dealers, Leica/medium-format camera collectors, and mechanical watch arbitrageurs sourcing from domestic Japanese specialist chains (**Digimart, Ishibashi, Kurosawa, Map Camera, Kitamura, Jackroad, Komehyo**).

---

## Why This Moat Exists

1. **Google Translate Fails on Japanese Craft Condition Jargon**:
   - **False Scares (Hidden Collector Upside)**: Machine translation renders `ラッカー焼け` as *"Lacquer burn"*, `夜光トリチウム焼け` as *"Night light tritium scorch"*, and `前玉拭きスレ僅か` as *"Front ball wiping scratch"*—scaring off novice foreign buyers on items that actually carry **+15% to +35% US collector patina premiums** or benign strict Japanese grading discounts!
   - **Fatal Hidden Traps**: Conversely, benign-sounding literal translations of `バルサム切れ` (*"Balsam cut"*), `中玉クモリ` (*"Middle ball cloud"*), `トラスロッド締め方向限界` (*"Tightening room limit"*), and `リダン文字盤` (*"Redone dial"*) wipe out **$600–$2,500+** in unfixable defects or destroyed vintage originality.
2. **Post-August-2025 US $800 De Minimis Repeal Shock**:
   - Effective August 29, 2025 (suspension of 19 U.S.C. § 1321 `$800` duty-free exemption), **every** shipment from Japan to the US incurs Country-of-Origin tariffs, USITC HTS duties, CBP Merchandise Processing Fees (MPF), and DHL/FedEx disbursement fees—while US-manufactured vintage guitars (`Gibson`, `Fender USA`, `Martin`) returning from Japan qualify for **0% duty under HTS 9801.00.10** when documented properly.

---

## Repository Structure

```text
04_vintage_tariff_arb/
├── .github/workflows/
│   └── deploy.yml                  # Rebuilds JSON datasets, runs verification & deploys ./site to GitHub Pages
├── pipeline/
│   ├── __init__.py
│   └── vintage_arb_engine.py       # 87-entry jargon decoder, DDP landed-margin calculator & radar generator
├── site/
│   ├── index.html                  # Two-tab interactive English collector & dealer web terminal
│   ├── style.css                   # Dark precision-appraisal UI styling
│   ├── app.js                      # Client-side span highlighter, DDP waterfall & configurable ePN affiliate engine
│   └── data/
│       ├── jargon_tariff_db.json   # Generated 87-rule specialist dictionary + HTS/CoO/Courier schedules
│       └── sample_deals.json       # Generated 8-listing radar feed (5 verified snipes + 3 blocked traps)
└── README.md
```

---

## Quickstart (Local Preview & Verification)

### 1. Rebuild Datasets & Run Self-Verification
```powershell
python -m py_compile pipeline/vintage_arb_engine.py
python pipeline/vintage_arb_engine.py --verify --fx 152.5
```

### 2. Decode a Japanese Listing from CLI
```powershell
python pipeline/vintage_arb_engine.py --decode "中玉クモリ、前玉拭きスレ僅か、二重像合致、ヘリコイドグリス抜け"
```

### 3. Launch Local Web App
```powershell
python -m http.server 8090 --directory site
# Open http://localhost:8090 in your browser
```

---

## Monetization Wiring Guide (日本語運用メモ)

1. **eBay Partner Network (`ePN`) アフィリエイト即時接続（特商法表記不要・初日から収益化可能）**:
   - 画面右上の `ePN Affiliate Config` ボタン（または `pipeline/vintage_arb_engine.py` / `site/app.js` 内の `DEFAULT_CAMPID`）をご自身の eBay Partner Network Campaign ID（10桁数字）に変更するだけで、すべての `Search eBay Sold Comps ↗` ボタンが `LH_Sold=1&LH_Complete=1&campid=<YOUR_ID>` 付きアフィリエイトリンクとして機能します。
2. **月額 $49 Pro Sniper Alert（40席限定ウェイトリスト → Stripe 接続）**:
   - まずは無料で GitHub Pages 公開し、Tab 2 のウェイトリスト登録（Formspree や Google Forms / Webhook URL へ接続可能）が **5〜10件** 貯まった段階で、バーチャルオフィス（月660円〜）＋ Stripe Payment Link（`$49/mo`）を `Pro Checkout Endpoint` に設定することで、固定費リスク 0 円で越境マイクロSaaSを立ち上げられます。
