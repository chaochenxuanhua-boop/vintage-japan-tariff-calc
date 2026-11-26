#!/usr/bin/env python3
"""Japanese Vintage Specialist Jargon Decoder & Post-De-Minimis US Landed-Margin Engine.

Covers three high-asymmetry Japanese specialist secondary markets:
  1. Vintage & Boutique Guitars (Digimart, Ishibashi, Kurosawa, Ikebe, Hard Off)
  2. Film/Digital Cameras & Optics (Map Camera, Kitamura, Fujiya Camera)
  3. Mechanical & Neo-Vintage Watches (Jackroad, Komehyo, Watchnian, Ginza Rasin)

Generates:
  - site/data/jargon_tariff_db.json
  - site/data/sample_deals.json
"""

from __future__ import annotations

import argparse
import json
import re
import urllib.parse
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VENTURE_ROOT = Path(__file__).resolve().parent.parent
SITE_DATA_DIR = VENTURE_ROOT / "site" / "data"
DEFAULT_DB_PATH = SITE_DATA_DIR / "jargon_tariff_db.json"
DEFAULT_DEALS_PATH = SITE_DATA_DIR / "sample_deals.json"
DEFAULT_BUNDLE_JS_PATH = SITE_DATA_DIR / "jargon_bundle.js"

DEFAULT_USD_JPY_RATE = 152.50
DEFAULT_EPN_CAMPID = "5339094821"


@dataclass(frozen=True)
class JargonEntry:
    id: str
    category: str  # "guitars" | "cameras" | "watches"
    jp_phrase: str
    patterns: list[str]
    severity: str  # "GREEN" | "AMBER" | "RED"
    severity_label: str
    literal_mistranslation: str
    expert_meaning: str
    estimated_repair_usd: float
    value_impact_pct: float
    buyer_action: str
    shop_sources: list[str]


