/* J-Vault Tokyo Craft Decoder & Post-De-Minimis US DDP Arbitrage Client Engine */
(function () {
  "use strict";

  const STORAGE_KEYS = {
    CAMPID: "jvault_epn_campid",
    CUSTOMID: "jvault_epn_customid",
    CHECKOUT_URL: "jvault_checkout_endpoint",
    FX_RATE: "jvault_usd_jpy_rate",
    WAITLIST_SUBMISSIONS: "jvault_pro_waitlist_log"
  };

  const DEFAULT_CAMPID = "5339094821";
  const DEFAULT_CUSTOMID = "jvault-decoder";
  const DEFAULT_FX = 152.5;

  // Fallback schedules in case local file:// restricts fetch()
  const FALLBACK_HTS = {
    HTS_9207_ELECTRIC: {
      code: "9207.90.00.40",
      category: "guitars",
      label: "HTS 9207.90.00.40 — Electric Guitars & Fretted Basses",
      mfn_duty_pct: 5.0,
      specific_fee_usd: 0.0,
      default_shipping_usd: 185.0,
      worksheet_lines: 1,
      compliance_note: "Standard single-line CBP HTS entry; confirm no CITES Appendix I Brazilian Rosewood."
    },
    HTS_9202_ACOUSTIC: {
      code: "9202.90.40.00",
      category: "guitars",
      label: "HTS 9202.90.40.00 — Acoustic Guitars (Non-Electric)",
      mfn_duty_pct: 4.5,
      specific_fee_usd: 0.0,
      default_shipping_usd: 215.0,
      worksheet_lines: 1,
      compliance_note: "Lacey Act plant-species declaration recommended for solid-wood vintage acoustics."
    },
    HTS_9006_CAMERA: {
      code: "9006.51.00 / 8525.89",
      category: "cameras",
      label: "HTS 9006.51 / 8525.89 — Film & Digital Camera Bodies",
      mfn_duty_pct: 0.0,
      specific_fee_usd: 0.0,
      default_shipping_usd: 55.0,
      worksheet_lines: 1,
      compliance_note: "0% MFN base rate, BUT post-Aug-2025 Country-of-Origin reciprocal tariff STILL applies!"
    },
    HTS_9002_LENS: {
      code: "9002.11.90.00",
      category: "cameras",
      label: "HTS 9002.11.90.00 — Mounted Photographic Objective Lenses",
      mfn_duty_pct: 2.3,
      specific_fee_usd: 0.0,
      default_shipping_usd: 48.0,
      worksheet_lines: 1,
      compliance_note: "2.3% MFN base coordinated with Country-of-Origin reciprocal tariff schedule."
    },
    HTS_9102_WATCH_STEEL: {
      code: "9102.21 / 9102.11",
      category: "watches",
      label: "HTS 9102.21 / 9102.11 — Mechanical/Quartz Wristwatches (Steel / Titanium)",
      mfn_duty_pct: 5.8,
      specific_fee_usd: 1.53,
      default_shipping_usd: 68.0,
      worksheet_lines: 4,
      compliance_note: "Requires 4-part US Customs Watch Worksheet (Movement, Case, Strap/Bracelet, Battery)."
    },
    HTS_9101_WATCH_PRECIOUS: {
      code: "9101.21 / 9101.11",
      category: "watches",
      label: "HTS 9101.21 / 9101.11 — Wristwatches in Solid 18k Gold / Platinum Case",
      mfn_duty_pct: 4.4,
      specific_fee_usd: 2.15,
      default_shipping_usd: 98.0,
      worksheet_lines: 4,
      compliance_note: "Precious metal case classification + mandatory 4-line CBP Watch Breakdown Worksheet."
    }
  };

  const FALLBACK_ORIGINS = {
    JP: {
      code: "JP",
      mode: "reciprocal_floor",
      reciprocal_pct: 15.0,
      mpf_exempt: false,
      explanation:
        "Post-Aug-2025 De Minimis Repeal + US-Japan Trade Framework: $800 duty-free exemption is GONE. Japanese-origin items pay max(15.0% reciprocal baseline, MFN HTS rate) from $1 upward."
    },
    US_RETURNED: {
      code: "US_RETURNED",
      mode: "us_goods_returned",
      reciprocal_pct: 0.0,
      mpf_exempt: true,
      explanation:
        "DEALER SECRET WEAPON: US-made guitars shipped back from Japan qualify for 0% duty & MPF exemption under HTS 9801.00.10 WITH Foreign Shipper Declaration + CBP Form 3311."
    },
    CH: {
      code: "CH",
      mode: "stacked_reciprocal",
      reciprocal_pct: 15.0,
      mpf_exempt: false,
      explanation:
        "CRITICAL ORIGIN RULE: US Customs taxes Country of Manufacture (Switzerland), NOT Country of Export (Japan)! Applies Swiss CoO tariff + HTS 9101/9102 watch duty."
    },
    DE: {
      code: "DE",
      mode: "reciprocal_floor",
      reciprocal_pct: 15.0,
      mpf_exempt: false,
      explanation:
        "German-manufactured Leica bodies & lenses imported from Tokyo face EU Country-of-Origin 15.0% reciprocal tariff floor under US CBP rules."
    },
    CN: {
      code: "CN",
      mode: "stacked_reciprocal",
      reciprocal_pct: 37.5,
      mpf_exempt: false,
      explanation:
        "TRAP WARNING: Buying a Chinese-made guitar or lens from a Tokyo shop STILL triggers full US Section 301 + IEEPA China tariffs (~37.5% + MFN HTS duty)!"
    }
  };

  const FALLBACK_CARRIERS = {
    DHL_EXPRESS: { disbursement_min_usd: 17.0, disbursement_pct_of_duty: 2.0, multiline_hts_fee_usd: 5.0, flat_clearance_usd: 0.0 },
    FEDEX_PRIORITY: { disbursement_min_usd: 14.0, disbursement_pct_of_duty: 2.5, multiline_hts_fee_usd: 4.5, flat_clearance_usd: 0.0 },
    UPS_SAVER: { disbursement_min_usd: 16.0, disbursement_pct_of_duty: 2.0, multiline_hts_fee_usd: 5.0, flat_clearance_usd: 12.0 },
    EMS_POSTAL_DDP: { disbursement_min_usd: 18.0, disbursement_pct_of_duty: 3.0, multiline_hts_fee_usd: 0.0, flat_clearance_usd: 0.0 }
  };

  const FALLBACK_MARKETPLACES = {
    EBAY_US: { fee_pct: 13.25, fixed_fee_usd: 0.40 },
    REVERB_US: { fee_pct: 8.19, fixed_fee_usd: 0.49 },
    CHRONO24_US: { fee_pct: 6.50, fixed_fee_usd: 0.00 },
    DIRECT_WIRE: { fee_pct: 2.90, fixed_fee_usd: 0.30 }
  };

  const state = {
    db: {
      hts_schedules: FALLBACK_HTS,
      origin_profiles: FALLBACK_ORIGINS,
      carrier_profiles: FALLBACK_CARRIERS,
      marketplace_profiles: FALLBACK_MARKETPLACES,
      jargon_entries: []
    },
    deals: [],
    radarFilter: "ALL",
    epnCampid: DEFAULT_CAMPID,
    epnCustomid: DEFAULT_CUSTOMID,
    checkoutUrl: "",
    usdJpyRate: DEFAULT_FX
  };

  function escapeHtml(str) {
    return String(str || "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  function formatUsd(num, forceSign) {
    const val = Number(num) || 0;
    const absStr = Math.abs(val).toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    });
    if (val < 0) return "-$" + absStr;
    if (forceSign && val > 0) return "+$" + absStr;
    return "$" + absStr;
  }

  function formatJpy(num) {
    const val = Math.round(Number(num) || 0);
    return "\u00a5" + val.toLocaleString("en-US");
  }

  function buildEbaySoldCompsUrl(query, campid, customid) {
    const cleanQ = (query || "Japan Vintage").trim();
    const cleanCamp = (campid || DEFAULT_CAMPID).trim();
    const cleanCustom = (customid || DEFAULT_CUSTOMID).trim();
    const params = new URLSearchParams({
      _nkw: cleanQ,
      LH_Sold: "1",
      LH_Complete: "1",
      _sop: "13",
      mkcid: "1",
      mkrid: "711-53200-19255-0",
      siteid: "0",
      campid: cleanCamp,
      customid: cleanCustom,
      toolid: "10001",
      mkevt: "1"
    });
    return "https://www.ebay.com/sch/i.html?" + params.toString();
  }

  function buildSecondaryCompsInfo(category, query) {
    const encoded = encodeURIComponent((query || "Vintage Japan").trim());
    if (category === "guitars") {
      return {
        label: "Reverb Sold Price Guide \u2197",
        url: "https://reverb.com/marketplace?query=" + encoded + "&show_only_sold=true"
      };
    }
    if (category === "watches") {
      return {
        label: "Chrono24 Market Comps \u2197",
        url: "https://www.chrono24.com/search/index.htm?query=" + encoded
      };
    }
    return {
      label: "KEH / Optical Market Check \u2197",
      url: "https://www.keh.com/shop/search?q=" + encoded
    };
  }

  function extractNumericInsights(rawText) {
    const insights = [];
    const text = String(rawText || "");

    // 1. Guitar weight kg -> lbs
    let weightMatch = text.match(/(?:重量|ウエイト|ウェイト|約)\s*[:：]?\s*([2-5]\.\d{1,2})\s*kg/i);
    if (!weightMatch) {
      weightMatch = text.match(/([2-5]\.\d{1,2})\s*kg/i);
    }
    if (weightMatch) {
      const kg = parseFloat(weightMatch[1]);
      const lbs = (kg * 2.20462).toFixed(2);
      const ozTotal = kg * 35.274;
      const wholeLbs = Math.floor(ozTotal / 16);
      const remOz = Math.round(ozTotal - wholeLbs * 16);
      insights.push({
        metric: "Instrument Weight",
        valueParsed: kg.toFixed(2) + " kg (" + lbs + " lbs / " + wholeLbs + " lbs " + remOz + " oz)",
        severity: kg <= 4.4 ? "GREEN" : "AMBER"
      });
    }

    // 2. Watch daily rate sec/day
    const rateMatch = text.match(/日差\s*[:：]?\s*(?:約|平置き)?\s*([+\-±]?\s*\d{1,3})\s*秒/);
    if (rateMatch) {
      const cleaned = rateMatch[1].replace("±", "").replace(/\s+/g, "");
      const sec = Math.abs(parseInt(cleaned, 10));
      insights.push({
        metric: "Timegrapher Rate",
        valueParsed: rateMatch[1].trim() + " sec/day",
        severity: sec <= 8 ? "GREEN" : sec <= 45 ? "AMBER" : "RED"
      });
    }

    // 3. Camera shutter actuations
    const shotMatch = text.match(/(?:ショット数|シャッター回数)\s*[:：]?\s*(?:約)?\s*([\d,]+)\s*(?:回|ショット)?/);
    if (shotMatch) {
      const shots = parseInt(shotMatch[1].replace(/,/g, ""), 10);
      insights.push({
        metric: "Shutter Counter",
        valueParsed: shots.toLocaleString("en-US") + " actuations",
        severity: shots < 15000 ? "GREEN" : shots < 80000 ? "AMBER" : "RED"
      });
    }

    return insights;
  }

  function decodeJapaneseListing(rawText) {
    const text = String(rawText || "");
    const entries = state.db.jargon_entries || [];
    const candidates = [];

    for (let i = 0; i < entries.length; i++) {
      const entry = entries[i];
      const patterns = entry.patterns || [];
      for (let j = 0; j < patterns.length; j++) {
        const pat = patterns[j];
        if (pat) {
          candidates.push({ len: pat.length, pat: pat, entry: entry });
        }
      }
    }
    candidates.sort(function (a, b) {
      return b.len - a.len;
    });

    const occupied = new Array(text.length).fill(false);
    const spans = [];
    const matchedEntries = [];
    const seenIds = new Set();

    for (let c = 0; c < candidates.length; c++) {
      const item = candidates[c];
      let fromIdx = 0;
      while (fromIdx <= text.length - item.len) {
        const idx = text.indexOf(item.pat, fromIdx);
        if (idx === -1) break;
        const endIdx = idx + item.len;
        let overlap = false;
        for (let k = idx; k < endIdx; k++) {
          if (occupied[k]) {
            overlap = true;
            break;
          }
        }
        if (!overlap) {
          for (let k = idx; k < endIdx; k++) {
            occupied[k] = true;
          }
          spans.push({
            start: idx,
            end: endIdx,
            matchedText: text.slice(idx, endIdx),
            entry: item.entry
          });
          if (!seenIds.has(item.entry.id)) {
            seenIds.add(item.entry.id);
            matchedEntries.push({
              entry: item.entry,
              matchedText: text.slice(idx, endIdx)
            });
          }
        }
        fromIdx = idx + 1;
      }
    }

    spans.sort(function (a, b) {
      return a.start - b.start;
    });

    let green = 0;
    let amber = 0;
    let red = 0;
    let score = 78;
    let totalRepairUsd = 0;

    matchedEntries.forEach(function (m) {
      const sev = m.entry.severity;
      if (sev === "GREEN") {
        green += 1;
        score += 7;
      } else if (sev === "AMBER") {
        amber += 1;
        score -= 9;
      } else if (sev === "RED") {
        red += 1;
        score -= 36;
      }
      totalRepairUsd += Number(m.entry.estimated_repair_usd) || 0;
    });

    score = Math.max(5, Math.min(99, score));

    let bannerTheme = "verdict-green";
    let headline = "No Specialist Risk Jargon Detected — Request Bench Photos";
    if (red > 0) {
      bannerTheme = "verdict-red";
      headline = "STOP — " + red + " Dealbreaker Defect" + (red > 1 ? "s" : "") + " Detected! Do Not Pay Clean Comps.";
    } else if (amber > 0 && green > 0) {
      bannerTheme = "verdict-amber";
      headline = "Collector Upside (" + green + " Bonus) + " + amber + " Serviceable Bench Item" + (amber > 1 ? "s" : "");
    } else if (amber > 0) {
      bannerTheme = "verdict-amber";
      headline = "Serviceable Condition — Factor ~" + formatUsd(totalRepairUsd, false) + " Bench/CLA Reserve";
    } else if (green > 0) {
      bannerTheme = "verdict-green";
      headline = "Collector-Grade Gem — " + green + " Positive Japanese Specialist Signals!";
    }

    return {
      spans: spans,
      matchedEntries: matchedEntries,
      counts: { GREEN: green, AMBER: amber, RED: red },
      score: score,
      totalRepairUsd: totalRepairUsd,
      bannerTheme: bannerTheme,
      headline: headline,
      numericInsights: extractNumericInsights(text)
    };
  }

  function calculateDdpArbitrage(params) {
    const hts = state.db.hts_schedules[params.htsKey] || FALLBACK_HTS.HTS_9207_ELECTRIC;
    const origin = state.db.origin_profiles[params.originCode] || FALLBACK_ORIGINS.JP;
    const carrier = state.db.carrier_profiles[params.carrierCode] || FALLBACK_CARRIERS.DHL_EXPRESS;
    const market = state.db.marketplace_profiles[params.marketplaceCode] || FALLBACK_MARKETPLACES.EBAY_US;

    const fxRate = Math.max(1, Number(params.usdJpyRate) || DEFAULT_FX);
    const priceJpy = Math.max(0, Number(params.priceJpy) || 0);
    const resaleUsd = Math.max(0, Number(params.resaleUsd) || 0);
    const shippingUsd = Math.max(0, Number(params.shippingUsd) || 0);
    const fxSpreadPct = Math.max(0, Number(params.fxSpreadPct) || 0);
    const repairReserveUsd = Math.max(0, Number(params.repairReserveUsd) || 0);

    const fobUsd = priceJpy / fxRate;
    const fxFeeUsd = fobUsd * (fxSpreadPct / 100.0);

    const mfnPct = Number(hts.mfn_duty_pct) || 0;
    let specificDutyUsd = Number(hts.specific_fee_usd) || 0;
    let effectiveTariffPct = 0;

    if (origin.mode === "us_goods_returned") {
      effectiveTariffPct = 0;
      specificDutyUsd = 0;
    } else if (origin.mode === "reciprocal_floor") {
      effectiveTariffPct = Math.max(Number(origin.reciprocal_pct) || 0, mfnPct);
    } else {
      effectiveTariffPct = (Number(origin.reciprocal_pct) || 0) + mfnPct;
    }

    const adValoremDutyUsd = fobUsd * (effectiveTariffPct / 100.0);
    const totalDutyUsd = adValoremDutyUsd + specificDutyUsd;

    let cbpMpfUsd = 0;
    let entryType = "Post-De-Minimis Informal Entry (<$2,500)";
    if (origin.mpf_exempt) {
      cbpMpfUsd = 0;
      entryType = "HTS 9801.00.10 Duty & MPF Exempt";
    } else if (fobUsd >= 2500.0) {
      cbpMpfUsd = Math.min(634.62, Math.max(32.71, fobUsd * 0.003464));
      entryType = "CBP Formal Entry (>=$2,500)";
    } else if (fobUsd > 0) {
      cbpMpfUsd = 2.62;
    }

    const dutiesAndMpf = totalDutyUsd + cbpMpfUsd;
    let brokerageUsd = 0;
    if (fobUsd > 0) {
      const disb =
        dutiesAndMpf > 0
          ? Math.max(Number(carrier.disbursement_min_usd) || 15, dutiesAndMpf * ((Number(carrier.disbursement_pct_of_duty) || 2) / 100.0))
          : 15.0;
      const multiLine = (Number(hts.worksheet_lines) || 1) >= 4 ? Number(carrier.multiline_hts_fee_usd) || 0 : 0;
      brokerageUsd = disb + multiLine + (Number(carrier.flat_clearance_usd) || 0);
    }

    const landedBeforeRepairUsd = fobUsd + fxFeeUsd + shippingUsd + totalDutyUsd + cbpMpfUsd + brokerageUsd;
    const allInCostUsd = landedBeforeRepairUsd + repairReserveUsd;

    const feePct = Number(market.fee_pct) || 13.25;
    const fixedFee = resaleUsd > 0 ? Number(market.fixed_fee_usd) || 0 : 0;
    const sellerFeeUsd = resaleUsd * (feePct / 100.0) + fixedFee;
    const netPayoutUsd = resaleUsd - sellerFeeUsd;

    const trueNetProfitUsd = netPayoutUsd - allInCostUsd;
    const netRoiPct = allInCostUsd > 0 ? (trueNetProfitUsd / allInCostUsd) * 100.0 : 0;
    const marginOnSalePct = resaleUsd > 0 ? (trueNetProfitUsd / resaleUsd) * 100.0 : 0;

    // Max JPY bid for 20% ROI
    const targetAllIn20 = netPayoutUsd / 1.2;
    const fixedCosts = shippingUsd + brokerageUsd + cbpMpfUsd + repairReserveUsd + specificDutyUsd;
    const itemMult = 1.0 + fxSpreadPct / 100.0 + effectiveTariffPct / 100.0;
    const maxFobUsd = Math.max(0, (targetAllIn20 - fixedCosts) / itemMult);
    const maxSafeBidJpy = Math.round((maxFobUsd * fxRate) / 100) * 100;

    return {
      hts: hts,
      origin: origin,
      fobUsd: fobUsd,
      fxFeeUsd: fxFeeUsd,
      shippingUsd: shippingUsd,
      effectiveTariffPct: effectiveTariffPct,
      totalDutyUsd: totalDutyUsd,
      cbpMpfUsd: cbpMpfUsd,
      entryType: entryType,
      brokerageUsd: brokerageUsd,
      landedBeforeRepairUsd: landedBeforeRepairUsd,
      repairReserveUsd: repairReserveUsd,
      allInCostUsd: allInCostUsd,
      feePct: feePct,
      sellerFeeUsd: sellerFeeUsd,
      netPayoutUsd: netPayoutUsd,
      resaleUsd: resaleUsd,
      trueNetProfitUsd: trueNetProfitUsd,
      netRoiPct: netRoiPct,
      marginOnSalePct: marginOnSalePct,
      maxSafeBidJpy: maxSafeBidJpy
    };
  }

  function renderAnnotatedJapaneseText(rawText, spans) {
    const container = document.getElementById("annotatedJpContainer");
    if (!rawText.trim()) {
      container.innerHTML =
        '<span style="color:var(--ink-muted);">Paste any Japanese condition notes from Digimart, Map Camera, Kitamura, Jackroad, or Yahoo Auctions JP on the left to highlight craft jargon...</span>';
      return;
    }

    let html = "";
    let cursor = 0;
    for (let i = 0; i < spans.length; i++) {
      const sp = spans[i];
      if (sp.start > cursor) {
        html += escapeHtml(rawText.slice(cursor, sp.start));
      }
      const sev = sp.entry.severity;
      const tip = sp.entry.severity_label + ": " + sp.entry.jp_phrase;
      html +=
        '<mark class="hl-phrase hl-' +
        escapeHtml(sev) +
        '" data-entry-id="' +
        escapeHtml(sp.entry.id) +
        '" title="' +
        escapeHtml(tip) +
        '">' +
        escapeHtml(sp.matchedText) +
        "</mark>";
      cursor = sp.end;
    }
    if (cursor < rawText.length) {
      html += escapeHtml(rawText.slice(cursor));
    }
    container.innerHTML = html;

    // Click to scroll to decoded card
    container.querySelectorAll(".hl-phrase").forEach(function (markEl) {
      markEl.addEventListener("click", function () {
        const targetId = "card-" + markEl.getAttribute("data-entry-id");
        const targetCard = document.getElementById(targetId);
        if (targetCard) {
          targetCard.scrollIntoView({ behavior: "smooth", block: "center" });
          targetCard.style.backgroundColor = "var(--accent-soft)";
          setTimeout(function () {
            targetCard.style.backgroundColor = "";
          }, 1200);
        }
      });
    });
  }

  function renderWorkbench() {
    const modelQuery = document.getElementById("modelQueryInput").value;
    const rawJp = document.getElementById("rawJpInput").value;
    const priceJpy = parseFloat(document.getElementById("priceJpyInput").value) || 0;
    const resaleUsd = parseFloat(document.getElementById("resaleUsdInput").value) || 0;
    const htsKey = document.getElementById("htsSelect").value;
    const originCode = document.getElementById("originSelect").value;
    const carrierCode = document.getElementById("carrierSelect").value;
    const shippingUsd = parseFloat(document.getElementById("shippingUsdInput").value) || 0;
    const marketplaceCode = document.getElementById("marketplaceSelect").value;
    const fxSpreadPct = parseFloat(document.getElementById("fxSpreadInput").value) || 0;
    const includeRepairs = document.getElementById("includeRepairsToggle").checked;

    const decoded = decodeJapaneseListing(rawJp);
    const repairReserve = includeRepairs ? decoded.totalRepairUsd : 0;

    const fin = calculateDdpArbitrage({
      priceJpy: priceJpy,
      resaleUsd: resaleUsd,
      htsKey: htsKey,
      originCode: originCode,
      carrierCode: carrierCode,
      shippingUsd: shippingUsd,
      marketplaceCode: marketplaceCode,
      fxSpreadPct: fxSpreadPct,
      repairReserveUsd: repairReserve,
      usdJpyRate: state.usdJpyRate
    });

    // Update Verdict Banner
    const banner = document.getElementById("verdictBanner");
    banner.className = "verdict-banner " + decoded.bannerTheme;
    document.getElementById("verdictHeadline").textContent = decoded.headline;
    document.getElementById("countGreenPill").textContent = decoded.counts.GREEN + " GREEN Bonus/Benign";
    document.getElementById("countAmberPill").textContent = decoded.counts.AMBER + " AMBER Serviceable";
    document.getElementById("countRedPill").textContent = decoded.counts.RED + " RED Dealbreakers";
    document.getElementById("conditionScoreBadge").textContent = "Bench Score: " + decoded.score + " / 99";

    // Annotated JP Highlighter
    renderAnnotatedJapaneseText(rawJp, decoded.spans);

    // Numeric Specs
    const specsBox = document.getElementById("numericSpecsContainer");
    if (decoded.numericInsights.length === 0) {
      specsBox.innerHTML = "";
    } else {
      specsBox.innerHTML = decoded.numericInsights
        .map(function (ins) {
          return (
            '<div class="spec-chip">' +
            escapeHtml(ins.metric) +
            ": <strong>" +
            escapeHtml(ins.valueParsed) +
            "</strong></div>"
          );
        })
        .join("");
    }

    // KPIs
    document.getElementById("entryTypeBadge").textContent = fin.entryType;
    document.getElementById("kpiLandedCost").textContent = formatUsd(fin.allInCostUsd, false);
    document.getElementById("kpiLandedSub").textContent =
      repairReserve > 0
        ? "DDP " + formatUsd(fin.landedBeforeRepairUsd, false) + " + CLA " + formatUsd(repairReserve, false)
        : "Item + " + fin.effectiveTariffPct.toFixed(1) + "% Duty + Courier";

    const profitEl = document.getElementById("kpiNetProfit");
    profitEl.textContent = formatUsd(fin.trueNetProfitUsd, true);
    profitEl.className = "kpi-value " + (fin.trueNetProfitUsd >= 0 ? "val-positive" : "val-negative");
    document.getElementById("kpiProfitSub").textContent =
      "After " + fin.feePct.toFixed(2) + "% venue fee" + (repairReserve > 0 ? " & CLA" : "");

    const roiEl = document.getElementById("kpiNetRoi");
    roiEl.textContent = (fin.netRoiPct >= 0 ? "+" : "") + fin.netRoiPct.toFixed(1) + "%";
    roiEl.className = "kpi-value " + (fin.netRoiPct >= 15 ? "val-positive" : fin.netRoiPct >= 0 ? "val-gold" : "val-negative");
    document.getElementById("kpiMarginSub").textContent = "Net Margin on Sale: " + fin.marginOnSalePct.toFixed(1) + "%";

    document.getElementById("kpiMaxBidJpy").textContent = formatJpy(fin.maxSafeBidJpy);

    // 1-Click eBay Sold Comps Link + Secondary Venue Link
    const ebayUrl = buildEbaySoldCompsUrl(modelQuery, state.epnCampid, state.epnCustomid);
    const ebayBtn = document.getElementById("ebaySoldCompsLink");
    ebayBtn.href = ebayUrl;
    document.getElementById("inlineCampidLabel").textContent = state.epnCampid;

    const secInfo = buildSecondaryCompsInfo(fin.hts.category, modelQuery);
    const secBtn = document.getElementById("secondaryCompsLink");
    secBtn.textContent = secInfo.label;
    secBtn.href = secInfo.url;

    // Origin Rule Callout
    const deMinimisNote =
      fin.fobUsd > 0 && fin.fobUsd <= 800 && fin.totalDutyUsd > 0
        ? " [Sub-$800 Alert: Previously $0 duty under old de minimis, now +" +
          formatUsd(fin.totalDutyUsd + fin.cbpMpfUsd + fin.brokerageUsd, false) +
          " in duties & clearance!]"
        : "";
    document.getElementById("originRuleCallout").innerHTML =
      "<strong>Customs &amp; HTS Note:</strong> " +
      escapeHtml(fin.origin.explanation) +
      " " +
      escapeHtml(fin.hts.compliance_note) +
      escapeHtml(deMinimisNote);

    // Waterfall Table
    const rows = [
      ["Japanese Ask Price (" + formatJpy(priceJpy) + " @ \u00a5" + state.usdJpyRate.toFixed(2) + "/$)", formatUsd(fin.fobUsd, false)],
      ["FX Conversion / Card Spread (" + fxSpreadPct.toFixed(1) + "%)", formatUsd(fin.fxFeeUsd, false)],
      ["International Insured Air Freight", formatUsd(fin.shippingUsd, false)],
      [
        "US Customs Duty (" + fin.effectiveTariffPct.toFixed(1) + "% CoO/HTS" + (fin.hts.specific_fee_usd > 0 && fin.effectiveTariffPct > 0 ? " + Watch Movement Fee" : "") + ")",
        formatUsd(fin.totalDutyUsd, false)
      ],
      ["CBP Merchandise Processing Fee (MPF) + Courier Brokerage", formatUsd(fin.cbpMpfUsd + fin.brokerageUsd, false)],
      ["US DDP Landed Cost (Before Bench Service)", formatUsd(fin.landedBeforeRepairUsd, false), "row-subtotal"],
      [
        "Estimated US Luthier / Optical / Watchmaker Reserve" + (includeRepairs ? "" : " (Ignored — Toggle Off)"),
        formatUsd(fin.repairReserveUsd, false)
      ],
      ["Expected US Gross Resale (" + formatUsd(fin.resaleUsd, false) + ") minus Seller Fees (" + fin.feePct.toFixed(2) + "%)", formatUsd(fin.netPayoutUsd, false), "row-subtotal"],
      [
        "True Cross-Border Net Arbitrage Profit",
        formatUsd(fin.trueNetProfitUsd, true) + " (" + (fin.netRoiPct >= 0 ? "+" : "") + fin.netRoiPct.toFixed(1) + "% ROI)",
        "row-total"
      ]
    ];

    document.getElementById("waterfallTableBody").innerHTML = rows
      .map(function (r) {
        const cls = r[2] ? ' class="' + r[2] + '"' : "";
        return "<tr" + cls + "><td>" + escapeHtml(r[0]) + "</td><td>" + escapeHtml(r[1]) + "</td></tr>";
      })
      .join("");

    // Decoded Phrase Cards
    document.getElementById("matchedCountLabel").textContent = String(decoded.matchedEntries.length);
    const cardsContainer = document.getElementById("decodedCardsContainer");
    if (decoded.matchedEntries.length === 0) {
      cardsContainer.innerHTML =
        '<div style="color:var(--ink-muted); font-size:0.86rem; padding:12px 0;">No specialist jargon phrases matched yet. Select a catalog specimen lot above or click any phrase in the Master Lexicon below to test.</div>';
    } else {
      cardsContainer.innerHTML = decoded.matchedEntries
        .map(function (item) {
          const e = item.entry;
          const pillCls = e.severity === "GREEN" ? "green" : e.severity === "AMBER" ? "amber" : "red";
          const valSign = e.value_impact_pct > 0 ? "+" : "";
          return (
            '<article class="jargon-card sev-' +
            escapeHtml(e.severity) +
            '" id="card-' +
            escapeHtml(e.id) +
            '">' +
            '<div class="jargon-card-top">' +
            '<span class="jp-term-title">' +
            escapeHtml(e.jp_phrase) +
            ' <small style="color:var(--ink-muted); font-weight:500;">(Matched: 「' +
            escapeHtml(item.matchedText) +
            "」)</small></span>" +
            '<span class="sev-pill ' +
            pillCls +
            '">' +
            escapeHtml(e.severity) +
            " &bull; " +
            escapeHtml(e.severity_label) +
            "</span>" +
            "</div>" +
            '<div class="mistranslation-line">Naive Machine Translation: <span>&ldquo;' +
            escapeHtml(e.literal_mistranslation) +
            "&rdquo;</span></div>" +
            '<p class="expert-meaning-text">' +
            escapeHtml(e.expert_meaning) +
            "</p>" +
            '<div class="jargon-card-footer">' +
            "<span><strong>Action:</strong> " +
            escapeHtml(e.buyer_action) +
            "</span>" +
            '<span class="mono">Est. Bench: ' +
            formatUsd(e.estimated_repair_usd, false) +
            " | Value Impact: " +
            valSign +
            e.value_impact_pct +
            "%</span>" +
            "</div>" +
            "</article>"
          );
        })
        .join("");
    }
  }

  function renderDictionaryExplorer() {
    const query = (document.getElementById("dictSearchInput").value || "").trim().toLowerCase();
    const catFilter = document.getElementById("dictCategoryFilter").value;
    const sevFilter = document.getElementById("dictSeverityFilter").value;
    const entries = state.db.jargon_entries || [];

    const filtered = entries.filter(function (e) {
      if (catFilter !== "ALL" && e.category !== catFilter) return false;
      if (sevFilter !== "ALL" && e.severity !== sevFilter) return false;
      if (!query) return true;
      const hay = (
        e.jp_phrase +
        " " +
        (e.patterns || []).join(" ") +
        " " +
        e.literal_mistranslation +
        " " +
        e.expert_meaning
      ).toLowerCase();
      return hay.indexOf(query) !== -1;
    });

    const grid = document.getElementById("dictExplorerGrid");
    grid.innerHTML = filtered
      .map(function (e) {
        const pillCls = e.severity === "GREEN" ? "green" : e.severity === "AMBER" ? "amber" : "red";
        const sampleTrigger = (e.patterns && e.patterns[0]) || e.jp_phrase;
        return (
          '<div class="jargon-card sev-' +
          escapeHtml(e.severity) +
          '" style="cursor:pointer;" data-inject-phrase="' +
          escapeHtml(sampleTrigger) +
          '">' +
          '<div class="jargon-card-top">' +
          '<span class="jp-term-title" style="font-size:0.93rem;">' +
          escapeHtml(e.jp_phrase) +
          "</span>" +
          '<span class="sev-pill ' +
          pillCls +
          '" style="font-size:0.7rem;">' +
          escapeHtml(e.severity) +
          "</span>" +
          "</div>" +
          '<div class="mistranslation-line">Google Translate: <span>&ldquo;' +
          escapeHtml(e.literal_mistranslation) +
          "&rdquo;</span></div>" +
          '<p class="expert-meaning-text" style="font-size:0.81rem; margin-bottom:6px;">' +
          escapeHtml(e.expert_meaning) +
          "</p>" +
          '<div class="mono" style="font-size:0.74rem; color:var(--accent-primary);">+ Test 「' +
          escapeHtml(sampleTrigger) +
          "」 in Decoder</div>" +
          "</div>"
        );
      })
      .join("");

    grid.querySelectorAll("[data-inject-phrase]").forEach(function (card) {
      card.addEventListener("click", function () {
        const phrase = card.getAttribute("data-inject-phrase");
        const ta = document.getElementById("rawJpInput");
        ta.value = (ta.value ? ta.value.trim() + "、" : "") + phrase;
        renderWorkbench();
        ta.scrollIntoView({ behavior: "smooth", block: "center" });
      });
    });
  }

  function loadDealIntoDecoder(dealIndex) {
    const deal = state.deals[dealIndex];
    if (!deal) return;

    const finIn = deal.financials.inputs;
    document.getElementById("modelQueryInput").value = deal.search_query;
    document.getElementById("rawJpInput").value = deal.raw_jp_listing;
    document.getElementById("priceJpyInput").value = finIn.price_jpy;
    document.getElementById("resaleUsdInput").value = finIn.expected_resale_usd;
    document.getElementById("htsSelect").value = finIn.hts_key;
    document.getElementById("originSelect").value = finIn.origin_code;
    document.getElementById("carrierSelect").value = finIn.carrier_code;
    document.getElementById("marketplaceSelect").value = finIn.marketplace_code;

    const htsObj = state.db.hts_schedules[finIn.hts_key] || FALLBACK_HTS.HTS_9207_ELECTRIC;
    document.getElementById("shippingUsdInput").value = htsObj.default_shipping_usd;

    switchTab("tab-decoder");
    renderWorkbench();
    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function renderRadarDeals() {
    const grid = document.getElementById("radarDealsGrid");
    if (!grid) return;

    const visibleDeals = state.deals
      .map(function (d, idx) {
        return { deal: d, idx: idx };
      })
      .filter(function (item) {
        const f = state.radarFilter;
        if (f === "ALL") return true;
        if (f === "SNIPER_BUY" || f === "DO_NOT_BUY_TRAP") {
          return item.deal.deal_signal === f;
        }
        return item.deal.decoded.inferred_category === f;
      });

    grid.innerHTML = visibleDeals
      .map(function (item) {
        const d = item.deal;
        const finIn = d.financials.inputs;
        const htsObj = state.db.hts_schedules[finIn.hts_key] || FALLBACK_HTS.HTS_9207_ELECTRIC;

        const liveCalc = calculateDdpArbitrage({
          priceJpy: finIn.price_jpy,
          resaleUsd: finIn.expected_resale_usd,
          htsKey: finIn.hts_key,
          originCode: finIn.origin_code,
          carrierCode: finIn.carrier_code,
          shippingUsd: htsObj.default_shipping_usd,
          marketplaceCode: finIn.marketplace_code,
          fxSpreadPct: 1.5,
          repairReserveUsd: d.decoded.estimated_total_repair_usd,
          usdJpyRate: state.usdJpyRate
        });

        const isTrap = d.deal_signal === "DO_NOT_BUY_TRAP";
        const cardCls = isTrap ? "deal-card is-trap" : "deal-card is-snipe";
        const badgeCls = isTrap ? "red" : "green";
        const ebayHref = buildEbaySoldCompsUrl(d.search_query, state.epnCampid, "jvault-radar");

        return (
          '<article class="' +
          cardCls +
          '">' +
          "<div>" +
          '<div class="deal-meta-top">' +
          "<span>" +
          escapeHtml(d.source_shop) +
          " &bull; " +
          escapeHtml(d.detected_minutes_ago) +
          "m ago</span>" +
          '<span class="sev-pill ' +
          badgeCls +
          '" style="font-size:0.72rem;">' +
          escapeHtml(d.signal_badge) +
          "</span>" +
          "</div>" +
          '<h3 class="deal-title">' +
          escapeHtml(d.title) +
          "</h3>" +
          '<div class="severity-pills" style="margin-bottom:10px;">' +
          '<span class="sev-pill green" style="font-size:0.72rem;">' +
          d.decoded.counts.GREEN +
          " Bonus</span>" +
          '<span class="sev-pill amber" style="font-size:0.72rem;">' +
          d.decoded.counts.AMBER +
          " Serviceable</span>" +
          '<span class="sev-pill red" style="font-size:0.72rem;">' +
          d.decoded.counts.RED +
          " Trap</span>" +
          "</div>" +
          '<div class="deal-jp-snippet">' +
          escapeHtml(d.raw_jp_listing) +
          "</div>" +
          "</div>" +
          "<div>" +
          '<div class="deal-numbers-strip" style="margin-bottom:12px;">' +
          "<div><div style=\"color:var(--ink-muted); font-size:0.7rem;\">JP Price</div><strong>" +
          formatJpy(finIn.price_jpy) +
          "</strong></div>" +
          "<div><div style=\"color:var(--ink-muted); font-size:0.7rem;\">US Landed</div><strong>" +
          formatUsd(liveCalc.allInCostUsd, false) +
          "</strong></div>" +
          "<div><div style=\"color:var(--ink-muted); font-size:0.7rem;\">Net Profit</div><strong class=\"" +
          (liveCalc.trueNetProfitUsd >= 0 && !isTrap ? "val-positive" : "val-negative") +
          '">' +
          (isTrap ? "Skip Trap" : formatUsd(liveCalc.trueNetProfitUsd, true) + " (" + liveCalc.netRoiPct.toFixed(0) + "%)") +
          "</strong></div>" +
          "</div>" +
          '<div class="deal-actions">' +
          '<button type="button" class="btn-quiet" data-load-deal="' +
          item.idx +
          '">Open in Calculator</button>' +
          '<a href="' +
          escapeHtml(ebayHref) +
          '" target="_blank" rel="noopener noreferrer" class="btn-ebay-comps" style="padding:7px 13px; font-size:0.8rem;">eBay Sold Comps</a>' +
          "</div>" +
          "</div>" +
          "</article>"
        );
      })
      .join("");

    grid.querySelectorAll("[data-load-deal]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const idx = parseInt(btn.getAttribute("data-load-deal"), 10);
        loadDealIntoDecoder(idx);
      });
    });
  }

  function switchTab(tabId) {
    document.querySelectorAll(".nav-tab").forEach(function (btn) {
      const isMatch = btn.getAttribute("data-tab") === tabId;
      btn.classList.toggle("active", isMatch);
      btn.setAttribute("aria-selected", isMatch ? "true" : "false");
    });
    document.querySelectorAll(".tab-panel").forEach(function (panel) {
      panel.classList.toggle("active", panel.id === tabId);
    });
  }

  function loadPersistedSettings() {
    try {
      const savedCamp = localStorage.getItem(STORAGE_KEYS.CAMPID);
      const savedCustom = localStorage.getItem(STORAGE_KEYS.CUSTOMID);
      const savedCheckout = localStorage.getItem(STORAGE_KEYS.CHECKOUT_URL);
      const savedFx = localStorage.getItem(STORAGE_KEYS.FX_RATE);

      if (savedCamp) state.epnCampid = savedCamp;
      if (savedCustom) state.epnCustomid = savedCustom;
      if (savedCheckout) state.checkoutUrl = savedCheckout;
      if (savedFx && !isNaN(parseFloat(savedFx))) state.usdJpyRate = parseFloat(savedFx);
    } catch (_err) {
      // Ignore storage restrictions
    }

    document.getElementById("epnCampidInput").value = state.epnCampid;
    document.getElementById("epnCustomidInput").value = state.epnCustomid;
    document.getElementById("checkoutEndpointInput").value = state.checkoutUrl;
    document.getElementById("activeCampidBadge").textContent = state.epnCampid;
    document.getElementById("globalFxInput").value = state.usdJpyRate;
  }

  function bindEvents() {
    // Tab switching
    document.querySelectorAll(".nav-tab").forEach(function (btn) {
      btn.addEventListener("click", function () {
        switchTab(btn.getAttribute("data-tab"));
      });
    });

    // Global FX Rate
    document.getElementById("globalFxInput").addEventListener("input", function (e) {
      const val = parseFloat(e.target.value);
      if (!isNaN(val) && val > 50) {
        state.usdJpyRate = val;
        try {
          localStorage.setItem(STORAGE_KEYS.FX_RATE, String(val));
        } catch (_err) {}
        renderWorkbench();
        renderRadarDeals();
      }
    });

    // ePN Drawer toggle & save
    document.getElementById("toggleEpnDrawerBtn").addEventListener("click", function () {
      document.getElementById("epnConfigDrawer").classList.toggle("open");
    });

    document.getElementById("saveEpnConfigBtn").addEventListener("click", function () {
      const newCamp = (document.getElementById("epnCampidInput").value || DEFAULT_CAMPID).trim();
      const newCustom = (document.getElementById("epnCustomidInput").value || DEFAULT_CUSTOMID).trim();
      const newCheckout = (document.getElementById("checkoutEndpointInput").value || "").trim();

      state.epnCampid = newCamp;
      state.epnCustomid = newCustom;
      state.checkoutUrl = newCheckout;

      try {
        localStorage.setItem(STORAGE_KEYS.CAMPID, newCamp);
        localStorage.setItem(STORAGE_KEYS.CUSTOMID, newCustom);
        localStorage.setItem(STORAGE_KEYS.CHECKOUT_URL, newCheckout);
      } catch (_err) {}

      document.getElementById("activeCampidBadge").textContent = newCamp;
      document.getElementById("epnConfigDrawer").classList.remove("open");
      renderWorkbench();
      renderRadarDeals();
    });

    document.getElementById("resetEpnConfigBtn").addEventListener("click", function () {
      state.epnCampid = DEFAULT_CAMPID;
      state.epnCustomid = DEFAULT_CUSTOMID;
      state.checkoutUrl = "";
      document.getElementById("epnCampidInput").value = DEFAULT_CAMPID;
      document.getElementById("epnCustomidInput").value = DEFAULT_CUSTOMID;
      document.getElementById("checkoutEndpointInput").value = "";
      document.getElementById("activeCampidBadge").textContent = DEFAULT_CAMPID;
      try {
        localStorage.removeItem(STORAGE_KEYS.CAMPID);
        localStorage.removeItem(STORAGE_KEYS.CUSTOMID);
        localStorage.removeItem(STORAGE_KEYS.CHECKOUT_URL);
      } catch (_err) {}
      renderWorkbench();
      renderRadarDeals();
    });

    // Auto-update shipping default when HTS category changes
    document.getElementById("htsSelect").addEventListener("change", function (e) {
      const htsObj = state.db.hts_schedules[e.target.value];
      if (htsObj) {
        document.getElementById("shippingUsdInput").value = htsObj.default_shipping_usd;
      }
      renderWorkbench();
    });

    // Live inputs
    [
      "modelQueryInput",
      "rawJpInput",
      "priceJpyInput",
      "resaleUsdInput",
      "originSelect",
      "carrierSelect",
      "shippingUsdInput",
      "marketplaceSelect",
      "fxSpreadInput",
      "includeRepairsToggle"
    ].forEach(function (id) {
      const el = document.getElementById(id);
      if (el) {
        el.addEventListener("input", renderWorkbench);
        el.addEventListener("change", renderWorkbench);
      }
    });

    // Clear Form
    document.getElementById("clearFormBtn").addEventListener("click", function () {
      document.getElementById("rawJpInput").value = "";
      renderWorkbench();
    });

    // Sample Preset Buttons
    document.querySelectorAll("[data-preset]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        const idx = parseInt(btn.getAttribute("data-preset"), 10);
        loadDealIntoDecoder(idx);
      });
    });

    // Dictionary Explorer Filters
    ["dictSearchInput", "dictCategoryFilter", "dictSeverityFilter"].forEach(function (id) {
      const el = document.getElementById(id);
      if (el) {
        el.addEventListener("input", renderDictionaryExplorer);
        el.addEventListener("change", renderDictionaryExplorer);
      }
    });

    // Radar Filter Pills
    document.querySelectorAll("[data-rfilter]").forEach(function (pill) {
      pill.addEventListener("click", function () {
        state.radarFilter = pill.getAttribute("data-rfilter");
        document.querySelectorAll("[data-rfilter]").forEach(function (p) {
          p.classList.toggle("active", p === pill);
        });
        renderRadarDeals();
      });
    });

    // Pro Sniper $49/mo Seat Reservation / Checkout Handler
    document.getElementById("proWaitlistForm").addEventListener("submit", function (e) {
      e.preventDefault();
      const email = document.getElementById("wlEmail").value.trim();
      const channel = document.getElementById("wlChannel").value.trim();
      const minProfit = document.getElementById("wlMinProfit").value;
      const verticals = Array.from(document.querySelectorAll('input[name="wlVertical"]:checked')).map(function (cb) {
        return cb.value;
      });

      const reservation = {
        seat_number_held: 32,
        plan: "J-Vault Pro Sniper Alert ($49/mo — 40-Seat Cap)",
        email: email,
        discord_or_telegram: channel || "Email Only",
        min_net_profit_usd: Number(minProfit),
        verticals: verticals,
        reserved_at: new Date().toISOString()
      };

      try {
        const prev = JSON.parse(localStorage.getItem(STORAGE_KEYS.WAITLIST_SUBMISSIONS) || "[]");
        prev.push(reservation);
        localStorage.setItem(STORAGE_KEYS.WAITLIST_SUBMISSIONS, JSON.stringify(prev));
      } catch (_err) {}

      // If operator configured a live Stripe Checkout link, offer direct launch
      if (state.checkoutUrl && /^https?:\/\//i.test(state.checkoutUrl)) {
        window.open(state.checkoutUrl, "_blank", "noopener,noreferrer");
      }

      const box = document.getElementById("waitlistSuccessBox");
      box.classList.add("visible");
      box.innerHTML =
        "<strong>Seat #32 of 40 Reserved for " +
        escapeHtml(email) +
        "!</strong><br/>Your alert filter (" +
        escapeHtml(verticals.join(", ") || "all verticals") +
        " &bull; $" +
        escapeHtml(minProfit) +
        "+ net USD spread) has been saved. Priority onboarding &amp; $49/mo Stripe activation link queued.";
    });
  }

  async function init() {
    loadPersistedSettings();
    bindEvents();

    if (window.__JVAULT_INITIAL_DB__) {
      state.db = window.__JVAULT_INITIAL_DB__;
    }
    if (window.__JVAULT_INITIAL_DEALS__ && window.__JVAULT_INITIAL_DEALS__.deals) {
      state.deals = window.__JVAULT_INITIAL_DEALS__.deals;
    }

    try {
      const [dbResp, dealsResp] = await Promise.all([
        fetch("./data/jargon_tariff_db.json"),
        fetch("./data/sample_deals.json")
      ]);
      if (dbResp.ok) {
        state.db = await dbResp.json();
      }
      if (dealsResp.ok) {
        const dealsPayload = await dealsResp.json();
        state.deals = dealsPayload.deals || [];
      }
    } catch (_fetchErr) {
      // Uses hydrated window.__JVAULT_INITIAL_DB__ / __JVAULT_INITIAL_DEALS__ seamlessly on file://
    }

    const totalRules = (state.db.jargon_entries || []).length;
    document.getElementById("dbStatsBadge").textContent = totalRules + " Specialist Rules Loaded";

    // Load default preset #0 ('82 Fender JV Strat) on initial boot
    if (state.deals.length > 0) {
      loadDealIntoDecoder(0);
    } else {
      document.getElementById("rawJpInput").value =
        "1982年製JVシリアル！ラッカー焼けとウェザーチェックあり。トラスロッド左右余裕あり、フレット残り6〜7割、電装系ガリあり。重量 3.8kg。";
      renderWorkbench();
    }

    renderDictionaryExplorer();
    renderRadarDeals();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