# ---------------------------------------------------------------------------
# 87-Entry Specialist Condition Dictionary (Guitars: 30, Cameras: 29, Watches: 28)
# ---------------------------------------------------------------------------
JARGON_DICTIONARY: list[JargonEntry] = [
    # ======================== GUITARS & BASSES (30) ========================
    JargonEntry(
        id="gtr_truss_rod_limit",
        category="guitars",
        jp_phrase="トラスロッド締め方向余裕少/限界",
        patterns=[
            "トラスロッド締め方向余裕少",
            "トラスロッド締め方向限界",
            "トラスロッド締め方向に余裕少",
            "ロッド締め方向余裕少",
            "ロッド締め方向限界",
            "トラスロッド余裕なし",
            "ロッド締め切り",
            "締め方向に残り僅か",
            "トラスロッド限界",
        ],
        severity="RED",
        severity_label="Dealbreaker Defect — Do Not Buy!",
        literal_mistranslation="Truss rod tightening direction little room / limit",
        expert_meaning=(
            "CRITICAL NECK RISK: The truss rod nut is maxed out in the clockwise (tightening) direction. "
            "If humidity or string tension pulls the neck into further forward bow, it cannot be adjusted "
            "without a $650–$1,100 luthier heat-press, truss-rod washer rescue, or full fingerboard removal."
        ),
        estimated_repair_usd=780.0,
        value_impact_pct=-42.0,
        buyer_action="WALK AWAY unless buying strictly as a luthier project at 45%+ below US comps.",
        shop_sources=["Digimart", "Ishibashi", "Kurosawa", "Hard Off"],
    ),
    JargonEntry(
        id="gtr_truss_rod_healthy",
        category="guitars",
        jp_phrase="トラスロッド左右余裕あり",
        patterns=[
            "トラスロッド左右余裕あり",
            "トラスロッド余裕あり",
            "ロッド左右ともに余裕",
            "トラスロッド動作良好",
            "ロッド残量十分",
        ],
        severity="GREEN",
        severity_label="Collector Bonus / Benign",
        literal_mistranslation="Truss rod left and right margin exists",
        expert_meaning=(
            "Verified healthy two-way or vintage single-action truss rod travel verified on a Japanese "
            "luthier bench. Safe for trans-Pacific climate shift from humid Tokyo to drier US states."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=4.0,
        buyer_action="GREEN LIGHT — structural neck health verified by shop tech.",
        shop_sources=["Digimart", "Ishibashi", "Kurosawa"],
    ),
    JargonEntry(
        id="gtr_forward_bow",
        category="guitars",
        jp_phrase="順反り",
        patterns=["やや順反り", "現状順反り", "ネック順反り", "順反り傾向", "順反り"],
        severity="AMBER",
        severity_label="Serviceable — Factor Setup",
        literal_mistranslation="Forward warp / normal bend",
        expert_meaning=(
            "Up-bow / excess neck relief. Routine $65 setup if the truss rod still has tightening room, "
            "but LETHAL if paired with 'トラスロッド締め方向限界' (maxed truss rod)."
        ),
        estimated_repair_usd=75.0,
        value_impact_pct=-6.0,
        buyer_action="VERIFY truss rod status in listing before bidding; safe only if rod has room.",
        shop_sources=["Digimart", "Yahoo Auctions", "Hard Off"],
    ),
    JargonEntry(
        id="gtr_back_bow",
        category="guitars",
        jp_phrase="逆反り",
        patterns=["やや逆反り", "現状逆反り", "ネック逆反り", "逆反り傾向", "逆反り"],
        severity="AMBER",
        severity_label="Serviceable — Factor Setup",
        literal_mistranslation="Reverse warp",
        expert_meaning=(
            "Back-bow (convex relief causing low-fret buzz). Usually solved by loosening the truss rod "
            "and stringing with 10-46s, unless a vintage non-adjustable/maple neck has wood memory."
        ),
        estimated_repair_usd=85.0,
        value_impact_pct=-8.0,
        buyer_action="Check if loosening direction ('緩め方向') still responds smoothly.",
        shop_sources=["Digimart", "Ishibashi"],
    ),
    JargonEntry(
        id="gtr_wavy_neck",
        category="guitars",
        jp_phrase="波打ち",
        patterns=["ネック波打ち", "指板波打ち", "波打ち症状", "波打ち"],
        severity="RED",
        severity_label="Dealbreaker Defect — Do Not Buy!",
        literal_mistranslation="Wave hitting / rippling",
        expert_meaning=(
            "Uneven S-curve / rippling along the fingerboard. A truss rod cannot straighten localized "
            "humps; curing dead spots requires pulling frets, radius-planing the board, and a full refret."
        ),
        estimated_repair_usd=550.0,
        value_impact_pct=-35.0,
        buyer_action="AVOID unless factoring a $550 PLEK + fretboard planing + refret job.",
        shop_sources=["Digimart", "Kurosawa", "Ikebe"],
    ),
    JargonEntry(
        id="gtr_high_fret_rise",
        category="guitars",
        jp_phrase="ハイ起き",
        patterns=["ハイ起き", "腰折れ", "ジョイント部起き", "ハイポジション起き"],
        severity="RED",
        severity_label="Dealbreaker Defect — Do Not Buy!",
        literal_mistranslation="High waking up / high rise",
        expert_meaning=(
            "Classic tongue-rise ('ski-jump') from the 14th–22nd fret at the neck-body joint, notorious on "
            "older bolt-on/set-neck guitars. Causes upper-register notes to choke out on bends unless high frets "
            "are aggressively leveled or the board is planed."
        ),
        estimated_repair_usd=380.0,
        value_impact_pct=-28.0,
        buyer_action="SKIP for lead players unless PLEK/fallaway fret dress is priced into margin.",
        shop_sources=["Digimart", "Ishibashi", "Kurosawa"],
    ),
    JargonEntry(
        id="gtr_neck_twist",
        category="guitars",
        jp_phrase="ネック捻じれ/ねじれ",
        patterns=["ネック捻じれ", "ネックねじれ", "捻じれあり", "ねじれが見られ", "ねじれ症状"],
        severity="RED",
        severity_label="Dealbreaker Defect — Do Not Buy!",
        literal_mistranslation="Neck twist",
        expert_meaning=(
            "Asymmetric bass-vs-treble side neck twist. Even after heat clamping, twisted maple/mahogany "
            "frequently rebounds with seasonal humidity shifts."
        ),
        estimated_repair_usd=650.0,
        value_impact_pct=-40.0,
        buyer_action="HARD PASS for resale inventory — US Reverb buyers will force an INAD return.",
        shop_sources=["Digimart", "Ishibashi"],
    ),
    JargonEntry(
        id="gtr_frets_60_70",
        category="guitars",
        jp_phrase="フレット残り6〜7割",
        patterns=[
            "フレット残り6〜7割",
            "フレット残り6-7割",
            "フレット残り6～7割",
            "フレット6〜7割",
            "フレット残6割",
            "フレット残り約6割",
            "フレット残り約7割",
            "フレット残り7割程度",
        ],
        severity="AMBER",
        severity_label="Serviceable — Normal Vintage Wear",
        literal_mistranslation="Fret remaining 6-7 tenths",
        expert_meaning=(
            "60%–70% original fret crown height remaining. Note that Japanese shops grade conservatively: "
            "Digimart '6–7割' usually equals 'Very Good / Light divots, years of life left' on US Reverb, "
            "requiring at most a light crown & polish ($110)."
        ),
        estimated_repair_usd=95.0,
        value_impact_pct=-3.0,
        buyer_action="SAFE BUY — honest Japanese grading; disclose as 65% fret life on Reverb/eBay.",
        shop_sources=["Digimart", "Ishibashi", "Kurosawa"],
    ),
    JargonEntry(
        id="gtr_frets_80_plus",
        category="guitars",
        jp_phrase="フレット残り8〜9割以上",
        patterns=["フレット残り8〜9割", "フレット残り8～9割", "フレット残り8割以上", "フレット残り9割", "フレット減りほぼなし"],
        severity="GREEN",
        severity_label="Collector Bonus / Benign",
        literal_mistranslation="Fret remaining 8-9 tenths or more",
        expert_meaning=(
            "80%–90%+ original fret height remaining with virtually zero cowboy-chord pitting. "
            "Ready to list as Mint / Excellent Minus in US collector channels."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=5.0,
        buyer_action="STRONG BUY — zero fretwork expenditure required.",
        shop_sources=["Digimart", "Ishibashi", "Ikebe"],
    ),
    JargonEntry(
        id="gtr_frets_worn_low",
        category="guitars",
        jp_phrase="フレット残り3〜4割/要交換",
        patterns=["フレット残り3割", "フレット残り4割", "フレット残り3〜4割", "フレット要交換", "フレット限界"],
        severity="RED",
        severity_label="Dealbreaker / Expensive Refret",
        literal_mistranslation="Fret remaining 3-4 tenths / exchange needed",
        expert_meaning=(
            "Severely flattened frets (<40% height). Requires a $380–$550 full refret (add +$150 if "
            "preserving Gibson fret-edge nibs), plus nut replacement."
        ),
        estimated_repair_usd=450.0,
        value_impact_pct=-22.0,
        buyer_action="Deduct $450+ from max bid or skip unless ultra-rare JV/Custom Shop model.",
        shop_sources=["Digimart", "Hard Off"],
    ),
    JargonEntry(
        id="gtr_pot_scratch",
        category="guitars",
        jp_phrase="電装系ガリあり",
        patterns=["電装系ガリあり", "ポットにガリ", "ジャックにガリ", "セレクターガリ", "僅かにガリあり", "ガリあり"],
        severity="AMBER",
        severity_label="Serviceable — Easy Bench Clean",
        literal_mistranslation="Electrical system crunchy /ガリ present",
        expert_meaning=(
            "'Gari' is Japanese onomatopoeia for scratchy carbon dust/oxidation in pots, toggle switches, "
            "or output jacks. Scares off novice overseas buyers, yet 90% cure in 5 minutes with DeoxIT F5 "
            "while keeping coveted original solder joints intact!"
        ),
        estimated_repair_usd=25.0,
        value_impact_pct=0.0,
        buyer_action="ARBITRAGE EDGE — shops discount for 'ガリあり', you fix for $5 of contact cleaner.",
        shop_sources=["Digimart", "Hard Off", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="gtr_lacquer_burn",
        category="guitars",
        jp_phrase="ラッカー焼け",
        patterns=["ラッカー焼け", "塗装焼け", "色焼け", "ヴィンテージライクな焼け"],
        severity="GREEN",
        severity_label="Collector Bonus / Benign",
        literal_mistranslation="Lacquer burn / paint scorch",
        expert_meaning=(
            "MISTRANSLATION GOLDMINE: Google Translate renders 'ラッカー焼け' as 'Lacquer Burn', making "
            "foreign buyers fear fire/heat damage! In reality, it means natural UV ambering of top-coat "
            "nitrocellulose lacquer (e.g., Olympic White turning vintage cream/butterscotch)—a prized patina!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=8.0,
        buyer_action="BUY SIGNAL — highlight 'Authentic UV Nitro Patina / Ambered Finish' in US listing.",
        shop_sources=["Digimart", "Kurosawa", "Ishibashi"],
    ),
    JargonEntry(
        id="gtr_weather_checking",
        category="guitars",
        jp_phrase="ウェザーチェック",
        patterns=["ウェザーチェック", "ウェザーチェッキング", "塗装クラック（ウェザーチェック）"],
        severity="GREEN",
        severity_label="Collector Bonus / Benign",
        literal_mistranslation="Weather check / paint cracking",
        expert_meaning=(
            "Authentic natural nitrocellulose finish checking from decades of thermal expansion. "
            "Japanese domestic buyers often prefer pristine 'closet classic' finishes and discount checked "
            "guitars, whereas US/UK collectors pay Murphy-Lab-level premiums for real organic checking!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=12.0,
        buyer_action="HIGH-ALPHA ARBITRAGE — domestic JP discount converts to US collector premium.",
        shop_sources=["Digimart", "Ishibashi", "Kurosawa"],
    ),
    JargonEntry(
        id="gtr_headstock_break",
        category="guitars",
        jp_phrase="ネック折れ補修歴",
        patterns=["ネック折れ補修歴", "ネック折れ補修", "ネック折れリペア", "ヘッド折れ補修", "ヘッド折れリペア", "ネッククラック補修歴"],
        severity="RED",
        severity_label="Dealbreaker Defect — Do Not Buy!",
        literal_mistranslation="Neck break repair history",
        expert_meaning=(
            "Repaired headstock/volute fracture (infamous on angled Gibson mahogany necks). Even with "
            "mahogany splines and invisible touch-up lacquer, a repaired break permanently slashes US resale "
            "value by 35%–50%."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-45.0,
        buyer_action="DO NOT PAY CLEAN COMPS — must be 45%+ below unbroken market price to profit.",
        shop_sources=["Digimart", "Ishibashi", "Kurosawa", "Ikebe"],
    ),
    JargonEntry(
        id="gtr_originality_high",
        category="guitars",
        jp_phrase="オリジナル度良好/ハンダバージン",
        patterns=["フルオリジナル", "ハンダバージン", "オリジナル度高", "オリジナル度良好", "オールオリジナル"],
        severity="GREEN",
        severity_label="Collector Bonus / Benign",
        literal_mistranslation="Original degree high / solder virgin",
        expert_meaning=(
            "100% factory-original pickups, pots, caps, and untouched factory solder joints ('Solder Virgin'). "
            "Commands top-quartile collector pricing on Reverb and vintage dealer networks."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=18.0,
        buyer_action="STRONG BUY — photograph control cavity date codes & untouched solder for US listing.",
        shop_sources=["Digimart", "Kurosawa", "Hyper Guitars"],
    ),
    JargonEntry(
        id="gtr_parts_swapped",
        category="guitars",
        jp_phrase="パーツ交換あり",
        patterns=["パーツ交換あり", "ピックアップ交換", "PU交換", "ペグ交換歴", "ポット交換済", "コンデンサー交換"],
        severity="AMBER",
        severity_label="Serviceable — Check Original Parts",
        literal_mistranslation="Parts exchange present",
        expert_meaning=(
            "Non-original hardware or electronics installed. Check whether '純正パーツ付属' (original parts "
            "included in case) appears; missing original PAF/Maxon/JV pickups cuts collector value 15%–25%."
        ),
        estimated_repair_usd=120.0,
        value_impact_pct=-15.0,
        buyer_action="Verify whether original parts are included in the case pocket before paying vintage premium.",
        shop_sources=["Digimart", "Ishibashi", "Ikebe"],
    ),
    JargonEntry(
        id="gtr_weight_38kg",
        category="guitars",
        jp_phrase="重量 3.8kg",
        patterns=["重量 3.8kg", "重量3.8kg", "重量：3.8kg", "約3.8kg", "軽量3.8kg", "軽量個体"],
        severity="GREEN",
        severity_label="Collector Bonus / Featherweight",
        literal_mistranslation="Weight 3.8kg",
        expert_meaning=(
            "3.80 kg = 8.38 lbs! For a solid-body Les Paul Standard/Custom or vintage ash/alder electric, "
            "sub-8.5 lb non-chambered weight is the golden sweet spot that sells 3x faster in the US market."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=10.0,
        buyer_action="ADVERTISE EXACT LBS/OZ ('8 lbs 6 oz') prominently in Reverb/eBay headline.",
        shop_sources=["Digimart", "Ishibashi", "Kurosawa"],
    ),
    JargonEntry(
        id="gtr_weight_heavy",
        category="guitars",
        jp_phrase="重量 4.7kg以上（重量級）",
        patterns=["重量 4.7kg", "重量 4.8kg", "重量 4.9kg", "重量 5.0kg", "重量4.8kg"],
        severity="AMBER",
        severity_label="Serviceable — Heavy 'Boat Anchor'",
        literal_mistranslation="Weight 4.7kg+",
        expert_meaning=(
            "Over 10.36 lbs (common on late-1970s Norlin Les Pauls & 70s Ash Strats/Jazz Basses). "
            "Slower inventory turnover in the US unless priced aggressively."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-10.0,
        buyer_action="Expect 45–60 day sell-through; require wider margin cushion.",
        shop_sources=["Digimart", "Ishibashi"],
    ),
    JargonEntry(
        id="gtr_body_routed",
        category="guitars",
        jp_phrase="ザグリ加工あり",
        patterns=["ザグリ加工", "ざぐり加工", "キャビティ拡張", "ハムザグリ追加"],
        severity="RED",
        severity_label="Dealbreaker Defect — Vintage Value Cut",
        literal_mistranslation="Counterbore processing present",
        expert_meaning=(
            "Irreversible wood routing under the pickguard or bridge (e.g., vintage Strat routed for a "
            "humbucker or Kahler/Floyd Rose tremolo). Permanently classifies a vintage guitar as 'Player Grade'."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-38.0,
        buyer_action="PRICE AS PLAYER GRADE ONLY (-35% to -45% vs clean examples).",
        shop_sources=["Digimart", "Hard Off"],
    ),
    JargonEntry(
        id="gtr_refinished",
        category="guitars",
        jp_phrase="リフィニッシュ歴/オーバーラッカー",
        patterns=["リフィニッシュ", "再塗装歴", "オーバーラッカー"],
        severity="RED",
        severity_label="Dealbreaker — Collector Penalty",
        literal_mistranslation="Refinish / over-lacquer",
        expert_meaning=(
            "Stripped & repainted ('Refin') or clear-coated over original paint ('Over-lacquer'). "
            "Cuts pre-1985 vintage Fender/Gibson market value by 35%–50%."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-40.0,
        buyer_action="AVOID for collector flips unless priced below parted-out component value.",
        shop_sources=["Digimart", "Kurosawa"],
    ),
    JargonEntry(
        id="gtr_pro_refret",
        category="guitars",
        jp_phrase="リフレット・ナット交換済",
        patterns=["リフレット済", "ナット交換済", "フレット打ち替え済"],
        severity="AMBER",
        severity_label="Serviceable — Great Player / Slight Collector Trim",
        literal_mistranslation="Refretted / nut exchanged",
        expert_meaning=(
            "Fresh professional frets & bone/TUSQ nut already paid for by previous Japanese owner! "
            "Slight (-5% to -10%) deduction on museum-grade 1950s/60s pieces, but a PLUS on 1970s–2000s MIJ players."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-4.0,
        buyer_action="FAVORABLE on MIJ/JV/Greco/Navigator guitars — saves $450 US luthier bill.",
        shop_sources=["Digimart", "Ishibashi"],
    ),
    JargonEntry(
        id="gtr_choke_buzz",
        category="guitars",
        jp_phrase="音詰まり・強いビビリあり",
        patterns=["音詰まり", "チョーキング時詰まり", "強いビビリ", "デッドポイントあり"],
        severity="RED",
        severity_label="Dealbreaker / Fret Level Required",
        literal_mistranslation="Sound clogging / strong chattering",
        expert_meaning=(
            "Notes fret out or die during string bends due to high frets, flat spots, or twisted relief. "
            "Requires immediate fret leveling/PLEK ($220–$320) before you can list it as playable."
        ),
        estimated_repair_usd=260.0,
        value_impact_pct=-18.0,
        buyer_action="Budget $260 luthier fret dress before listing on Reverb.",
        shop_sources=["Digimart", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="gtr_bridge_lift_belly",
        category="guitars",
        jp_phrase="ブリッジ浮き・トップ膨らみ",
        patterns=["ブリッジ浮き", "トップ膨らみ", "腹膨らみ", "ブリッジ剥がれかけ"],
        severity="RED",
        severity_label="Dealbreaker — Acoustic Structural Issue",
        literal_mistranslation="Bridge floating / top swelling",
        expert_meaning=(
            "Acoustic spruce soundboard bellying behind the bridge or glue joint lifting (common on vintage "
            "Martin/Yamaha/K.Yairi stored in humid Japanese summers). Needs $250–$450 bridge reglue + bridge plate repair."
        ),
        estimated_repair_usd=350.0,
        value_impact_pct=-28.0,
        buyer_action="SKIP on acoustics unless high-end Martin/Gibson with thick margin.",
        shop_sources=["Digimart", "Kurosawa"],
    ),
    JargonEntry(
        id="gtr_acoustic_neck_reset",
        category="guitars",
        jp_phrase="ネック元起き（サドル残り僅か）",
        patterns=["ネック元起き", "元起きあり", "サドル残り僅か", "弦高高め（サドル限界）"],
        severity="RED",
        severity_label="Dealbreaker — $750 Neck Reset Needed",
        literal_mistranslation="Neck origin waking up (saddle remaining slight)",
        expert_meaning=(
            "Dovetail neck joint has pulled forward over decades, leaving high 12th-fret action and zero saddle "
            "left to shave. Requires a full acoustic dovetail steam neck reset ($650–$950 in the US)."
        ),
        estimated_repair_usd=800.0,
        value_impact_pct=-40.0,
        buyer_action="HARD PASS — #1 hidden trap in vintage acoustic guitar imports.",
        shop_sources=["Digimart", "Kurosawa", "Ishibashi"],
    ),
    JargonEntry(
        id="gtr_binding_shrink",
        category="guitars",
        jp_phrase="バインディング剥がれ・縮み",
        patterns=["バインディング剥がれ", "バインディング縮み", "セルロイド劣化", "バインディング欠け"],
        severity="AMBER",
        severity_label="Serviceable — Vintage Celluloid Aging",
        literal_mistranslation="Binding peeling / shrinking",
        expert_meaning=(
            "Celluloid binding shrinkage/separation at waist or cutaway (classic on vintage Gretsch, Guild, "
            "and D'Angelico/Greco archtops). Acetone re-glue runs $120–$280 unless full outgassing rot has started."
        ),
        estimated_repair_usd=180.0,
        value_impact_pct=-10.0,
        buyer_action="Inspect close-up photos for green metal corrosion (off-gassing rot vs simple glue separation).",
        shop_sources=["Digimart", "Ishibashi"],
    ),
    JargonEntry(
        id="gtr_poly_clouding",
        category="guitars",
        jp_phrase="塗装白濁",
        patterns=["塗装白濁", "白濁あり", "クリア層白濁"],
        severity="AMBER",
        severity_label="Serviceable — Cosmetic Finish Blush",
        literal_mistranslation="Paint white turbidity",
        expert_meaning=(
            "Milky blush trapped under thick 1970s/80s polyester finish (common on vintage Yamaha L-series, "
            "Morris, and PRS early poly). Purely cosmetic—zero tonal effect—and heavily discounted in Japan!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-12.0,
        buyer_action="Disclose clearly in photos; good margin if Japanese shop slashed price by 35%+.",
        shop_sources=["Digimart", "Hard Off"],
    ),
    JargonEntry(
        id="gtr_serial_missing",
        category="guitars",
        jp_phrase="シリアル削れ・不明",
        patterns=["シリアル削れ", "シリアルナンバー消え", "シリアル不明"],
        severity="RED",
        severity_label="Dealbreaker — Authenticity & Customs Risk",
        literal_mistranslation="Serial scraped / unknown",
        expert_meaning=(
            "Defaced, sanded-off, or missing serial number. Impossible to authenticate year/origin for US "
            "Customs (HTS 9801.00.10 proof fails) and triggers stolen-gear policies on Reverb/eBay."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-55.0,
        buyer_action="NEVER BUY — uninsurable and blocked on major resale platforms.",
        shop_sources=["Yahoo Auctions", "Hard Off"],
    ),
    JargonEntry(
        id="gtr_ohsc_coa",
        category="guitars",
        jp_phrase="純正ハードケース・認定書付属",
        patterns=["純正ハードケース付属", "オリジナルハードケース", "認定書付属", "COA付属", "山野楽器保証書"],
        severity="GREEN",
        severity_label="Collector Bonus / Full Kit + Safe Shipping",
        literal_mistranslation="Genuine hard case / certificate attached",
        expert_meaning=(
            "Includes Original Hard Shell Case (OHSC), Certificate of Authenticity, or coveted Yamano Gakki "
            "hand-selected import warranty card! Adds $250–$600 resale value AND protects guitar during air freight."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=12.0,
        buyer_action="STRONG BUY — Yamano-era Gibsons/Fenders command cult status among US collectors.",
        shop_sources=["Digimart", "Ishibashi", "Kurosawa"],
    ),
    JargonEntry(
        id="gtr_pro_setup_done",
        category="guitars",
        jp_phrase="専門リペアマン調整済・弦高適正",
        patterns=["専門リペアマン調整済", "入荷時セットアップ済", "プレイコンディション良好", "弦高12F"],
        severity="GREEN",
        severity_label="Collector Bonus / Bench Verified",
        literal_mistranslation="Specialist repairman adjusted / string height proper",
        expert_meaning=(
            "Inspected, intonated, and set up to spec by dedicated shop luthier staff (standard at Kurosawa, "
            "Ishibashi, Ikebe). Ready to photograph and flip upon US arrival."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=4.0,
        buyer_action="TURNKEY INVENTORY — minimal turnaround time upon delivery.",
        shop_sources=["Digimart", "Kurosawa", "Ishibashi"],
    ),
    JargonEntry(
        id="gtr_tobacco_odor",
        category="guitars",
        jp_phrase="タバコ臭・ヤニ汚れあり",
        patterns=["タバコ臭", "ヤニ汚れ", "生活臭あり", "ペット臭"],
        severity="AMBER",
        severity_label="Serviceable — Ozone Treatment Needed",
        literal_mistranslation="Tobacco smell / tar dirt present",
        expert_meaning=(
            "Case lining and nitro finish absorbed cigarette odor. Requires naphtha hardware wipe + 48 hours "
            "in an ozone/activated-charcoal bag before selling to US buyers."
        ),
        estimated_repair_usd=45.0,
        value_impact_pct=-8.0,
        buyer_action="Deodorize case thoroughly before listing; US buyers aggressively penalize undisclosed smoke smell.",
        shop_sources=["Digimart", "Hard Off"],
    ),

    # ======================== CAMERAS & LENSES (29) ========================
    JargonEntry(
        id="cam_inner_haze",
        category="cameras",
        jp_phrase="中玉クモリ",
        patterns=["中玉クモリ", "中玉にクモリ", "後玉クモリ", "レンズ内クモリ", "クモリあり", "強いクモリ"],
        severity="RED",
        severity_label="Dealbreaker Defect — Contrast Killer!",
        literal_mistranslation="Middle ball cloudiness",
        expert_meaning=(
            "CRITICAL OPTICAL TRAP: Google Translate says 'middle ball cloud'. This is internal optical haze "
            "on cemented or inner lens groups (notorious on Leica Summicron Rigid/DR, Canon 50/1.4 LTM, "
            "and Mamiya Sekor lenses). Often chemically etched into soft lanthanum glass—UNFIXABLE even by CLA, "
            "destroying contrast and blooming highlights!"
        ),
        estimated_repair_usd=380.0,
        value_impact_pct=-48.0,
        buyer_action="DO NOT BUY — #1 reason foreign camera flippers lose money on Japanese lenses.",
        shop_sources=["Map Camera", "Kitamura", "Fujiya Camera", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="cam_balsam_separation",
        category="cameras",
        jp_phrase="バルサム切れ",
        patterns=["バルサム切れ", "バル切れ", "バルサム剥離", "周辺バル切れ"],
        severity="RED",
        severity_label="Dealbreaker Defect — Do Not Buy!",
        literal_mistranslation="Balsam cut / balsam out",
        expert_meaning=(
            "Optical cement delamination between bonded doublet lens elements. Creates iridescent rainbow "
            "halos, milky perimeter separation, and severe contrast loss. Re-cementing requires heating elements "
            "apart, optical collimation, and UV bonding ($400–$750 specialist job with shatter risk)."
        ),
        estimated_repair_usd=520.0,
        value_impact_pct=-52.0,
        buyer_action="HARD PASS — practically unsellable to discerning Leica/Medium-Format buyers.",
        shop_sources=["Map Camera", "Kitamura", "Lemon-sha"],
    ),
    JargonEntry(
        id="cam_front_wipe_sleeks",
        category="cameras",
        jp_phrase="前玉拭きスレ僅か",
        patterns=["前玉拭きスレ僅か", "拭きスレ僅か", "前玉に僅かな拭き傷", "コーティングスレ僅か", "外観スレ僅か"],
        severity="GREEN",
        severity_label="Collector Bonus / Benign JP Strict Grading!",
        literal_mistranslation="Front ball wiping scratch slight",
        expert_meaning=(
            "MISTRANSLATION ARBITRAGE: Google Translate outputs 'front glass wiping scratches', terrifying "
            "amateur buyers! Map Camera & Kitamura inspect under harsh LED collimators—'拭きスレ僅か' means "
            "microscopic coating sleeks invisible in normal light with ZERO optical impact, often knocked down "
            "to '並品 (Bargain)' grade at 25% off while easily passing as 'EX+' in the US!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=6.0,
        buyer_action="BUY SIGNAL — classic Map Camera '並品' (Bargain) grade arbitrage sweet spot!",
        shop_sources=["Map Camera", "Kitamura", "Fujiya Camera"],
    ),
    JargonEntry(
        id="cam_fungus_marks",
        category="cameras",
        jp_phrase="カビ跡",
        patterns=["カビ跡", "カビ除去跡", "コーティング浸食跡"],
        severity="AMBER",
        severity_label="Serviceable — Cleaned Fungus Etching",
        literal_mistranslation="Mold trace / scar",
        expert_meaning=(
            "Fungus was professionally killed and cleaned during overhaul, leaving faint coating etch marks "
            "visible under a flashlight. Will not spread to other lenses, though collector value drops 15%–25%."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-18.0,
        buyer_action="Viable ONLY as 'User Grade / CLA'd' lens if buy price is 30%+ below clean comps.",
        shop_sources=["Map Camera", "Kitamura", "Lemon-sha"],
    ),
    JargonEntry(
        id="cam_active_fungus",
        category="cameras",
        jp_phrase="中玉カビ・クモ状カビあり",
        patterns=["中玉カビ", "後玉カビ", "クモ状カビ", "レンズ内カビあり", "カビが見受けられ"],
        severity="RED",
        severity_label="Dealbreaker — Active Optical Fungus",
        literal_mistranslation="Middle ball mold / spider mold",
        expert_meaning=(
            "Live filamentous fungus feeding on optical coatings from humid Japanese Tsuyu (rainy season) "
            "storage. Requires full teardown + hydrogen peroxide/ammonia clean ($180–$320) and often leaves permanent etching."
        ),
        estimated_repair_usd=260.0,
        value_impact_pct=-38.0,
        buyer_action="AVOID — US buyers treat the word 'fungus' as radioactive.",
        shop_sources=["Kitamura", "Hard Off", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="cam_shutter_curtain_crease",
        category="cameras",
        jp_phrase="シャッター幕ヨレ",
        patterns=["シャッター幕ヨレ", "幕ヨレ", "シャッター幕折れ", "シャッター幕ピンホール", "幕カビ"],
        severity="RED",
        severity_label="Dealbreaker — Shutter Overhaul Required",
        literal_mistranslation="Shutter curtain twist / wrinkle",
        expert_meaning=(
            "Wrinkled titanium foil shutter blades (Nikon FM2/FE2/Leica M7) or dried/pinholed rubberized silk "
            "curtains (Leica M3/M2/Canon P). Causes capping, uneven exposure, or light leaks; curtain replacement costs $380–$650."
        ),
        estimated_repair_usd=480.0,
        value_impact_pct=-35.0,
        buyer_action="SKIP unless factoring full DAG/YYE Leica shutter curtain overhaul.",
        shop_sources=["Map Camera", "Kitamura", "Lemon-sha"],
    ),
    JargonEntry(
        id="cam_rf_aligned",
        category="cameras",
        jp_phrase="二重像合致",
        patterns=["二重像合致", "二重像の合致良好", "二重像縦ズレなし", "距離計連動良好"],
        severity="GREEN",
        severity_label="Collector Bonus / Rangefinder Verified!",
        literal_mistranslation="Double image coincidence",
        expert_meaning=(
            "GOLD-STANDARD RANGEFINDER CHECK: Confirms the split-image rangefinder patch on a Leica M, "
            "Mamiya 7 II, Plaubel Makina 67, or Contax G/RF aligns crisply both horizontally (infinity) and vertically!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=12.0,
        buyer_action="STRONG BUY — rangefinder calibration verified on collimator.",
        shop_sources=["Map Camera", "Kitamura", "Fujiya Camera"],
    ),
    JargonEntry(
        id="cam_rf_dim_misaligned",
        category="cameras",
        jp_phrase="二重像薄い・縦ズレ",
        patterns=["二重像薄い", "二重像縦ズレ", "二重像ズレ", "ハーフミラー劣化"],
        severity="RED",
        severity_label="Dealbreaker — Beam-Splitter Desilvering",
        literal_mistranslation="Double image thin / vertical shift",
        expert_meaning=(
            "Faded rangefinder patch ('二重像薄い') indicates aging half-mirror prism silvering—especially expensive "
            "($550–$950 finder rebuild) on early Leica M3/M2 or Mamiya 6/7 bodies."
        ),
        estimated_repair_usd=620.0,
        value_impact_pct=-34.0,
        buyer_action="WALK AWAY if '二重像薄い' (dim patch); '縦ズレ' alone still needs $180 RF calibration.",
        shop_sources=["Lemon-sha", "Kitamura", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="cam_helicoid_dry",
        category="cameras",
        jp_phrase="ヘリコイドグリス抜け",
        patterns=["ヘリコイドグリス抜け", "グリス抜け", "ヘリコイドスカスカ", "ヘリコイド重め", "ヘリコイドムラ"],
        severity="AMBER",
        severity_label="Serviceable — Needs Re-Lube CLA",
        literal_mistranslation="Helicoid grease missing /抜け",
        expert_meaning=(
            "Original focusing thread grease has dried out (feeling dry/loose 'スカスカ' or stiff '重め'). "
            "Optics may still be pristine; standard $130–$190 optical tech re-grease restores silky damping."
        ),
        estimated_repair_usd=150.0,
        value_impact_pct=-12.0,
        buyer_action="PROFITABLE on high-value Leica/Zeiss/Pentax 67 glass if discount exceeds $250.",
        shop_sources=["Map Camera", "Kitamura", "Fujiya Camera"],
    ),
    JargonEntry(
        id="cam_meter_dead",
        category="cameras",
        jp_phrase="露出計不動",
        patterns=["露出計不動", "露出計動作せず", "露出計NG", "露出計不良"],
        severity="RED",
        severity_label="Dealbreaker — Dead Light Meter PCB/CdS",
        literal_mistranslation="Exposure meter immovable",
        expert_meaning=(
            "Internal light meter is dead. On Leica M6 Classic or Contax T2/G2, replacement circuit boards "
            "are scarce or $500+; even on mechanical Nikon FM2/Pentax 67 TTL prisms, dead meters slash US resale by 30%+."
        ),
        estimated_repair_usd=390.0,
        value_impact_pct=-32.0,
        buyer_action="AVOID on electronic bodies; on mechanical bodies, buy only at steep 'meterless' discount.",
        shop_sources=["Kitamura", "Lemon-sha", "Map Camera"],
    ),
    JargonEntry(
        id="cam_aperture_oil",
        category="cameras",
        jp_phrase="絞り羽根油染み・粘り",
        patterns=["絞り羽根油染み", "羽根油浮き", "絞り粘り", "絞り動作不良"],
        severity="AMBER",
        severity_label="Serviceable — Sticky Aperture Blades",
        literal_mistranslation="Aperture blade oil stain / stickiness",
        expert_meaning=(
            "Migrated helicoid oil on iris blades causes sluggish stop-down and overexposed frames. "
            "Requires $140–$220 blade ultrasonic degreasing before resale."
        ),
        estimated_repair_usd=175.0,
        value_impact_pct=-16.0,
        buyer_action="Factor $175 CLA; never sell a lens with oily blades as 'working' on eBay.",
        shop_sources=["Kitamura", "Fujiya Camera", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="cam_minor_dust",
        category="cameras",
        jp_phrase="チリ混入僅か（撮影影響なし）",
        patterns=["チリ混入僅か", "微細なチリのみ", "撮影に影響のないチリ", "ホコリ混入僅か"],
        severity="GREEN",
        severity_label="Collector Bonus / Benign Boilerplate",
        literal_mistranslation="Dust intrusion slight (no shooting effect)",
        expert_meaning=(
            "Standard Japanese legal disclaimer written on 99% of pre-owned lenses—even near-mint copies! "
            "Confirms the optics are free of haze, fungus, and separation."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=3.0,
        buyer_action="GREEN LIGHT — translates to 'Clean & Clear Optics' in US grading.",
        shop_sources=["Map Camera", "Kitamura", "Fujiya Camera"],
    ),
    JargonEntry(
        id="cam_prism_corrosion",
        category="cameras",
        jp_phrase="プリズム腐食",
        patterns=["プリズム腐食", "ファインダー腐食", "ペンタプリズム腐食", "蒸着剥がれ"],
        severity="RED",
        severity_label="Dealbreaker — Desilvered Pentaprism",
        literal_mistranslation="Prism corrosion",
        expert_meaning=(
            "Degraded foam ate through the silvered coating of the glass pentaprism (classic Olympus OM-1, "
            "Nikon F/F2 Photomic, Pentax LX flaw), leaving permanent black blotches across the viewfinder."
        ),
        estimated_repair_usd=260.0,
        value_impact_pct=-30.0,
        buyer_action="SKIP unless donor prism is cheap and readily swappable.",
        shop_sources=["Kitamura", "Lemon-sha"],
    ),
    JargonEntry(
        id="cam_lcd_bleed",
        category="cameras",
        jp_phrase="液晶漏れ・表示欠け",
        patterns=["液晶漏れ", "液晶液漏れ", "表示欠け", "セグメント欠け"],
        severity="RED",
        severity_label="Dealbreaker — Compact/AF Body Killer",
        literal_mistranslation="Liquid crystal leak / display chip",
        expert_meaning=(
            "Black bleeding or missing frame-counter LCD segments (notorious on Contax G1/G2, Contax T2/T3, "
            "Ricoh GR1, Nikon F4). Kills premium collector value on luxury point-and-shoots."
        ),
        estimated_repair_usd=340.0,
        value_impact_pct=-36.0,
        buyer_action="AVOID on luxury 90s titanium compacts unless buying for lens conversion.",
        shop_sources=["Map Camera", "Kitamura"],
    ),
    JargonEntry(
        id="cam_flex_cable",
        category="cameras",
        jp_phrase="フレキ断線兆候・レンズ格納不良",
        patterns=["フレキ断線", "レンズ格納不良", "カクカク動作", "沈胴不良"],
        severity="RED",
        severity_label="Dealbreaker — Imminent Brick Risk!",
        literal_mistranslation="Flex wire break / lens retraction defect",
        expert_meaning=(
            "Torn or fatiguing internal ribbon cable on luxury compacts (Contax T2/T3, Konica Hexar, Yashica T4, "
            "Mamiya 7 lenses). 'カクカク動作' (jerky barrel movement) means total electronic bricking is imminent!"
        ),
        estimated_repair_usd=580.0,
        value_impact_pct=-60.0,
        buyer_action="RUN AWAY — ticking time bomb on luxury 35mm compacts.",
        shop_sources=["Kitamura", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="cam_light_seals",
        category="cameras",
        jp_phrase="モルト劣化",
        patterns=["モルト劣化", "モルト加水分解", "モルト要交換", "モルトプレーン劣化"],
        severity="AMBER",
        severity_label="Serviceable — $15 DIY Foam Fix!",
        literal_mistranslation="Malt deterioration",
        expert_meaning=(
            "MISTRANSLATION GOLDMINE: Google Translate says 'Malt deterioration' (from Japanese 'Moltopren' "
            "polyurethane light-seal foam)! Takes 25 minutes with bamboo skewers, isopropyl alcohol, and $8 "
            "pre-cut Aki-Asahi foam to restore to 100% light-tight perfection."
        ),
        estimated_repair_usd=18.0,
        value_impact_pct=0.0,
        buyer_action="EASY FLIP VALUE-ADD — replace light seals yourself in 25 mins and market as 'New Light Seals Installed'!",
        shop_sources=["Kitamura", "Fujiya Camera", "Hard Off"],
    ),
    JargonEntry(
        id="cam_shutter_squeak",
        category="cameras",
        jp_phrase="シャッター鳴き",
        patterns=["シャッター鳴き", "ミラー鳴き"],
        severity="AMBER",
        severity_label="Serviceable — Mirror Damper Lubrication",
        literal_mistranslation="Shutter crying / squealing",
        expert_meaning=(
            "Dry mirror-governor flywheel squeak ('Canon cough' on Canon A-1/AE-1 Program or Nikon SLRs). "
            "Slows mirror return if ignored; $95 tech lubrication fixes it."
        ),
        estimated_repair_usd=95.0,
        value_impact_pct=-10.0,
        buyer_action="Factor light service cost on A-series SLRs.",
        shop_sources=["Kitamura", "Hard Off"],
    ),
    JargonEntry(
        id="cam_slow_shutter_sticky",
        category="cameras",
        jp_phrase="スローシャッター粘り",
        patterns=["スローシャッター粘り", "低速シャッター不良", "スローガバナー粘り", "1秒以下粘り"],
        severity="AMBER",
        severity_label="Serviceable — Escapement CLA Needed",
        literal_mistranslation="Slow shutter stickiness",
        expert_meaning=(
            "1s, 1/2s, and 1/4s mechanical escapement gears are gummed up (common on Compur/Seikosha leaf "
            "shutters in Hasselblad, Rolleiflex, Mamiya RB67/C330). Requires $160–$260 shutter CLA."
        ),
        estimated_repair_usd=195.0,
        value_impact_pct=-15.0,
        buyer_action="Viable if medium-format spread exceeds $500 after $195 CLA.",
        shop_sources=["Map Camera", "Kitamura", "Lemon-sha"],
    ),
    JargonEntry(
        id="cam_thorium_yellow",
        category="cameras",
        jp_phrase="黄変（アトムレンズ）",
        patterns=["黄変あり", "レンズ黄変", "アトムレンズ特有の黄変"],
        severity="AMBER",
        severity_label="Serviceable — UV-Curable Thorium Tint!",
        literal_mistranslation="Yellowing (Atom lens)",
        expert_meaning=(
            "Amber tinting in vintage thorium-oxide glass (Super-Takumar 50/1.4, Canon FD 35/2 Concave). "
            "48 hours under an inexpensive 365nm UV LED lamp clears 95% of the amber cast for $0!"
        ),
        estimated_repair_usd=15.0,
        value_impact_pct=0.0,
        buyer_action="ARBITRAGE GEM — cure under UV lamp at home and sell as 'UV De-Yellowed Clean Copy'.",
        shop_sources=["Kitamura", "Fujiya Camera"],
    ),
    JargonEntry(
        id="cam_filter_dent",
        category="cameras",
        jp_phrase="フィルター枠アタリ・歪み",
        patterns=["フィルター枠歪み", "フィルター装着不可", "鏡筒アタリ", "前枠アタリ"],
        severity="AMBER",
        severity_label="Serviceable — Impact Evidence Warning",
        literal_mistranslation="Filter frame hit / distortion",
        expert_meaning=(
            "Dented filter threads from a knock. Even if straightened with a lens vise ($30), impact shock "
            "can decenter internal floating elements—verify '無限遠・片ボケなし'."
        ),
        estimated_repair_usd=90.0,
        value_impact_pct=-18.0,
        buyer_action="Proceed with caution; dented barrels spook Leica & Zeiss collectors.",
        shop_sources=["Map Camera", "Kitamura"],
    ),
    JargonEntry(
        id="cam_infinity_ok",
        category="cameras",
        jp_phrase="無限遠合致・各部動作良好",
        patterns=["無限遠合致", "各部動作良好", "ピント精度良好", "機能面問題なし"],
        severity="GREEN",
        severity_label="Collector Bonus / Optical Collimation OK",
        literal_mistranslation="Infinity coincidence / each part action good",
        expert_meaning=(
            "Verified optical infinity focus, accurate shutter speeds, and clean mechanical operation on "
            "Japanese shop test bench."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=5.0,
        buyer_action="GREEN LIGHT — ready for immediate collector resale.",
        shop_sources=["Map Camera", "Kitamura", "Fujiya Camera"],
    ),
    JargonEntry(
        id="cam_decentered_optics",
        category="cameras",
        jp_phrase="無限遠出ず・片ボケ・光軸ズレ",
        patterns=["無限遠出ず", "片ボケ", "光軸ズレ"],
        severity="RED",
        severity_label="Dealbreaker — Botched Amateur Disassembly!",
        literal_mistranslation="Infinity does not come out / one-side blur / optical axis shift",
        expert_meaning=(
            "Lens was previously opened by an amateur who missed the multi-start helicoid thread entry point "
            "or knocked an element off-axis. Causes tilted focal plane ('片ボケ')."
        ),
        estimated_repair_usd=350.0,
        value_impact_pct=-45.0,
        buyer_action="HARD PASS — nightmare repair on modern aspherical or floating-element lenses.",
        shop_sources=["Lemon-sha", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="cam_cla_documented",
        category="cameras",
        jp_phrase="専門修理業者にてOH・点検済（修理票付）",
        patterns=["専門修理業者にて", "メーカー点検済", "オーバーホール済", "修理票付属", "点検整備済"],
        severity="GREEN",
        severity_label="Collector Bonus / Fresh Documented CLA!",
        literal_mistranslation="Specialist repair vendor overhaul / repair slip attached",
        expert_meaning=(
            "Includes recent overhaul receipt from Kanto Camera, Leica Japan, or Map Camera's partner lab! "
            "Saves $350–$600 US CLA wait time and adds massive buyer trust on eBay/FredMiranda."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=16.0,
        buyer_action="TOP PRIORITY BUY — include photo of Japanese CLA certificate in US listing!",
        shop_sources=["Map Camera", "Fujiya Camera", "Kitamura"],
    ),
    JargonEntry(
        id="cam_box_hood_kit",
        category="cameras",
        jp_phrase="元箱・純正フード・付属品完備",
        patterns=["元箱付", "純正フード付属", "付属品完備", "元箱・取説付"],
        severity="GREEN",
        severity_label="Collector Bonus / Full Collector Set",
        literal_mistranslation="Original box / genuine hood / accessories complete",
        expert_meaning=(
            "Original serial-matching box + genuine vented hood (Leica/Mamiya/Contax hoods alone trade for "
            "$120–$350 in the US!)."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=14.0,
        buyer_action="STRONG BUY — full-kit sets command 15%–25% higher hammer prices globally.",
        shop_sources=["Map Camera", "Kitamura"],
    ),
    JargonEntry(
        id="cam_bellows_pinhole",
        category="cameras",
        jp_phrase="蛇腹ピンホール・光線漏れ",
        patterns=["蛇腹ピンホール", "蛇腹穴", "光線漏れ", "蛇腹劣化"],
        severity="RED",
        severity_label="Dealbreaker — Bellows Replacement Required",
        literal_mistranslation="Snake belly pinhole / light ray leak",
        expert_meaning=(
            "Pinholes at corner folds of folding medium-format / field cameras (Plaubel Makina 67, Fujifilm GF670, "
            "Mamiya RZ67, Toyo 4x5). Makina/GF670 bellows replacement costs $420–$650."
        ),
        estimated_repair_usd=450.0,
        value_impact_pct=-35.0,
        buyer_action="AVOID on Plaubel Makina 67 & GF670 unless priced $600+ below working comps.",
        shop_sources=["Kitamura", "Lemon-sha"],
    ),
    JargonEntry(
        id="cam_battery_leak",
        category="cameras",
        jp_phrase="電池室液漏れ・緑青腐食",
        patterns=["電池室液漏れ", "電池室腐食", "緑青あり", "接点腐食"],
        severity="RED",
        severity_label="Dealbreaker — Corroded Wiring Harness",
        literal_mistranslation="Battery chamber liquid leak / verdigris corrosion",
        expert_meaning=(
            "Alkaline/mercury battery corrosion often wicks up hidden solder leads behind the bottom plate via "
            "capillary action, causing intermittent electrical death weeks later."
        ),
        estimated_repair_usd=240.0,
        value_impact_pct=-30.0,
        buyer_action="SKIP — unreliable electronics create costly post-sale returns.",
        shop_sources=["Hard Off", "Yahoo Auctions", "Kitamura"],
    ),
    JargonEntry(
        id="cam_low_shutter",
        category="cameras",
        jp_phrase="ショット数少なめ・使用感僅か",
        patterns=["ショット数少", "シャッター回数少", "使用感僅か", "美品クラス"],
        severity="GREEN",
        severity_label="Collector Bonus / Low Actuation Mint",
        literal_mistranslation="Shot number few / feeling of use slight",
        expert_meaning=(
            "Ultra-clean Japanese single-owner camera with minimal shutter actuations and crisp factory leatherette."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=8.0,
        buyer_action="LIST AS 'NEAR MINT (NM+)' — high conversion velocity.",
        shop_sources=["Map Camera", "Kitamura"],
    ),
    JargonEntry(
        id="cam_finder_clear",
        category="cameras",
        jp_phrase="ファインダー内クリア・視認性良好",
        patterns=["ファインダー内クリア", "視認性良好", "ファインダーカビクモリなし"],
        severity="GREEN",
        severity_label="Collector Bonus / Bright Viewfinder",
        literal_mistranslation="Inside finder clear / visibility good",
        expert_meaning=(
            "No viewfinder haze, fungus, or silvering separation—crucial on Leica M, Contax G2, and Mamiya 7."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=6.0,
        buyer_action="GREEN LIGHT — critical optical check passed.",
        shop_sources=["Map Camera", "Fujiya Camera"],
    ),
    JargonEntry(
        id="cam_junk_as_is",
        category="cameras",
        jp_phrase="ジャンク品・難あり現状渡し",
        patterns=["ジャンク品", "難あり品", "部品取り用", "動作未確認ジャンク"],
        severity="RED",
        severity_label="Dealbreaker — As-Is Parts Bin!",
        literal_mistranslation="Junk item / difficulty present current-state handoff",
        expert_meaning=(
            "In specialist shops like Kitamura or Fujiya, '難あり/ジャンク' means a technician ALREADY inspected it "
            "and determined repair exceeds domestic resale margin!"
        ),
        estimated_repair_usd=450.0,
        value_impact_pct=-55.0,
        buyer_action="NEVER GAMBLE on 'untested/junk' from professional Japanese camera chains.",
        shop_sources=["Kitamura", "Fujiya Camera", "Hard Off"],
    ),

    # ======================== WATCHES & HOROLOGY (28) ========================
    JargonEntry(
        id="wtc_daily_rate_35s",
        category="watches",
        jp_phrase="日差+35秒",
        patterns=["日差+35秒", "日差+30秒", "日差+40秒", "日差-35秒", "日差±30秒", "精度やや遅れ"],
        severity="AMBER",
        severity_label="Serviceable — Due for Mechanical Overhaul",
        literal_mistranslation="Daily difference +35 seconds",
        expert_meaning=(
            "Running +35 sec/day on timegrapher—outside COSC (-4/+6s) and vintage spec (±15s). Indicates thickened "
            "escapement oils or magnetized hairspring; budget $450–$750 watchmaker service before offering warranty."
        ),
        estimated_repair_usd=520.0,
        value_impact_pct=-12.0,
        buyer_action="Deduct $520 movement overhaul from max JPY bid.",
        shop_sources=["Jackroad", "Komehyo", "Watchnian"],
    ),
    JargonEntry(
        id="wtc_daily_rate_severe",
        category="watches",
        jp_phrase="日差±60秒以上・振り角低下",
        patterns=["日差+60秒", "日差1分以上", "振り角低下", "片振り大", "止まり症状"],
        severity="RED",
        severity_label="Dealbreaker — Worn Mainspring / Gear Train!",
        literal_mistranslation="Daily difference 60s+ / swing angle drop",
        expert_meaning=(
            "Low balance amplitude (<200°) or >60s/day error signals worn pallet stones, broken mainspring, "
            "or axle pivot wear requiring parts replacement ($750–$1,400 on Swiss chronographs)."
        ),
        estimated_repair_usd=950.0,
        value_impact_pct=-25.0,
        buyer_action="SKIP on chronographs (Cal. 321/861/El Primero) unless priced $1,200+ below comps.",
        shop_sources=["Komehyo", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="wtc_daily_rate_cosc",
        category="watches",
        jp_phrase="日差±5秒以内・タイムグラファー良好",
        patterns=["日差+2秒", "日差+3秒", "日差+4秒", "日差+5秒", "日差±5秒以内", "タイムグラファー良好"],
        severity="GREEN",
        severity_label="Collector Bonus / Strong Amplitude & Rate",
        literal_mistranslation="Daily difference within 5 seconds / timegrapher good",
        expert_meaning=(
            "Chronometer-grade rate stability verified dial-up / crown-down on Witschi timegrapher."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=6.0,
        buyer_action="GREEN LIGHT — healthy movement ready for Chrono24/collector sale.",
        shop_sources=["Jackroad", "Ginza Rasin", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_crystal_chip",
        category="watches",
        jp_phrase="風防欠け",
        patterns=["風防欠け", "ガラス縁欠け", "サファイア欠け", "風防カケ", "ガラスフチ欠け"],
        severity="AMBER",
        severity_label="Serviceable — Sapphire Edge Fleabite",
        literal_mistranslation="Windshield chip",
        expert_meaning=(
            "'風防' (literal: windshield) means watch crystal! A perimeter fleabite on Rolex/Omega sapphire "
            "compromises gasket pressure resistance and costs $280–$550 for a genuine laser-etched OEM crystal + pressure test."
        ),
        estimated_repair_usd=360.0,
        value_impact_pct=-8.0,
        buyer_action="Factor $360 OEM crystal swap—or negotiate hard, as Japanese buyers hate tiny crystal nicks!",
        shop_sources=["Komehyo", "Watchnian", "Jackroad"],
    ),
    JargonEntry(
        id="wtc_acrylic_swirls",
        category="watches",
        jp_phrase="プラ風防小傷（研磨可能）",
        patterns=["プラ風防小傷", "プラスチック風防スレ", "ヘサライト風防スレ"],
        severity="GREEN",
        severity_label="Collector Bonus / $8 PolyWatch Fix!",
        literal_mistranslation="Plastic windshield small scratch",
        expert_meaning=(
            "Surface hairlines on original vintage Hesalite / Tropic acrylic crystal (Speedmaster 145.022, "
            "Submariner 5513, Datejust 1601). Buffs to optical clarity in 3 minutes with $8 PolyWatch while preserving OEM dome!"
        ),
        estimated_repair_usd=8.0,
        value_impact_pct=3.0,
        buyer_action="INSTANT VALUE-ADD — never replace an original vintage Tropic/Ω-logo acrylic crystal!",
        shop_sources=["Jackroad", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_tritium_patina",
        category="watches",
        jp_phrase="夜光トリチウム焼け",
        patterns=["夜光トリチウム焼け", "トリチウム焼け", "オールトリチウム", "クリームパティーナ", "アイボリー焼け"],
        severity="GREEN",
        severity_label="Collector Premium! (+15% to +35% Value)",
        literal_mistranslation="Night light tritium burn / scorch",
        expert_meaning=(
            "ULTIMATE COLLECTOR SIGNAL: Google Translate says 'burnt night light', sounding broken! "
            "In horology, matching pumpkin/ivory/warm-cream 'T<25' tritium plots & hands ('オールトリチウム') "
            "on neo-vintage Rolex (14060, 16710, 16570), Tudor Submariners, and Speedmasters command +15% to +35% premiums in the US!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=22.0,
        buyer_action="HIGH-CONVICTION BUY — Nakano/Komehyo often price tritium equal to Luminova!",
        shop_sources=["Jackroad", "Komehyo", "Ginza Rasin", "Watchnian"],
    ),
    JargonEntry(
        id="wtc_service_luminova",
        category="watches",
        jp_phrase="ルミノバ交換針・サービスダイアル",
        patterns=["ルミノバ交換針", "トリチウム一部交換", "サービスダイアル", "メーカー交換文字盤", "針交換歴"],
        severity="AMBER",
        severity_label="Serviceable — Hurts Vintage Purist Value",
        literal_mistranslation="Luminova exchanged hands / service dial",
        expert_meaning=(
            "Factory service replaced original tritium hands/dial with glowing Super-LumiNova ('Swiss' only dial). "
            "Great waterproof daily wearer, but trades 20%–30% below all-original tritium examples among US collectors."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-22.0,
        buyer_action="Comp against 'Service Dial/Hands' sold listings only—never against original patina comps!",
        shop_sources=["Jackroad", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_aftermarket_bracelet",
        category="watches",
        jp_phrase="社外ブレス",
        patterns=["社外ブレス", "社外ベルト", "社外革ベルト", "社外尾錠", "ブレス社外品"],
        severity="AMBER",
        severity_label="Serviceable — Deduct Missing OEM Bracelet!",
        literal_mistranslation="Outside-company bracelet",
        expert_meaning=(
            "Fitted with a generic/aftermarket strap or bracelet instead of factory OEM bracelet. "
            "Sourcing a period-correct Rolex Oyster 78360/93150 or Omega 1171 bracelet alone costs $850–$1,800!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-18.0,
        buyer_action="Comp strictly as 'Head Only' in US market ($900–$1,600 below bracelet examples).",
        shop_sources=["Komehyo", "Jackroad", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="wtc_oem_bracelet_match",
        category="watches",
        jp_phrase="純正ブレス（クラスプコード一致・フルコマ）",
        patterns=["純正ブレス", "クラスプコード一致", "フラッシュフィット一致", "フルコマ"],
        severity="GREEN",
        severity_label="Collector Bonus / Period-Correct Bracelet",
        literal_mistranslation="Genuine bracelet (clasp code match / full links)",
        expert_meaning=(
            "Includes period-matching factory bracelet, correct end-links ('フラッシュフィット'), and full link count—huge liquidity boost."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=12.0,
        buyer_action="STRONG BUY — full-link OEM bracelet maximizes US resale price.",
        shop_sources=["Jackroad", "Ginza Rasin", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_oh_unknown",
        category="watches",
        jp_phrase="OH歴不明",
        patterns=["OH歴不明", "オーバーホール歴不明", "メンテナンス歴不明"],
        severity="AMBER",
        severity_label="Serviceable — Unknown Service History",
        literal_mistranslation="OH history unknown",
        expert_meaning=(
            "'OH' = Overhaul. Previous owner brought no service papers. Check accompanying '日差' (daily rate): "
            "if within ±8s/day, movement is healthy; if >20s/day, hold a $450 service reserve."
        ),
        estimated_repair_usd=250.0,
        value_impact_pct=-6.0,
        buyer_action="Cross-check timegrapher daily rate before deciding whether immediate CLA is needed.",
        shop_sources=["Komehyo", "Watchnian", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="wtc_oh_fresh",
        category="watches",
        jp_phrase="提携工房OH済・メーカーコンプリート済",
        patterns=["提携工房にてOH済", "当社提携工房にてオーバーホール", "メーカーOH済", "コンプリートサービス済", "分解掃除済"],
        severity="GREEN",
        severity_label="Collector Bonus / Freshly Overhauled!",
        literal_mistranslation="Partner workshop OH finished / maker complete finished",
        expert_meaning=(
            "Major Tokyo dealers (Jackroad, Ginza Rasin, Komehyo) overhaul movements in-house BEFORE listing! "
            "Saves you $550–$900 and 12 weeks at a US watchmaker."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=14.0,
        buyer_action="TURNKEY HIGH-MARGIN FLIP — highlight recent Tokyo horological overhaul in listing.",
        shop_sources=["Jackroad", "Ginza Rasin", "Komehyo", "Watchnian"],
    ),
    JargonEntry(
        id="wtc_redial_killer",
        category="watches",
        jp_phrase="リダン文字盤",
        patterns=["リダン文字盤", "リダンダイアル", "文字盤書き換え", "リプリント文字盤", "リダンあり"],
        severity="RED",
        severity_label="Dealbreaker Defect — VALUE KILLER!",
        literal_mistranslation="Redone dial / rewritten dial",
        expert_meaning=(
            "FATAL COLLECTOR VALUE KILLER: 'リダン' = Redial (repainted/reprinted dial face). Destroys 45%–65% "
            "of collector value on vintage Omega Pie-Pan Constellations, Rolex Oyster Perpetuals, Grand Seiko 44GS/61GS, "
            "and vintage chronographs—serious collectors will not touch redials at any price!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-55.0,
        buyer_action="DO NOT BUY — dead inventory in serious US/EU vintage watch circles.",
        shop_sources=["Jackroad", "Komehyo", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="wtc_unpolished_sharp",
        category="watches",
        jp_phrase="ノンポリッシュ・ラグエッジ立ち良好",
        patterns=["ノンポリッシュ", "ケース痩せなし", "ラグエッジ良好", "オリジナルプロポーション"],
        severity="GREEN",
        severity_label="Collector Premium! Razor-Sharp Factory Chamfers",
        literal_mistranslation="Non-polish / lug edge standing good",
        expert_meaning=(
            "Unpolished case retaining factory lug chamfers/bevels (or Grand Seiko Zaratsu planes). "
            "Whereas Japanese retail often buffs watches shiny, 'ノンポリッシュ' pieces command 20%–35% premiums in New York/Geneva!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=24.0,
        buyer_action="RARE FIND — photograph lug bevels with macro lens for maximum US premium!",
        shop_sources=["Jackroad", "Shellman", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_overpolished_lugs",
        category="watches",
        jp_phrase="ケース痩せ（ポリッシュ過多）",
        patterns=["ケース痩せ", "ポリッシュ過多", "ラグ痩せ", "バネ棒穴貫通近い"],
        severity="RED",
        severity_label="Dealbreaker — Melted / Over-Polished Lugs",
        literal_mistranslation="Case thinning (polish excessive)",
        expert_meaning=(
            "Repeated wheel buffing has rounded away factory bevels, thinned asymmetrical lugs, or exposed "
            "spring-bar tips through lug holes. Requires $1,200+ laser-welding restoration to recover geometry."
        ),
        estimated_repair_usd=900.0,
        value_impact_pct=-32.0,
        buyer_action="AVOID on 4- and 5-digit Rolex/Audemars Piguet/Grand Seiko.",
        shop_sources=["Komehyo", "Watchnian"],
    ),
    JargonEntry(
        id="wtc_box_papers",
        category="watches",
        jp_phrase="国際保証書（ギャランティ）・純正BOX付属",
        patterns=["ギャランティ付属", "国際保証書付属", "保証書（ギャランティ）", "箱・保証書付"],
        severity="GREEN",
        severity_label="Collector Bonus / Full Box & Papers!",
        literal_mistranslation="International warranty (guarantee) / genuine box attached",
        expert_meaning=(
            "Original punched papers / warranty card + box ('Full Set'). Adds +18% to +30% instant resale "
            "premium and dramatically accelerates Chrono24/eBay Authenticity Guarantee velocity."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=20.0,
        buyer_action="PRIORITY ARBITRAGE TARGET — Japanese 'Full Sets' are notoriously immaculate.",
        shop_sources=["Jackroad", "Ginza Rasin", "Komehyo", "Watchnian"],
    ),
    JargonEntry(
        id="wtc_bracelet_stretch",
        category="watches",
        jp_phrase="ブレス伸び大",
        patterns=["ブレス伸び大", "ブレスヨレ大", "ジュビリーブレス伸び"],
        severity="AMBER",
        severity_label="Serviceable — Worn Bracelet Pins",
        literal_mistranslation="Bracelet stretch large",
        expert_meaning=(
            "Significant sag in folded-link Jubilee or Oyster bracelet pins (common on Datejust 1601/16233). "
            "Rolliworks/Hong Kong bracelet re-pinning costs ~$350–$550."
        ),
        estimated_repair_usd=420.0,
        value_impact_pct=-10.0,
        buyer_action="Factor $420 bracelet rebuild or price slightly below tight-bracelet comps.",
        shop_sources=["Komehyo", "Watchnian"],
    ),
    JargonEntry(
        id="wtc_crown_tube",
        category="watches",
        jp_phrase="リューズねじ込み不良・チューブ摩耗",
        patterns=["リューズねじ込み不良", "ねじ込み浅い", "チューブ摩耗", "リューズ空回り"],
        severity="RED",
        severity_label="Dealbreaker — Stripped Screw-Down Crown",
        literal_mistranslation="Crown screwing defect / tube wear",
        expert_meaning=(
            "Stripped Triplock/Twinlock case tube threads—zero water resistance and $350–$650 OEM crown + case tube repair."
        ),
        estimated_repair_usd=480.0,
        value_impact_pct=-22.0,
        buyer_action="SKIP unless already factoring full case tube + overhaul.",
        shop_sources=["Komehyo", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="wtc_chrono_reset",
        category="watches",
        jp_phrase="クロノグラフ帰零不良・プッシャー固着",
        patterns=["帰零不良", "ゼロリセット不良", "クロノグラフ不動", "プッシャー固着"],
        severity="RED",
        severity_label="Dealbreaker — Broken Chrono Hammer/Heart Cam",
        literal_mistranslation="Chronograph return-to-zero defect / pusher stuck",
        expert_meaning=(
            "Sweep chrono hand fails to snap back to 12:00 or slips on heart cam. Chronograph servicing "
            "runs $750–$1,300+ in the US."
        ),
        estimated_repair_usd=880.0,
        value_impact_pct=-30.0,
        buyer_action="HARD PASS — vintage chronograph parts are scarce and expensive.",
        shop_sources=["Jackroad", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="wtc_moisture_dial",
        category="watches",
        jp_phrase="文字盤腐食・水入り跡・針サビ",
        patterns=["文字盤腐食", "水入り跡", "針サビ大", "文字盤シミ大"],
        severity="RED",
        severity_label="Dealbreaker — Moisture Intrusion Damage",
        literal_mistranslation="Dial corrosion / water entry trace / hand rust",
        expert_meaning=(
            "Past moisture ingress oxidized dial lacquer and hands—almost always accompanied by hidden rust "
            "under the keyless works (setting lever/yoke) beneath the dial."
        ),
        estimated_repair_usd=720.0,
        value_impact_pct=-40.0,
        buyer_action="DO NOT BUY — hidden keyless-works rust turns cheap watches into money pits.",
        shop_sources=["Komehyo", "Yahoo Auctions"],
    ),
    JargonEntry(
        id="wtc_tropical_spider",
        category="watches",
        jp_phrase="トロピカル変化・スパイダーダイアル",
        patterns=["トロピカルダイアル", "ブラウン変化", "スパイダーダイアル"],
        severity="GREEN",
        severity_label="Collector Niche Premium! Natural Aging",
        literal_mistranslation="Tropical change / spider dial",
        expert_meaning=(
            "Even chocolate-brown UV dial shift ('Tropical') or 1980s Rolex gloss crazing ('Spider dial'). "
            "Often graded down as 'damage' by conservative Japanese pawn chains while prized by Western vintage specialists!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=18.0,
        buyer_action="INSPECT EVENNESS — uniform chocolate tropical dials carry massive US upside.",
        shop_sources=["Jackroad", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_quickset_fault",
        category="watches",
        jp_phrase="カレンダー早送り不良",
        patterns=["カレンダー早送り不良", "日付送り不良", "デイト切替不良"],
        severity="AMBER",
        severity_label="Serviceable — Broken Quickset Date Wheel",
        literal_mistranslation="Calendar fast-forward defect",
        expert_meaning=(
            "Someone changed the date in the 9 PM–3 AM danger zone, shearing teeth off the quickset corrector "
            "wheel ($280–$450 fix on ETA/Seiko/Rolex calibers)."
        ),
        estimated_repair_usd=360.0,
        value_impact_pct=-15.0,
        buyer_action="Deduct $360 quickset wheel service from offer.",
        shop_sources=["Komehyo", "Hard Off"],
    ),
    JargonEntry(
        id="wtc_rotor_noise",
        category="watches",
        jp_phrase="ローター芯摩耗・異音あり",
        patterns=["ローター異音", "ローターガタつき", "ローター擦れ"],
        severity="AMBER",
        severity_label="Serviceable — Worn Rotor Axle",
        literal_mistranslation="Rotor core wear / strange sound",
        expert_meaning=(
            "Worn oscillating weight axle letting rotor rub bridges/caseback (common on Rolex Cal. 1570/3035/3135), "
            "leaving metal shavings inside if not replaced ($380 axle + service)."
        ),
        estimated_repair_usd=420.0,
        value_impact_pct=-14.0,
        buyer_action="Service before wearing/selling so metal dust doesn't foul gear train.",
        shop_sources=["Jackroad", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_bezel_pip",
        category="watches",
        jp_phrase="ルミナスポイント欠落・ベゼル固着",
        patterns=["ルミナスポイント欠落", "夜光パール欠損", "ベゼル回転固着"],
        severity="AMBER",
        severity_label="Serviceable — Missing Dive Pip",
        literal_mistranslation="Luminous point missing / bezel stuck",
        expert_meaning=(
            "Missing 12 o'clock tritium pearl on dive bezel insert ($120–$280 period-correct tritium pearl replacement)."
        ),
        estimated_repair_usd=190.0,
        value_impact_pct=-7.0,
        buyer_action="Easy fix with specialist vintage pearl restorer.",
        shop_sources=["Jackroad", "Watchnian"],
    ),
    JargonEntry(
        id="wtc_gs_medallion_ok",
        category="watches",
        jp_phrase="裏蓋メダリオン残存良好（GS/KS）",
        patterns=["メダリオン良好", "獅子メダリオン残存", "メダリオン綺麗"],
        severity="GREEN",
        severity_label="Collector Bonus / Crisp Gold Medallion!",
        literal_mistranslation="Caseback medallion survival good",
        expert_meaning=(
            "Intact solid gold Lion/GS/KS caseback medallion on vintage 1960s–70s Grand Seiko & King Seiko "
            "(45GS, 61GS, 56GS). Crucial determinant of $1,800+ US collector grade vs $800 beater!"
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=16.0,
        buyer_action="STRONG BUY on vintage Grand Seiko — protect medallion with caseback sticker immediately.",
        shop_sources=["Jackroad", "Komehyo", "Sweetroad"],
    ),
    JargonEntry(
        id="wtc_gs_medallion_missing",
        category="watches",
        jp_phrase="裏蓋メダリオン欠損",
        patterns=["メダリオン欠損", "メダリオン剥がれ", "メダリオン欠品"],
        severity="RED",
        severity_label="Dealbreaker — Missing Gold Medallion",
        literal_mistranslation="Caseback medallion missing",
        expert_meaning=(
            "Corroded/missing gold medallion on vintage Grand Seiko/King Seiko/Constellation slashes collector "
            "demand and resale price by 35%–45%."
        ),
        estimated_repair_usd=350.0,
        value_impact_pct=-38.0,
        buyer_action="SKIP — sourcing authentic OEM gold medallions is nearly impossible.",
        shop_sources=["Yahoo Auctions", "Hard Off"],
    ),
    JargonEntry(
        id="wtc_aftermarket_diamonds",
        category="watches",
        jp_phrase="アフターダイヤ・社外ベゼル（改造品）",
        patterns=["アフターダイヤ", "社外ベゼル", "カスタム文字盤"],
        severity="RED",
        severity_label="Dealbreaker — Fails eBay/Chrono24 Auth!",
        literal_mistranslation="After diamond / outside bezel (modified)",
        expert_meaning=(
            "Custom drilled aftermarket diamond setting or non-OEM bezel. Automatically rejected byメーカー service "
            "centers and flagged under eBay Authenticity Guarantee if listed as factory spec."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=-48.0,
        buyer_action="AVOID — severe liquidity and authentication headaches.",
        shop_sources=["Watchnian", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_quartz_circuit_leak",
        category="watches",
        jp_phrase="電池液漏れ跡・回路不良",
        patterns=["回路不良", "コイル断線", "電池液漏れ跡"],
        severity="RED",
        severity_label="Dealbreaker — Dead Vintage Electronic Module",
        literal_mistranslation="Circuit defect / coil break / battery leak trace",
        expert_meaning=(
            "Dead quartz stepping coil or corroded PCB on high-grade vintage quartz (Grand Seiko 9F, Oysterquartz 5035, "
            "Omega Marine Chronometer). Donor circuits cost $450–$1,100."
        ),
        estimated_repair_usd=650.0,
        value_impact_pct=-45.0,
        buyer_action="HARD PASS — never buy dead vintage luxury quartz.",
        shop_sources=["Yahoo Auctions", "Komehyo"],
    ),
    JargonEntry(
        id="wtc_waterproof_pass",
        category="watches",
        jp_phrase="防水検査合格・パッキン交換済",
        patterns=["防水検査済", "パッキン交換済", "気密テスト合格"],
        severity="GREEN",
        severity_label="Collector Bonus / Pressure Tested!",
        literal_mistranslation="Waterproof inspection passed / packing exchanged",
        expert_meaning=(
            "Fresh caseback/crown gaskets installed and dry vacuum/pressure test passed—protects movement from humidity."
        ),
        estimated_repair_usd=0.0,
        value_impact_pct=5.0,
        buyer_action="GREEN LIGHT — confidence booster for US buyer listing description.",
        shop_sources=["Jackroad", "Ginza Rasin", "Komehyo"],
    ),
]


# ---------------------------------------------------------------------------
# Post-August-2025 US De Minimis Repeal Tariff, HTS & Brokerage Schedules
# ---------------------------------------------------------------------------
HTS_SCHEDULES: dict[str, dict[str, Any]] = {
    "HTS_9207_ELECTRIC": {
        "code": "9207.90.00.40",
        "category": "guitars",
        "label": "HTS 9207.90.00.40 — Electric Guitars & Fretted Basses",
        "mfn_duty_pct": 5.0,
        "specific_fee_usd": 0.0,
        "default_shipping_usd": 185.0,
        "worksheet_lines": 1,
        "compliance_note": "Standard single-line CBP HTS entry; confirm no CITES Appendix I Brazilian Rosewood.",
    },
    "HTS_9202_ACOUSTIC": {
        "code": "9202.90.40.00",
        "category": "guitars",
        "label": "HTS 9202.90.40.00 — Acoustic Guitars (Non-Electric)",
        "mfn_duty_pct": 4.5,
        "specific_fee_usd": 0.0,
        "default_shipping_usd": 215.0,
        "worksheet_lines": 1,
        "compliance_note": "Lacey Act plant-species declaration recommended for solid-wood vintage acoustics.",
    },
    "HTS_9006_CAMERA": {
        "code": "9006.51.00 / 8525.89",
        "category": "cameras",
        "label": "HTS 9006.51 / 8525.89 — 35mm, Rangefinder, Medium Format & Digital Bodies",
        "mfn_duty_pct": 0.0,
        "specific_fee_usd": 0.0,
        "default_shipping_usd": 55.0,
        "worksheet_lines": 1,
        "compliance_note": "0% MFN base rate, BUT post-Aug-2025 Country-of-Origin reciprocal tariff STILL applies!",
    },
    "HTS_9002_LENS": {
        "code": "9002.11.90.00",
        "category": "cameras",
        "label": "HTS 9002.11.90.00 — Mounted Photographic Objective Lenses",
        "mfn_duty_pct": 2.3,
        "specific_fee_usd": 0.0,
        "default_shipping_usd": 48.0,
        "worksheet_lines": 1,
        "compliance_note": "2.3% MFN base coordinated with Country-of-Origin reciprocal tariff schedule.",
    },
    "HTS_9102_WATCH_STEEL": {
        "code": "9102.21 / 9102.11",
        "category": "watches",
        "label": "HTS 9102.21 / 9102.11 — Mechanical/Quartz Wristwatches (Steel / Titanium)",
        "mfn_duty_pct": 5.8,
        "specific_fee_usd": 1.53,
        "default_shipping_usd": 68.0,
        "worksheet_lines": 4,
        "compliance_note": "Requires 4-part US Customs Watch Worksheet (Movement, Case, Strap/Bracelet, Battery).",
    },
    "HTS_9101_WATCH_PRECIOUS": {
        "code": "9101.21 / 9101.11",
        "category": "watches",
        "label": "HTS 9101.21 / 9101.11 — Wristwatches in Solid 18k Gold / Platinum Case",
        "mfn_duty_pct": 4.4,
        "specific_fee_usd": 2.15,
        "default_shipping_usd": 98.0,
        "worksheet_lines": 4,
        "compliance_note": "Precious metal case classification + mandatory 4-line CBP Watch Breakdown Worksheet.",
    },
}

ORIGIN_PROFILES: dict[str, dict[str, Any]] = {
    "JP": {
        "code": "JP",
        "label": "Japan Origin (MIJ Fender / Mamiya / Grand Seiko)",
        "mode": "reciprocal_floor",
        "reciprocal_pct": 15.0,
        "stack_mfn": False,
        "mpf_exempt": False,
        "explanation": (
            "Post-Aug-2025 De Minimis Repeal + US-Japan Trade Framework: $800 duty-free exemption is GONE. "
            "Japanese-origin items pay max(15.0% reciprocal baseline, MFN HTS rate) from $1 upward."
        ),
    },
    "US_RETURNED": {
        "code": "US_RETURNED",
        "label": "USA Origin Returned (HTS 9801.00.10 — Vintage Gibson / Fender USA / Martin)",
        "mode": "us_goods_returned",
        "reciprocal_pct": 0.0,
        "stack_mfn": False,
        "mpf_exempt": True,
        "explanation": (
            "DEALER SECRET WEAPON: US-made guitars shipped back from Japan qualify for 0% duty & MPF exemption "
            "under HTS 9801.00.10 WITH Foreign Shipper Declaration + CBP Form 3311 (carrier brokerage still applies)."
        ),
    },
    "CH": {
        "code": "CH",
        "label": "Switzerland Origin (Rolex / Omega / Zenith / IWC shipped from Japan)",
        "mode": "stacked_reciprocal",
        "reciprocal_pct": 15.0,
        "stack_mfn": True,
        "mpf_exempt": False,
        "explanation": (
            "CRITICAL ORIGIN RULE: US Customs taxes Country of Manufacture (Switzerland), NOT Country of Export (Japan)! "
            "Applies Swiss CoO tariff + HTS 9101/9102 4-part watch duty."
        ),
    },
    "DE": {
        "code": "DE",
        "label": "Germany / EU Origin (Leica Wetzlar / Carl Zeiss shipped from Japan)",
        "mode": "reciprocal_floor",
        "reciprocal_pct": 15.0,
        "stack_mfn": False,
        "mpf_exempt": False,
        "explanation": (
            "German-manufactured Leica bodies & lenses imported from Tokyo face EU Country-of-Origin "
            "15.0% reciprocal tariff floor under US CBP rules."
        ),
    },
    "CN": {
        "code": "CN",
        "label": "China Origin (Modern CN-built gear bought on JP sites)",
        "mode": "stacked_reciprocal",
        "reciprocal_pct": 37.5,
        "stack_mfn": True,
        "mpf_exempt": False,
        "explanation": (
            "TRAP WARNING: Buying a Chinese-made guitar or lens from a Tokyo shop STILL triggers full US Section 301 "
            "+ IEEPA China tariffs (~37.5% + MFN HTS duty) with zero $800 de minimis shield!"
        ),
    },
}

CARRIER_PROFILES: dict[str, dict[str, Any]] = {
    "DHL_EXPRESS": {
        "code": "DHL_EXPRESS",
        "label": "DHL Express Worldwide (DDP / Duty-On-Delivery)",
        "disbursement_min_usd": 17.00,
        "disbursement_pct_of_duty": 2.0,
        "multiline_hts_fee_usd": 5.00,
        "flat_clearance_usd": 0.0,
    },
    "FEDEX_PRIORITY": {
        "code": "FEDEX_PRIORITY",
        "label": "FedEx International Priority",
        "disbursement_min_usd": 14.00,
        "disbursement_pct_of_duty": 2.5,
        "multiline_hts_fee_usd": 4.50,
        "flat_clearance_usd": 0.0,
    },
    "UPS_SAVER": {
        "code": "UPS_SAVER",
        "label": "UPS Worldwide Saver",
        "disbursement_min_usd": 16.00,
        "disbursement_pct_of_duty": 2.0,
        "multiline_hts_fee_usd": 5.00,
        "flat_clearance_usd": 12.00,
    },
    "EMS_POSTAL_DDP": {
        "code": "EMS_POSTAL_DDP",
        "label": "Japan Post EMS -> USPS (Post-Aug-2025 Postal DDP)",
        "disbursement_min_usd": 18.00,
        "disbursement_pct_of_duty": 3.0,
        "multiline_hts_fee_usd": 0.0,
        "flat_clearance_usd": 0.0,
    },
}

MARKETPLACE_PROFILES: dict[str, dict[str, Any]] = {
    "EBAY_US": {
        "code": "EBAY_US",
        "label": "eBay US Managed Payments (13.25% + $0.40)",
        "fee_pct": 13.25,
        "fixed_fee_usd": 0.40,
    },
    "REVERB_US": {
        "code": "REVERB_US",
        "label": "Reverb Preferred Seller (8.19% + $0.49)",
        "fee_pct": 8.19,
        "fixed_fee_usd": 0.49,
    },
    "CHRONO24_US": {
        "code": "CHRONO24_US",
        "label": "Chrono24 Escrow Seller (6.50%)",
        "fee_pct": 6.50,
        "fixed_fee_usd": 0.00,
    },
    "DIRECT_WIRE": {
        "code": "DIRECT_WIRE",
        "label": "Direct Collector / Forum / Stripe (2.90% + $0.30)",
        "fee_pct": 2.90,
        "fixed_fee_usd": 0.30,
    },
}


# ---------------------------------------------------------------------------
# Dynamic Numeric Spec Extractors + Jargon Decoder
# ---------------------------------------------------------------------------
def _extract_numeric_insights(raw_text: str) -> list[dict[str, Any]]:
    """Extracts structured measurements (weight kg/lbs, watch daily rate, fret %) from raw JP text."""
    insights: list[dict[str, Any]] = []

    # 1. Guitar weight in kg -> lbs
    weight_match = re.search(r"(?:重量|ウエイト|ウェイト|約)\s*[:：]?\s*([2-5]\.\d{1,2})\s*kg", raw_text, flags=re.IGNORECASE)
    if not weight_match:
        weight_match = re.search(r"([2-5]\.\d{1,2})\s*kg", raw_text, flags=re.IGNORECASE)
    if weight_match:
        kg = float(weight_match.group(1))
        lbs = round(kg * 2.20462, 2)
        if kg <= 3.95:
            sev = "GREEN"
            note = f"Featherweight / Ideal Resonance: {kg:.2f} kg ({lbs:.2f} lbs) — commands fast US sell-through."
        elif kg <= 4.45:
            sev = "GREEN"
            note = f"Standard Balanced Weight: {kg:.2f} kg ({lbs:.2f} lbs)."
        else:
            sev = "AMBER"
            note = f"Heavy Solid-Body Weight: {kg:.2f} kg ({lbs:.2f} lbs) — disclose exact lbs/oz upfront."
        insights.append(
            {
                "metric": "Instrument Weight",
                "matched_text": weight_match.group(0),
                "value_parsed": f"{kg:.2f} kg ({lbs:.2f} lbs)",
                "severity": sev,
                "note": note,
            }
        )

    # 2. Watch daily rate in sec/day
    rate_match = re.search(r"日差\s*[:：]?\s*(?:約|平置き)?\s*([+\-±]?\s*\d{1,3})\s*秒", raw_text)
    if rate_match:
        raw_val = rate_match.group(1).replace("±", "").replace(" ", "")
        sec = abs(int(raw_val))
        if sec <= 8:
            sev = "GREEN"
            note = f"Healthy Timegrapher Rate ({rate_match.group(0)}) — within strong mechanical tolerance."
        elif sec <= 25:
            sev = "AMBER"
            note = f"Moderate Rate Drift ({rate_match.group(0)}) — wearable, monitor amplitude."
        elif sec <= 50:
            sev = "AMBER"
            note = f"Elevated Drift ({rate_match.group(0)}) — movement due for $450–$650 overhaul."
        else:
            sev = "RED"
            note = f"Severe Timekeeping Fault ({rate_match.group(0)}) — immediate watchmaker overhaul mandatory."
        insights.append(
            {
                "metric": "Timegrapher Daily Rate",
                "matched_text": rate_match.group(0),
                "value_parsed": f"{rate_match.group(1).strip()} sec/day",
                "severity": sev,
                "note": note,
            }
        )

    # 3. Camera shutter count
    shutter_match = re.search(r"(?:ショット数|シャッター回数)\s*[:：]?\s*(?:約)?\s*([\d,]+)\s*(?:回|ショット)?", raw_text)
    if shutter_match:
        shots = int(shutter_match.group(1).replace(",", ""))
        sev = "GREEN" if shots < 15000 else ("AMBER" if shots < 80000 else "RED")
        insights.append(
            {
                "metric": "Shutter Actuations",
                "matched_text": shutter_match.group(0),
                "value_parsed": f"{shots:,} actuations",
                "severity": sev,
                "note": f"Verified shutter counter: {shots:,} cycles.",
            }
        )

    return insights


def decode_listing_text(raw_text: str, preferred_category: str | None = None) -> dict[str, Any]:
    """Scans raw Japanese specialist listing text and returns matched spans, scores, and repair estimates."""
    text = raw_text or ""
    matched_entries: list[dict[str, Any]] = []
    spans: list[dict[str, Any]] = []
    seen_entry_ids: set[str] = set()

    # Collect all candidate matches across dictionary entries; prefer longer substring matches first
    candidate_patterns: list[tuple[int, str, JargonEntry]] = []
    for entry in JARGON_DICTIONARY:
        for pat in entry.patterns:
            candidate_patterns.append((len(pat), pat, entry))
    candidate_patterns.sort(key=lambda item: item[0], reverse=True)

    occupied = [False] * len(text)

    for pat_len, pat, entry in candidate_patterns:
        start_idx = 0
        while True:
            idx = text.find(pat, start_idx)
            if idx == -1:
                break
            end_idx = idx + pat_len
            if not any(occupied[idx:end_idx]):
                for pos in range(idx, end_idx):
                    occupied[pos] = True
                spans.append(
                    {
                        "start": idx,
                        "end": end_idx,
                        "matched_text": text[idx:end_idx],
                        "entry_id": entry.id,
                        "jp_phrase": entry.jp_phrase,
                        "category": entry.category,
                        "severity": entry.severity,
                        "severity_label": entry.severity_label,
                        "literal_mistranslation": entry.literal_mistranslation,
                        "expert_meaning": entry.expert_meaning,
                        "estimated_repair_usd": entry.estimated_repair_usd,
                        "value_impact_pct": entry.value_impact_pct,
                        "buyer_action": entry.buyer_action,
                    }
                )
                if entry.id not in seen_entry_ids:
                    seen_entry_ids.add(entry.id)
                    matched_entries.append(asdict(entry) | {"matched_text": text[idx:end_idx]})
            start_idx = idx + 1

    spans.sort(key=lambda s: s["start"])
    numeric_insights = _extract_numeric_insights(text)

    green_count = sum(1 for m in matched_entries if m["severity"] == "GREEN")
    amber_count = sum(1 for m in matched_entries if m["severity"] == "AMBER")
    red_count = sum(1 for m in matched_entries if m["severity"] == "RED")

    # Compute Condition Confidence & Risk Score (0-100, where 100 is immaculate collector grade)
    condition_score = 78
    for m in matched_entries:
        if m["severity"] == "GREEN":
            condition_score += 7
        elif m["severity"] == "AMBER":
            condition_score -= 9
        elif m["severity"] == "RED":
            condition_score -= 36
    condition_score = max(5, min(99, condition_score))

    estimated_total_repair_usd = round(sum(float(m["estimated_repair_usd"]) for m in matched_entries), 2)
    net_value_impact_pct = round(sum(float(m["value_impact_pct"]) for m in matched_entries), 1)

    # Infer category if not explicitly provided
    category_votes: dict[str, int] = {"guitars": 0, "cameras": 0, "watches": 0}
    for m in matched_entries:
        category_votes[m["category"]] = category_votes.get(m["category"], 0) + 1
    inferred_category = preferred_category or max(category_votes, key=lambda k: category_votes[k])
    if sum(category_votes.values()) == 0 and preferred_category:
        inferred_category = preferred_category

    if red_count > 0:
        condition_verdict = "DEALBREAKER_DETECTED"
        condition_headline = f"STOP — {red_count} Critical Dealbreaker Defect(s) Detected!"
    elif amber_count > 0 and green_count > 0:
        condition_verdict = "SERVICEABLE_WITH_UPSIDE"
        condition_headline = f"Collector Upside ({green_count} Bonus) + {amber_count} Serviceable Note(s)"
    elif amber_count > 0:
        condition_verdict = "SERVICEABLE_BENCH_CHECK"
        condition_headline = f"Serviceable Condition — Factor ~${estimated_total_repair_usd:,.0f} Bench/CLA Reserve"
    elif green_count > 0:
        condition_verdict = "COLLECTOR_GRADE_GEM"
        condition_headline = f"Collector-Grade Signal — {green_count} Positive Specialist Markers!"
    else:
        condition_verdict = "NEUTRAL_NO_FLAGS"
        condition_headline = "No Specialist Risk Jargon Detected — Request Detailed Bench Photos"

    return {
        "inferred_category": inferred_category,
        "condition_score": condition_score,
        "condition_verdict": condition_verdict,
        "condition_headline": condition_headline,
        "counts": {"GREEN": green_count, "AMBER": amber_count, "RED": red_count},
        "estimated_total_repair_usd": estimated_total_repair_usd,
        "net_value_impact_pct": net_value_impact_pct,
        "matched_entries": matched_entries,
        "spans": spans,
        "numeric_insights": numeric_insights,
    }


# ---------------------------------------------------------------------------
# Post-Aug-2025 US De Minimis Repeal DDP Landed-Margin Calculator
# ---------------------------------------------------------------------------
def build_ebay_sold_comps_url(
    search_query: str,
    campid: str = DEFAULT_EPN_CAMPID,
    customid: str = "jvault-decoder",
) -> str:
    """Generates an authentic eBay Partner Network (ePN) Sold & Completed Comps URL."""
    cleaned_query = (search_query or "Japan Vintage").strip()
    clean_campid = (campid or DEFAULT_EPN_CAMPID).strip()
    params = [
        ("_nkw", cleaned_query),
        ("LH_Sold", "1"),
        ("LH_Complete", "1"),
        ("_sop", "13"),  # Ended recently
        ("mkcid", "1"),
        ("mkrid", "711-53200-19255-0"),
        ("siteid", "0"),
        ("campid", clean_campid),
        ("customid", customid),
        ("toolid", "10001"),
        ("mkevt", "1"),
    ]
    return f"https://www.ebay.com/sch/i.html?{urllib.parse.urlencode(params)}"


def calculate_landed_arbitrage(
    *,
    price_jpy: float,
    expected_resale_usd: float,
    hts_key: str = "HTS_9207_ELECTRIC",
    origin_code: str = "JP",
    carrier_code: str = "DHL_EXPRESS",
    marketplace_code: str = "EBAY_US",
    usd_jpy_rate: float = DEFAULT_USD_JPY_RATE,
    fx_card_fee_pct: float = 1.5,
    shipping_usd: float | None = None,
    repair_reserve_usd: float = 0.0,
    custom_fee_pct: float | None = None,
    search_query: str = "Vintage Japan",
    epn_campid: str = DEFAULT_EPN_CAMPID,
) -> dict[str, Any]:
    """Computes exact Post-August-2025 De Minimis Repeal US DDP landed cost, net USD profit, and ROI."""
    if usd_jpy_rate <= 0:
        raise ValueError("usd_jpy_rate must be positive")
    if price_jpy < 0 or expected_resale_usd < 0:
        raise ValueError("Prices must be non-negative")

    hts = HTS_SCHEDULES.get(hts_key, HTS_SCHEDULES["HTS_9207_ELECTRIC"])
    origin = ORIGIN_PROFILES.get(origin_code, ORIGIN_PROFILES["JP"])
    carrier = CARRIER_PROFILES.get(carrier_code, CARRIER_PROFILES["DHL_EXPRESS"])
    market = MARKETPLACE_PROFILES.get(marketplace_code, MARKETPLACE_PROFILES["EBAY_US"])

    fob_item_usd = price_jpy / usd_jpy_rate
    fx_conversion_cost_usd = fob_item_usd * (fx_card_fee_pct / 100.0)
    insured_shipping_usd = float(hts["default_shipping_usd"] if shipping_usd is None else shipping_usd)

    # Customs Duty Calculation (Post-Aug-29-2025 $800 De Minimis Repeal: $0 threshold!)
    mfn_pct = float(hts["mfn_duty_pct"])
    specific_duty_usd = float(hts["specific_fee_usd"])

    if origin["mode"] == "us_goods_returned":
        effective_tariff_pct = 0.0
        specific_duty_usd = 0.0
    elif origin["mode"] == "reciprocal_floor":
        effective_tariff_pct = max(float(origin["reciprocal_pct"]), mfn_pct)
    else:  # stacked_reciprocal (e.g., CH / CN)
        effective_tariff_pct = float(origin["reciprocal_pct"]) + mfn_pct

    ad_valorem_duty_usd = fob_item_usd * (effective_tariff_pct / 100.0)
    total_customs_duty_usd = ad_valorem_duty_usd + specific_duty_usd

    # CBP Merchandise Processing Fee (MPF): Formal Entry >= $2,500 vs Express Informal < $2,500
    if origin.get("mpf_exempt", False):
        cbp_mpf_usd = 0.0
        entry_type = "HTS 9801.00.10 Duty/MPF-Exempt Entry"
    elif fob_item_usd >= 2500.0:
        cbp_mpf_usd = min(634.62, max(32.71, fob_item_usd * 0.003464))
        entry_type = "CBP Formal Entry (>= $2,500)"
    else:
        cbp_mpf_usd = 2.62 if fob_item_usd > 0 else 0.0
        entry_type = "Post-De-Minimis Dutiable Informal Entry (< $2,500)"

    # Carrier Brokerage / Advancement / Multi-Line Watch Worksheet Fee
    duties_and_mpf = total_customs_duty_usd + cbp_mpf_usd
    if fob_item_usd > 0:
        if duties_and_mpf > 0:
            disbursement_fee_usd = max(
                float(carrier["disbursement_min_usd"]),
                duties_and_mpf * (float(carrier["disbursement_pct_of_duty"]) / 100.0),
            )
        else:
            # Even 0% US-Returned shipments incur formal/origin doc brokerage check
            disbursement_fee_usd = 15.00
        multiline_fee_usd = (
            float(carrier["multiline_hts_fee_usd"]) if int(hts["worksheet_lines"]) >= 4 else 0.0
        )
        carrier_brokerage_usd = disbursement_fee_usd + multiline_fee_usd + float(carrier["flat_clearance_usd"])
    else:
        carrier_brokerage_usd = 0.0

    # Pre-Aug-2025 comparison metric: shows how much surprise duty novices forget under $800!
    legacy_de_minimis_surprise_usd = (
        round(total_customs_duty_usd + cbp_mpf_usd + carrier_brokerage_usd, 2)
        if 0 < fob_item_usd <= 800.0
        else round(total_customs_duty_usd, 2)
    )

    landed_cost_before_repair_usd = (
        fob_item_usd
        + fx_conversion_cost_usd
        + insured_shipping_usd
        + total_customs_duty_usd
        + cbp_mpf_usd
        + carrier_brokerage_usd
    )
    true_all_in_cost_usd = landed_cost_before_repair_usd + max(0.0, repair_reserve_usd)

    seller_fee_pct = float(market["fee_pct"] if custom_fee_pct is None else custom_fee_pct)
    seller_fixed_usd = float(market["fixed_fee_usd"]) if expected_resale_usd > 0 else 0.0
    marketplace_fee_usd = (expected_resale_usd * (seller_fee_pct / 100.0)) + seller_fixed_usd
    net_payout_after_fees_usd = expected_resale_usd - marketplace_fee_usd

    net_profit_before_repair_usd = net_payout_after_fees_usd - landed_cost_before_repair_usd
    true_net_profit_usd = net_payout_after_fees_usd - true_all_in_cost_usd

    net_roi_pct = (true_net_profit_usd / true_all_in_cost_usd * 100.0) if true_all_in_cost_usd > 0 else 0.0
    net_margin_on_sale_pct = (
        (true_net_profit_usd / expected_resale_usd * 100.0) if expected_resale_usd > 0 else 0.0
    )

    # Reverse Solver: Maximum JPY Bid to achieve >= 20% True Net ROI
    target_all_in_for_20_roi = net_payout_after_fees_usd / 1.20
    fixed_non_item_costs = insured_shipping_usd + carrier_brokerage_usd + cbp_mpf_usd + max(0.0, repair_reserve_usd) + specific_duty_usd
    variable_item_multiplier = 1.0 + (fx_card_fee_pct / 100.0) + (effective_tariff_pct / 100.0)
    max_fob_for_20_roi_usd = max(0.0, (target_all_in_for_20_roi - fixed_non_item_costs) / variable_item_multiplier)
    max_safe_bid_jpy = int(round(max_fob_for_20_roi_usd * usd_jpy_rate, -2))

    return {
        "inputs": {
            "price_jpy": round(price_jpy),
            "expected_resale_usd": round(expected_resale_usd, 2),
            "usd_jpy_rate": round(usd_jpy_rate, 2),
            "hts_key": hts_key,
            "hts_code": hts["code"],
            "hts_label": hts["label"],
            "origin_code": origin["code"],
            "origin_label": origin["label"],
            "carrier_code": carrier["code"],
            "carrier_label": carrier["label"],
            "marketplace_code": market["code"],
            "marketplace_label": market["label"],
            "seller_fee_pct": round(seller_fee_pct, 2),
        },
        "breakdown": {
            "fob_item_usd": round(fob_item_usd, 2),
            "fx_conversion_cost_usd": round(fx_conversion_cost_usd, 2),
            "insured_shipping_usd": round(insured_shipping_usd, 2),
            "mfn_duty_pct": round(mfn_pct, 2),
            "effective_tariff_pct": round(effective_tariff_pct, 2),
            "ad_valorem_duty_usd": round(ad_valorem_duty_usd, 2),
            "specific_duty_usd": round(specific_duty_usd, 2),
            "total_customs_duty_usd": round(total_customs_duty_usd, 2),
            "cbp_mpf_usd": round(cbp_mpf_usd, 2),
            "entry_type": entry_type,
            "carrier_brokerage_usd": round(carrier_brokerage_usd, 2),
            "landed_cost_before_repair_usd": round(landed_cost_before_repair_usd, 2),
            "repair_reserve_usd": round(max(0.0, repair_reserve_usd), 2),
            "true_all_in_cost_usd": round(true_all_in_cost_usd, 2),
            "marketplace_fee_usd": round(marketplace_fee_usd, 2),
            "net_payout_after_fees_usd": round(net_payout_after_fees_usd, 2),
            "net_profit_before_repair_usd": round(net_profit_before_repair_usd, 2),
            "true_net_profit_usd": round(true_net_profit_usd, 2),
            "net_roi_pct": round(net_roi_pct, 2),
            "net_margin_on_sale_pct": round(net_margin_on_sale_pct, 2),
            "max_safe_bid_jpy_for_20pct_roi": max_safe_bid_jpy,
            "legacy_de_minimis_surprise_usd": legacy_de_minimis_surprise_usd,
        },
        "origin_rule_note": origin["explanation"],
        "hts_compliance_note": hts["compliance_note"],
        "ebay_sold_comps_url": build_ebay_sold_comps_url(search_query, campid=epn_campid),
    }


def evaluate_deal(
    *,
    title: str,
    search_query: str,
    raw_jp_listing: str,
    price_jpy: float,
    expected_resale_usd: float,
    hts_key: str,
    origin_code: str,
    carrier_code: str = "DHL_EXPRESS",
    marketplace_code: str = "EBAY_US",
    usd_jpy_rate: float = DEFAULT_USD_JPY_RATE,
    include_estimated_repairs: bool = True,
    epn_campid: str = DEFAULT_EPN_CAMPID,
) -> dict[str, Any]:
    """Runs full condition jargon decoding + post-De-Minimis DDP arbitrage evaluation on a listing."""
    hts = HTS_SCHEDULES.get(hts_key, HTS_SCHEDULES["HTS_9207_ELECTRIC"])
    decoded = decode_listing_text(raw_jp_listing, preferred_category=hts["category"])
    repair_reserve = decoded["estimated_total_repair_usd"] if include_estimated_repairs else 0.0
    financials = calculate_landed_arbitrage(
        price_jpy=price_jpy,
        expected_resale_usd=expected_resale_usd,
        hts_key=hts_key,
        origin_code=origin_code,
        carrier_code=carrier_code,
        marketplace_code=marketplace_code,
        usd_jpy_rate=usd_jpy_rate,
        repair_reserve_usd=repair_reserve,
        search_query=search_query,
        epn_campid=epn_campid,
    )

    net_profit = financials["breakdown"]["true_net_profit_usd"]
    roi_pct = financials["breakdown"]["net_roi_pct"]
    has_red = decoded["counts"]["RED"] > 0

    if has_red:
        deal_signal = "DO_NOT_BUY_TRAP"
        signal_badge = "TRAP FILTERED — Dealbreaker Jargon!"
    elif net_profit >= 300.0 and roi_pct >= 18.0:
        deal_signal = "SNIPER_BUY"
        signal_badge = "HIGH-CONVICTION ARBITRAGE"
    elif net_profit > 75.0 and roi_pct >= 8.0:
        deal_signal = "NEGOTIATE_OR_DIRECT"
        signal_badge = "MARGINAL — Negotiate JPY Price"
    else:
        deal_signal = "UNPROFITABLE_AFTER_TARIFF"
        signal_badge = "TARIFF WIPEOUT — Pass"

    return {
        "title": title,
        "search_query": search_query,
        "raw_jp_listing": raw_jp_listing,
        "deal_signal": deal_signal,
        "signal_badge": signal_badge,
        "decoded": decoded,
        "financials": financials,
    }


# ---------------------------------------------------------------------------
# Curated Real-World Deal Radar Feed (Profitable Snipes + Filtered Traps)
# ---------------------------------------------------------------------------
CURATED_RAW_LISTINGS: list[dict[str, Any]] = [
    {
        "deal_id": "RADAR-GTR-01",
        "source_shop": "Digimart / Ishibashi Ochanomizu",
        "detected_minutes_ago": 14,
        "title": "1982 Fender Japan JV-Serial ST62-65 Fiesta Red",
        "search_query": "Fender JV ST62-65 1982 Japan",
        "hts_key": "HTS_9207_ELECTRIC",
        "origin_code": "JP",
        "carrier_code": "DHL_EXPRESS",
        "marketplace_code": "EBAY_US",
        "price_jpy": 198000,
        "expected_resale_usd": 2450.0,
        "raw_jp_listing": (
            "1982年製フジゲン期JVシリアルST62-65入荷！ラッカー焼けとウェザーチェックがびっしり入った"
            "貫禄のルックス。トラスロッド左右余裕あり、フレット残り6〜7割、電装系ガリあり（軽微）。"
            "ハンダバージンでオリジナル度良好。重量 3.8kg未満（実測3.48kg 軽量個体）、専門リペアマン調整済、"
            "純正ハードケース付属。"
        ),
    },
    {
        "deal_id": "RADAR-CAM-02",
        "source_shop": "Map Camera Shinjuku (Bargain Grade Arbitrage)",
        "detected_minutes_ago": 27,
        "title": "Mamiya 7 II Champagne Body + 80mm f/4 L Lens Kit",
        "search_query": "Mamiya 7 II 80mm f4",
        "hts_key": "HTS_9006_CAMERA",
        "origin_code": "JP",
        "carrier_code": "FEDEX_PRIORITY",
        "marketplace_code": "EBAY_US",
        "price_jpy": 448000,
        "expected_resale_usd": 4550.0,
        "raw_jp_listing": (
            "【並品お買い得】外観スレ僅か、レンズ前玉拭きスレ僅か・チリ混入僅か（撮影影響なし）のため並品特価！"
            "ファインダー内クリア、二重像合致・距離計連動良好、無限遠合致・各部動作良好。"
            "専門修理業者にて点検整備済（修理票付属）、純正フード付属。"
        ),
    },
    {
        "deal_id": "RADAR-WTC-03",
        "source_shop": "Jackroad Nakano Broadway",
        "detected_minutes_ago": 39,
        "title": "1994 Rolex Explorer II Ref. 16570 Polar 'Chicchi di Mais' Tritium",
        "search_query": "Rolex 16570 Polar Tritium Box Papers",
        "hts_key": "HTS_9102_WATCH_STEEL",
        "origin_code": "CH",
        "carrier_code": "FEDEX_PRIORITY",
        "marketplace_code": "CHRONO24_US",
        "price_jpy": 1080000,
        "expected_resale_usd": 9950.0,
        "raw_jp_listing": (
            "S番 1994年頃製造。希少な濃いアイボリー変化を見せる夜光トリチウム焼け（オールトリチウム）個体！"
            "ノンポリッシュに近いラグエッジ良好なケースシェイプ。当社提携工房にてOH済、日差+3秒とタイムグラファー良好、"
            "防水検査済。純正ブレス（クラスプコード一致・フルコマ）、国際保証書付属（箱・保証書付）。"
        ),
    },
    {
        "deal_id": "RADAR-GTR-04",
        "source_shop": "Kurosawa Gakki Ochanomizu",
        "detected_minutes_ago": 52,
        "title": "1996 Gibson Les Paul Standard Yamano-Selected Honeyburst (USA Returned 0% Duty!)",
        "search_query": "Gibson Les Paul Standard 1996 Honeyburst",
        "hts_key": "HTS_9207_ELECTRIC",
        "origin_code": "US_RETURNED",
        "carrier_code": "DHL_EXPRESS",
        "marketplace_code": "REVERB_US",
        "price_jpy": 328000,
        "expected_resale_usd": 3150.0,
        "raw_jp_listing": (
            "山野楽器正規輸入品！美しいプレーントップに自然なラッカー焼け。重量 3.8kgとレスポールとして理想的な軽量バランス！"
            "トラスロッド左右余裕あり、フレット残り8〜9割、プレイコンディション良好。"
            "山野楽器保証書・オリジナルハードケース付属。"
        ),
    },
    {
        "deal_id": "RADAR-WTC-05",
        "source_shop": "Komehyo Shinjuku Annex",
        "detected_minutes_ago": 68,
        "title": "1969 Grand Seiko 4522-8000 Hi-Beat 36000 Cap Gold",
        "search_query": "Grand Seiko 4522-8000 45GS Hi-Beat",
        "hts_key": "HTS_9102_WATCH_STEEL",
        "origin_code": "JP",
        "carrier_code": "DHL_EXPRESS",
        "marketplace_code": "EBAY_US",
        "price_jpy": 215000,
        "expected_resale_usd": 2480.0,
        "raw_jp_listing": (
            "名機45GSハイビート手巻き！ケース痩せなし・エッジの立った美しいセイコースタイル。"
            "裏蓋の獅子メダリオン残存良好、プラ風防小傷のみ。提携工房にてOH済、日差+4秒。"
            "社外革ベルト装着のためお買い得価格にて放出。"
        ),
    },
    {
        "deal_id": "TRAP-CAM-06",
        "source_shop": "Kitamura Camera Net Shop (FILTERED TRAP)",
        "detected_minutes_ago": 19,
        "title": "Leica Summicron-M 50mm f/2 Rigid Chrome (Cheap JPY Trap!)",
        "search_query": "Leica Summicron 50mm f2 Rigid",
        "hts_key": "HTS_9002_LENS",
        "origin_code": "DE",
        "carrier_code": "DHL_EXPRESS",
        "marketplace_code": "EBAY_US",
        "price_jpy": 158000,
        "expected_resale_usd": 1950.0,
        "raw_jp_listing": (
            "【現状特価】外観綺麗ですが、中玉クモリおよび周辺バルサム切れが見受けられます。"
            "またヘリコイドグリス抜け、絞り羽根油染みあり。前玉拭きスレ僅か。部品取りまたは研究用に。"
        ),
    },
    {
        "deal_id": "TRAP-GTR-07",
        "source_shop": "Yahoo Auctions / Hard Off (FILTERED TRAP)",
        "detected_minutes_ago": 44,
        "title": "1978 Greco EG-800 Les Paul Custom Black Beauty (Cheap JPY Trap!)",
        "search_query": "Greco EG-800 1978 Japan",
        "hts_key": "HTS_9207_ELECTRIC",
        "origin_code": "JP",
        "carrier_code": "EMS_POSTAL_DDP",
        "marketplace_code": "EBAY_US",
        "price_jpy": 88000,
        "expected_resale_usd": 1150.0,
        "raw_jp_listing": (
            "78年製グレコ！現状やや順反り、トラスロッド締め方向限界に近い状態です。"
            "ハイ起きおよび15フレット以降に音詰まりあり。ネック折れ補修歴あり、フレット残り3割程度。"
        ),
    },
    {
        "deal_id": "TRAP-WTC-08",
        "source_shop": "Yahoo Auctions Store (FILTERED TRAP)",
        "detected_minutes_ago": 61,
        "title": "1966 Omega Constellation Pie-Pan Ref. 168.005 Automatic",
        "search_query": "Omega Constellation 168.005 Pie Pan",
        "hts_key": "HTS_9102_WATCH_STEEL",
        "origin_code": "CH",
        "carrier_code": "DHL_EXPRESS",
        "marketplace_code": "EBAY_US",
        "price_jpy": 145000,
        "expected_resale_usd": 1850.0,
        "raw_jp_listing": (
            "12角パイパンダイアル！綺麗な見た目ですがリダン文字盤（文字盤書き換え）となります。"
            "OH歴不明、現状日差+35秒、風防欠け、社外ブレス装着、ケース痩せ見られます。"
        ),
    },
]


def build_database_payload() -> dict[str, Any]:
    """Serializes the complete 87-entry jargon dictionary and tariff schedules."""
    category_counts = {
        cat: sum(1 for e in JARGON_DICTIONARY if e.category == cat)
        for cat in ("guitars", "cameras", "watches")
    }
    return {
        "schema_version": "2026.11-post-deminimis",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "policy_effective_basis": (
            "US Executive Order 14324 (Global Suspension of $800 19 U.S.C. § 1321 De Minimis Exemption, "
            "effective Aug 29, 2025) + USITC HTS Chapters 90, 91, 92 & 98."
        ),
        "default_usd_jpy_rate": DEFAULT_USD_JPY_RATE,
        "default_epn_campid": DEFAULT_EPN_CAMPID,
        "dictionary_stats": {
            "total_entries": len(JARGON_DICTIONARY),
            "by_category": category_counts,
            "by_severity": {
                sev: sum(1 for e in JARGON_DICTIONARY if e.severity == sev)
                for sev in ("GREEN", "AMBER", "RED")
            },
        },
        "hts_schedules": HTS_SCHEDULES,
        "origin_profiles": ORIGIN_PROFILES,
        "carrier_profiles": CARRIER_PROFILES,
        "marketplace_profiles": MARKETPLACE_PROFILES,
        "jargon_entries": [asdict(entry) for entry in JARGON_DICTIONARY],
    }


def build_sample_deals_payload(usd_jpy_rate: float = DEFAULT_USD_JPY_RATE) -> dict[str, Any]:
    """Evaluates all curated radar listings through the decoder & tariff engine."""
    evaluated_deals: list[dict[str, Any]] = []
    for item in CURATED_RAW_LISTINGS:
        result = evaluate_deal(
            title=item["title"],
            search_query=item["search_query"],
            raw_jp_listing=item["raw_jp_listing"],
            price_jpy=item["price_jpy"],
            expected_resale_usd=item["expected_resale_usd"],
            hts_key=item["hts_key"],
            origin_code=item["origin_code"],
            carrier_code=item["carrier_code"],
            marketplace_code=item["marketplace_code"],
            usd_jpy_rate=usd_jpy_rate,
        )
        evaluated_deals.append(
            {
                "deal_id": item["deal_id"],
                "source_shop": item["source_shop"],
                "detected_minutes_ago": item["detected_minutes_ago"],
                **result,
            }
        )

    profitable = [d for d in evaluated_deals if d["deal_signal"] == "SNIPER_BUY"]
    traps = [d for d in evaluated_deals if d["deal_signal"] == "DO_NOT_BUY_TRAP"]

    return {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "usd_jpy_rate": usd_jpy_rate,
        "pro_plan_seat_cap": {"max_seats": 40, "claimed_seats": 31, "monthly_price_usd": 49},
        "summary": {
            "total_scanned_demo": len(evaluated_deals),
            "sniper_buys_count": len(profitable),
            "traps_blocked_count": len(traps),
            "avg_sniper_net_profit_usd": round(
                sum(d["financials"]["breakdown"]["true_net_profit_usd"] for d in profitable) / max(1, len(profitable)),
                2,
            ),
        },
        "deals": evaluated_deals,
    }


def export_site_datasets(
    db_path: Path = DEFAULT_DB_PATH,
    deals_path: Path = DEFAULT_DEALS_PATH,
    bundle_js_path: Path = DEFAULT_BUNDLE_JS_PATH,
    usd_jpy_rate: float = DEFAULT_USD_JPY_RATE,
) -> tuple[Path, Path]:
    """Writes jargon_tariff_db.json, sample_deals.json, and offline file:// bundle into site/data/."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    deals_path.parent.mkdir(parents=True, exist_ok=True)

    db_payload = build_database_payload()
    deals_payload = build_sample_deals_payload(usd_jpy_rate=usd_jpy_rate)

    db_json = json.dumps(db_payload, ensure_ascii=False, indent=2)
    deals_json = json.dumps(deals_payload, ensure_ascii=False, indent=2)

    db_path.write_text(db_json + "\n", encoding="utf-8")
    deals_path.write_text(deals_json + "\n", encoding="utf-8")
    bundle_js_path.write_text(
        "/* Auto-generated offline fallback bundle for file:// preview */\n"
        f"window.__JVAULT_INITIAL_DB__ = {db_json};\n"
        f"window.__JVAULT_INITIAL_DEALS__ = {deals_json};\n",
        encoding="utf-8",
    )
    return db_path, deals_path


def _run_self_verification() -> None:
    """Asserts dictionary size >= 75, required specialist phrases decode accurately, and DDP math holds."""
    assert len(JARGON_DICTIONARY) >= 75, f"Expected 75+ entries, got {len(JARGON_DICTIONARY)}"

    # Verify guitar critical phrases
    gtr = decode_listing_text(
        "トラスロッド締め方向余裕少、順反り、逆反り、波打ち、ハイ起き、フレット残り6〜7割、"
        "電装系ガリあり、ラッカー焼け、ウェザーチェック、ネック折れ補修歴、パーツ交換あり、重量 3.8kg",
        preferred_category="guitars",
    )
    assert gtr["counts"]["RED"] >= 4
    assert gtr["counts"]["GREEN"] >= 3
    assert gtr["counts"]["AMBER"] >= 3

    # Verify camera optical phrases
    cam = decode_listing_text(
        "中玉クモリ、バルサム切れ、前玉拭きスレ僅か、カビ跡、シャッター幕ヨレ、二重像合致、ヘリコイドグリス抜け、露出計不動",
        preferred_category="cameras",
    )
    assert cam["counts"]["RED"] >= 4
    assert cam["counts"]["GREEN"] >= 2
    assert cam["counts"]["AMBER"] >= 2

    # Verify watch horological phrases
    wtc = decode_listing_text(
        "日差+35秒、風防欠け、夜光トリチウム焼け、社外ブレス、OH歴不明、リダン文字盤",
        preferred_category="watches",
    )
    assert wtc["counts"]["RED"] >= 1
    assert wtc["counts"]["GREEN"] >= 1
    assert wtc["counts"]["AMBER"] >= 4

    # Verify Post-Aug-2025 De Minimis Repeal: even a ¥75,000 (~$491 < $800!) MIJ guitar pays 15% tariff!
    sub_800 = calculate_landed_arbitrage(
        price_jpy=75000,
        expected_resale_usd=950.0,
        hts_key="HTS_9207_ELECTRIC",
        origin_code="JP",
        carrier_code="DHL_EXPRESS",
        marketplace_code="EBAY_US",
        usd_jpy_rate=152.50,
    )
    assert sub_800["breakdown"]["fob_item_usd"] < 800.0
    assert sub_800["breakdown"]["effective_tariff_pct"] == 15.0
    assert sub_800["breakdown"]["total_customs_duty_usd"] > 70.0
    assert "campid=" in sub_800["ebay_sold_comps_url"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate J-Vault Jargon & Post-De-Minimis Tariff JSON datasets and run self-checks."
    )
    parser.add_argument("--fx", type=float, default=DEFAULT_USD_JPY_RATE, help="USD/JPY exchange rate")
    parser.add_argument("--verify", action="store_true", help="Run built-in verification assertions")
    parser.add_argument("--decode", type=str, default="", help="Decode a single Japanese listing string")
    args = parser.parse_args(argv)

    if args.verify:
        _run_self_verification()

    db_file, deals_file = export_site_datasets(usd_jpy_rate=args.fx)
    print(
        f"[J-Vault Engine] Exported {len(JARGON_DICTIONARY)} specialist jargon entries -> {db_file.name} "
        f"and {len(CURATED_RAW_LISTINGS)} evaluated deals -> {deals_file.name}"
    )

    if args.decode:
        decoded = decode_listing_text(args.decode)
        print(json.dumps(decoded, ensure_ascii=False, indent=2))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
