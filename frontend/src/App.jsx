import { useState, useRef, useEffect } from "react";
import { useLang, bi, pn, LanguageToggle } from "./i18n.jsx";
import NorthChart from "./NorthChart.jsx";
import AskModule from "./AskModule.jsx";

const API_BASE = import.meta.env?.VITE_API_BASE_URL || (import.meta.env.PROD ? "" : "http://127.0.0.1:8000");

const initialForm = {
  name: "Arjun Sharma",
  birth_date: "1995-10-24",
  birth_time: "10:30",
  location: "New Delhi, Delhi, India",
  latitude: "28.6139",
  longitude: "77.2090",
  timezone_name: "Asia/Kolkata",
  utc_offset: "",
};

const ZODIAC_SIGNS = [
  "Aries (मेष)", "Taurus (वृषभ)", "Gemini (मिथुन)", "Cancer (कर्क)",
  "Leo (सिंह)", "Virgo (कन्या)", "Libra (तुला)", "Scorpio (वृश्चिक)",
  "Sagittarius (धनु)", "Capricorn (मकर)", "Aquarius (कुंभ)", "Pisces (मीन)"
];

const WEEKDAY_NAMES = [
  "सोमवार (Monday)",
  "मंगलवार (Tuesday)",
  "बुधवार (Wednesday)",
  "गुरुवार (Thursday)",
  "शुक्रवार (Friday)",
  "शनिवार (Saturday)",
  "रविवार (Sunday)",
];

const TITHI_NAMES = [
  "प्रतिपदा (Pratipada)", "द्वितीया (Dwitiya)", "तृतीया (Tritiya)", "चतुर्थी (Chaturthi)",
  "पंचमी (Panchami)", "षष्ठी (Shashthi)", "सप्तमी (Saptami)", "अष्टमी (Ashtami)",
  "नवमी (Navami)", "दशमी (Dashami)", "एकादशी (Ekadashi)", "द्वादशी (Dwadashi)",
  "त्रयोदशी (Trayodashi)", "चतुर्दशी (Chaturdashi)",
];

const NAKSHATRA_DATA = [
  ["अश्विनी (Ashwini)", "Ketu"], ["भरणी (Bharani)", "Venus"], ["कृत्तिका (Krittika)", "Sun"],
  ["रोहिणी (Rohini)", "Moon"], ["मृगशिरा (Mrigashira)", "Mars"], ["आर्द्रा (Ardra)", "Rahu"],
  ["पुनर्वसु (Punarvasu)", "Jupiter"], ["पुष्य (Pushya)", "Saturn"], ["आश्लेषा (Ashlesha)", "Mercury"],
  ["मघा (Magha)", "Ketu"], ["पूर्वा फाल्गुनी (Purva Phalguni)", "Venus"], ["उत्तरा फाल्गुनी (Uttara Phalguni)", "Sun"],
  ["हस्त (Hasta)", "Moon"], ["चित्रा (Chitra)", "Mars"], ["स्वाति (Swati)", "Rahu"],
  ["विशाखा (Vishakha)", "Jupiter"], ["अनुराधा (Anuradha)", "Saturn"], ["ज्येष्ठा (Jyeshtha)", "Mercury"],
  ["मूल (Mula)", "Ketu"], ["पूर्वाषाढ़ा (Purva Ashadha)", "Venus"], ["उत्तराषाढ़ा (Uttara Ashadha)", "Sun"],
  ["श्रवण (Shravana)", "Moon"], ["धनिष्ठा (Dhanishta)", "Mars"], ["शतभिषा (Shatabhisha)", "Rahu"],
  ["पूर्वाभाद्रपद (Purva Bhadrapada)", "Jupiter"], ["उत्तराभाद्रपद (Uttara Bhadrapada)", "Saturn"], ["रेवती (Revati)", "Mercury"],
];

const YOGA_NAMES = [
  "विष्कुंभ (Vishkumbha)", "प्रीति (Priti)", "आयुष्मान (Ayushman)", "सौभाग्य (Saubhagya)",
  "शोभन (Shobhana)", "अतिगंड (Atiganda)", "सुकर्मा (Sukarma)", "धृति (Dhriti)",
  "शूल (Shula)", "गंड (Ganda)", "वृद्धि (Vriddhi)", "ध्रुव (Dhruva)",
  "व्याघात (Vyaghata)", "हर्षण (Harshana)", "वज्र (Vajra)", "सिद्धि (Siddhi)",
  "व्यतीपात (Vyatipata)", "वरीयान (Variyana)", "परिघ (Parigha)", "शिव (Shiva)",
  "सिद्ध (Siddha)", "साध्य (Sadhya)", "शुभ (Shubha)", "शुक्ल (Shukla)",
  "ब्रह्म (Brahma)", "इंद्र (Indra)", "वैधृति (Vaidhriti)",
];

const MOVABLE_KARANAS = [
  "बव (Bava)", "बालव (Balava)", "कौलव (Kaulava)", "तैतिल (Taitila)",
  "गर (Gara)", "वणिज (Vanija)", "विष्टि / भद्रा (Vishti)",
];

function formatPanchang(panchang, lang = "hi") {
  const t = (hi, en) => (lang === "hi" ? hi : en);
  if (!panchang) return null;
  let tithiLabel = panchang.tithi?.name || "—";
  if (typeof panchang.tithi === "number") {
    const idx = panchang.tithi;
    const pakshaLabel = panchang.paksha === "Krishna" ? t("कृष्ण पक्ष", "Krishna Paksha") : t("शुक्ल पक्ष", "Shukla Paksha");
    if (idx === 15) {
      tithiLabel = `${pakshaLabel} · ${t("पूर्णिमा", "Purnima")}`;
    } else if (idx === 30) {
      tithiLabel = `${pakshaLabel} · ${t("अमावस्या", "Amavasya")}`;
    } else {
      const pos = ((idx - 1) % 15);
      tithiLabel = `${pakshaLabel} · ${bi(TITHI_NAMES[pos], lang) || `${t("तिथि", "Tithi")} ${idx}`}`;
    }
  }

  let nakshatraLabel = panchang.nakshatra?.name || "—";
  let nakshatraLord = panchang.nakshatra?.lord || "";
  if (typeof panchang.nakshatra === "number") {
    const entry = NAKSHATRA_DATA[panchang.nakshatra - 1];
    if (entry) {
      nakshatraLabel = bi(entry[0], lang);
      nakshatraLord = entry[1];
      if (panchang.nakshatra_pada) {
        nakshatraLabel = `${nakshatraLabel} (${t("चरण", "Pada")} ${panchang.nakshatra_pada})`;
      }
    }
  }

  let yogaLabel = panchang.yoga?.name || "—";
  if (typeof panchang.yoga === "number") {
    yogaLabel = bi(YOGA_NAMES[panchang.yoga - 1], lang) || `${t("योग", "Yoga")} ${panchang.yoga}`;
  }

  let karanaLabel = panchang.karana?.name || "—";
  if (typeof panchang.karana === "number") {
    const k = panchang.karana;
    if (k === 1) karanaLabel = bi("किंस्तुघ्न (Kimstughna)", lang);
    else if (k >= 2 && k <= 57) karanaLabel = bi(MOVABLE_KARANAS[(k - 2) % 7], lang);
    else if (k === 58) karanaLabel = bi("शकुनि (Shakuni)", lang);
    else if (k === 59) karanaLabel = bi("चतुष्पाद (Chatushpada)", lang);
    else if (k === 60) karanaLabel = bi("नाग (Naga)", lang);
  }

  const vaarLabel = bi(panchang.vaar || (typeof panchang.weekday === "number" ? WEEKDAY_NAMES[panchang.weekday] : "—"), lang);
  return { tithiLabel, nakshatraLabel, nakshatraLord, yogaLabel, karanaLabel, vaarLabel };
}

function renderInlineFormatting(line) {
  const parts = line.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx} style={{ color: "#1e1b4b" }}>{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={idx} style={{ color: "#64748b" }}>{part.slice(1, -1)}</em>;
    }
    return part;
  });
}

function renderFormattedReading(text) {
  return text.split("\n").map((line, idx) => {
    const trimmed = line.trim();
    if (!trimmed) return <div key={idx} style={{ height: 8 }} />;
    if (trimmed.startsWith("### ")) {
      return (
        <h4 key={idx} style={{ margin: "14px 0 6px", fontSize: 15.5, color: "#4338ca", fontWeight: 800 }}>
          {renderInlineFormatting(trimmed.slice(4))}
        </h4>
      );
    }
    return (
      <p key={idx} style={{ margin: "0 0 6px", lineHeight: 1.75 }}>
        {renderInlineFormatting(line)}
      </p>
    );
  });
}

// ── North Indian Kundali & Divisional Charts Visualizer (D1 to D24) ────────
function KundaliChart({ chart }) {
  const { lang, t } = useLang();
  const [selectedVarga, setSelectedVarga] = useState("D1");

  const vargas = chart.divisional_charts || {};
  const d1Occupants = (() => {
    const occ = {};
    for (let h = 1; h <= 12; h++) occ[h] = [];
    Object.entries(chart.planetary_positions || {}).forEach(([p, d]) => {
      if (d.house >= 1 && d.house <= 12) occ[d.house].push(p);
    });
    return occ;
  })();
  const current = vargas[selectedVarga] || {
    name: "Rashi (Lagna)",
    name_hi: "राशि (लग्न)",
    lagna_sign: chart.ascendant_sign || 1,
    house_occupants: d1Occupants,
  };
  const lagnaSign = current.lagna_sign || chart.ascendant_sign || 1;

  const vargaList = [
    ["D1", "Lagna", "लग्न", "Overall life", "समग्र जीवन"],
    ["D2", "Hora", "होरा", "Wealth", "धन"],
    ["D3", "Drekkana", "द्रेष्काण", "Siblings & courage", "भाई-बहन व साहस"],
    ["D4", "Chaturthamsha", "चतुर्थांश", "Property & home", "संपत्ति व घर"],
    ["D7", "Saptamsha", "सप्तांश", "Children", "संतान"],
    ["D9", "Navamsha", "नवांश", "Spouse & dharma", "जीवनसाथी व धर्म"],
    ["D10", "Dashamsha", "दशमांश", "Career & status", "करियर व पद"],
    ["D12", "Dwadashamsha", "द्वादशांश", "Parents", "माता-पिता"],
    ["D16", "Shodashamsha", "षोडशांश", "Vehicles & comforts", "वाहन व सुख"],
    ["D20", "Vimshamsha", "विंशांश", "Spiritual practice", "उपासना"],
    ["D24", "Siddhamsha", "सिद्धांश", "Education", "शिक्षा"],
  ];
  const active = vargaList.find((v) => v[0] === selectedVarga);
  const [signEn, signHi] = (ZODIAC_SIGNS[lagnaSign - 1].match(/^(.*) \((.*)\)$/) || []).slice(1); // "Aries (मेष)"
  const sign = lang === "hi" ? signHi : signEn;

  return (
    <div style={{ background: "#fff", border: "1.5px solid #e2e8f0", borderRadius: 16, padding: 20, margin: "16px 0 24px", boxShadow: "0 4px 20px rgba(0,0,0,0.04)" }}>
      <div style={{ marginBottom: 14 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: "#475569", marginBottom: 8 }}>
          📊 {t("वर्ग चक्र चुनें (D1 से D24)", "Choose a chart (D1 to D24)")}
        </div>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap" }}>
          {vargaList.map((v) => (
            <button
              key={v[0]}
              type="button"
              onClick={() => setSelectedVarga(v[0])}
              title={t(v[4], v[3])}
              style={{
                padding: "6px 12px", borderRadius: 16, fontSize: 12,
                border: selectedVarga === v[0] ? "1.5px solid #4f46e5" : "1px solid #cbd5e1",
                background: selectedVarga === v[0] ? "#4f46e5" : "#f8fafc",
                color: selectedVarga === v[0] ? "#fff" : "#334155",
                fontWeight: selectedVarga === v[0] ? 700 : 500,
              }}
            >
              {v[0]} {t(v[2], v[1])}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12, flexWrap: "wrap", gap: 8 }}>
        <div>
          <h4 style={{ margin: 0, color: "#1e293b", fontSize: 16 }}>🏛️ {t(`${selectedVarga} — ${active[2]}`, `${selectedVarga} — ${active[1]}`)}</h4>
          <span style={{ fontSize: 12, color: "#64748b" }}>{t("विषय", "Studies")}: {t(active[4], active[3])}</span>
        </div>
        <span style={{ fontSize: 12, background: "#f1f5f9", padding: "4px 10px", borderRadius: 20, color: "#475569", fontWeight: 600 }}>
          {t("लग्न", "Ascendant")}: {sign}
        </span>
      </div>

      <NorthChart
        lagnaSign={lagnaSign}
        occupants={current.house_occupants || {}}
        isRetro={(p) => selectedVarga === "D1" && Boolean(chart.planetary_positions?.[p]?.is_retrograde)}
      />
      <p style={{ textAlign: "center", fontSize: 11.5, color: "#94a3b8", margin: "8px 0 0" }}>
        {t("मध्य के ऊपर का खाना = लग्न (भाव 1); छोटी संख्या = राशि; (व) = वक्री", "Top centre = Ascendant (house 1); small number = zodiac sign; (R) = retrograde")}
      </p>
    </div>
  );
}

function DecisionMatrix({ items }) {
  const { lang, t } = useLang();
  if (!items.length) return null;
  const tone = { YES: ["#22c55e", "#dcfce7", "#15803d"], AVOID: ["#ef4444", "#fee2e2", "#b91c1c"] };
  return (
    <div style={{ background: "#fff", borderRadius: 16, padding: 20, border: "1px solid #e2e8f0", marginTop: 20 }}>
      <h4 style={{ margin: "0 0 12px", fontSize: 15, color: "#1e293b" }}>⚡ {t("इस वर्ष के त्वरित निर्णय", "Quick decisions for this year")}</h4>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 12 }}>
        {items.map((item) => {
          const [border, badgeBg, badgeColor] = tone[item.verdict_code] || ["#f59e0b", "#fef3c7", "#b45309"];
          return (
            <div key={item.id} style={{ padding: 14, background: "#f8fafc", borderRadius: 12, border: "1px solid #e2e8f0", borderLeft: `5px solid ${border}` }}>
              <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
                <strong style={{ fontSize: 13.5, color: "#1e293b" }}>{item.question?.[lang]}</strong>
                <span style={{ padding: "2px 10px", borderRadius: 12, fontSize: 11.5, fontWeight: 800, background: badgeBg, color: badgeColor, whiteSpace: "nowrap", height: "fit-content" }}>{item.verdict?.[lang]}</span>
              </div>
              <p style={{ margin: "6px 0 0", fontSize: 12, color: "#64748b", lineHeight: 1.5 }}>{item.reason?.[lang]}</p>
              <div style={{ marginTop: 8, display: "grid", gap: 6, fontSize: 12, lineHeight: 1.5 }}>
                {item.lal_kitab ? (
                  <div style={{ background: "#fff", borderLeft: "4px solid #059669", borderRadius: 6, padding: "6px 10px", color: "#14532d" }}>
                    📖 <strong>{t("लाल किताब उपाय", "Lal Kitab remedy")}</strong> ({pn(item.lal_kitab.planet, lang)}, {t(`भाव ${item.lal_kitab.house}`, `house ${item.lal_kitab.house}`)}): {item.lal_kitab[lang].upay}
                    {item.lal_kitab[lang].parhez && <div style={{ color: "#92400e", marginTop: 2 }}>⚠️ {t("परहेज़", "Caution")}: {item.lal_kitab[lang].parhez}</div>}
                  </div>
                ) : (
                  <div style={{ color: "#64748b" }}>📖 {t("लाल किताब: इस विषय के ग्रह सहायक हैं — विशेष उपाय आवश्यक नहीं।", "Lal Kitab: the planets for this topic are supportive — no special remedy needed.")}</div>
                )}
                {item.nadi?.[lang]?.upay && (
                  <div style={{ background: "#fff", borderLeft: "4px solid #4f46e5", borderRadius: 6, padding: "6px 10px", color: "#1e1b4b" }}>
                    🧭 <strong>{t("नाड़ी उपाय", "Nadi remedy")}</strong>: {item.nadi[lang].upay}
                    {item.nadi[lang].parhez && <div style={{ color: "#92400e", marginTop: 2 }}>⚠️ {t("परहेज़", "Caution")}: {item.nadi[lang].parhez}</div>}
                    {item.nadi.best_period && <div style={{ marginTop: 2 }}>⏳ {t("आगे बढ़ने का अनुकूल समय", "Best period to act")}: <strong>{item.nadi.best_period[lang]}</strong></div>}
                  </div>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── MODULE 3: UPAY (स्वास्थ्य, धन, करियर आदि संपूर्ण उपाय व परहेज) ────────────
const DASHA_UPAY = {
  Jupiter: ["बृहस्पतिवार को चने की दाल व हल्दी का दान दें, गुरुजनों का आशीर्वाद लें।", "On Thursdays donate chana dal and turmeric; seek the blessings of teachers and elders."],
  Saturn: ["शनिवार को तिल या सरसों के तेल का छायापात्र दान करें, सफाई कर्मियों का सम्मान करें।", "On Saturdays donate sesame or mustard oil (chhaya-patra) and respect sanitation workers."],
  Mercury: ["बुधवार को हरी मूंग अथवा हरे वस्त्रों का दान दें, कन्याओं को मिष्ठान खिलाएं।", "On Wednesdays donate green moong or green clothes; offer sweets to young girls."],
  Venus: ["शुक्रवार को गाय को सफेद पेड़ा या ज्वार खिलाएं, परफ्यूम/स्वच्छता रखें।", "On Fridays feed a cow white sweet or millet; keep yourself clean and well-groomed."],
  Mars: ["मंगलवार को मीठी रोटियां या गुड़-चना बंदरों/जरूरतमंदों को दें।", "On Tuesdays give sweet rotis or jaggery-chana to monkeys or the needy."],
  Moon: ["सोमवार को कच्चा दूध या जल शिवलिंग पर अर्पित करें, माता का आशीर्वाद लें।", "On Mondays offer raw milk or water at a Shiva lingam; seek your mother's blessings."],
  Sun: ["नित्य प्रातः तांबे के लोटे से सूर्य को जल दें, पिता का सम्मान रखें।", "Every morning offer water to the Sun from a copper pot; respect your father."],
  Rahu: ["बहते जल में नारियल या जौ प्रवाहित करें, भैरव जी की उपासना करें।", "Offer a coconut or barley to flowing water (safely, without littering) and worship Bhairav."],
  Ketu: ["कुत्तों को मीठी रोटी खिलाएं, गणेश जी की आराधना करें।", "Feed dogs a sweet roti and worship Ganesha."],
};

function UpayModule({ chart }) {
  const { lang, t } = useLang();
  const [domainFilter, setDomainFilter] = useState("all");

  const remedies = chart.prioritized_remedies || [];
  const karmicRins = chart.karmic_rins || [];
  const activeDasha = chart.vimshottari_dasha?.active_period || {};

  const domainFilterMap = {
    health: { houses: [1, 6, 8, 12], planets: ["Sun", "Moon", "Mars", "Saturn"] },
    wealth: { houses: [2, 5, 8, 11], planets: ["Jupiter", "Venus", "Mercury"] },
    career: { houses: [1, 6, 10, 11], planets: ["Sun", "Saturn", "Mercury", "Mars"] },
  };
  const filteredRemedies = domainFilter === "all" || domainFilter === "karmic"
    ? remedies
    : remedies.filter((rem) => {
        const cfg = domainFilterMap[domainFilter];
        return cfg && (cfg.houses.includes(rem.house) || cfg.planets.includes(rem.planet));
      });
  const displayedRemedies = filteredRemedies.length > 0 ? filteredRemedies : remedies;

  const domains = [
    { id: "all", label: t("🌟 सभी उपाय", "🌟 All remedies") },
    { id: "health", label: t("🌿 स्वास्थ्य", "🌿 Health") },
    { id: "wealth", label: t("💰 धन व कर्ज", "💰 Wealth & debt") },
    { id: "career", label: t("💼 नौकरी व व्यापार", "💼 Career & business") },
    { id: "karmic", label: t("⚖️ पूर्वजन्म ऋण", "⚖️ Karmic debts") },
  ];

  return (
    <div>
      {/* Intro Banner */}
      <div style={{
        background: "linear-gradient(135deg, #065f46, #047857)",
        color: "#fff",
        borderRadius: 16,
        padding: "20px 24px",
        marginBottom: 24,
        boxShadow: "0 8px 24px rgba(4, 120, 87, 0.2)"
      }}>
        <div style={{ display: "inline-block", background: "rgba(255,255,255,0.15)", padding: "3px 10px", borderRadius: 12, fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1 }}>
          {t("🌿 स्वतः कुंडली विश्लेषण व उपाय परामर्श", "🌿 Chart-based remedies")}
        </div>
        <h3 style={{ margin: "8px 0 4px", fontSize: 22, fontWeight: 800 }}>
          {t("कुंडली के मंदे ग्रह, स्वास्थ्य, धन व कर्ज मुक्ति के उपाय", "Remedies for weak planets, health, wealth and debt")}
        </h3>
        <p style={{ margin: 0, fontSize: 13.5, color: "#d1fae5", lineHeight: 1.5 }}>
          {t("आपकी जन्म एवं वर्षफल कुंडली से मंदे ग्रहों और ऋणों को शांत करने के ४३-दिवसीय लाल किताब उपाय व परहेज़।", "43-day Lal Kitab remedies and restrictions for the weak planets and karmic debts in your birth and yearly charts.")}
        </p>
      </div>

      {/* Filter Tabs */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 20 }}>
        {domains.map((d) => (
          <button
            key={d.id}
            type="button"
            onClick={() => setDomainFilter(d.id)}
            style={{
              padding: "7px 14px",
              borderRadius: 20,
              border: domainFilter === d.id ? "1.5px solid #059669" : "1px solid #cbd5e1",
              background: domainFilter === d.id ? "#059669" : "#ffffff",
              color: domainFilter === d.id ? "#ffffff" : "#334155",
              fontSize: 12.5,
              fontWeight: domainFilter === d.id ? 700 : 500,
              cursor: "pointer"
            }}
          >
            {d.label}
          </button>
        ))}
      </div>

      {/* Active Running Dasha Harmonization Upay Card */}
      {activeDasha.mahadasha && (
        <div style={{
          background: "#ffffff",
          borderRadius: 16,
          padding: 20,
          border: "1.5px solid #3b82f6",
          boxShadow: "0 4px 16px rgba(59, 130, 246, 0.08)",
          marginBottom: 24
        }}>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10, flexWrap: "wrap", gap: 8 }}>
            <span style={{ fontSize: 12, fontWeight: 700, color: "#2563eb", textTransform: "uppercase" }}>
              ⚡ {t("चल रही दशा के लिए उपाय", "Remedy for the running period")}
            </span>
            <span style={{ fontSize: 12, background: "#dbeafe", color: "#1e40af", padding: "2px 10px", borderRadius: 12, fontWeight: 600 }}>
              {pn(activeDasha.mahadasha?.lord, lang)} {t("(महा)", "(major)")} → {pn(activeDasha.antardasha?.lord, lang)} {t("(अंतर)", "(sub)")}
            </span>
          </div>
          <p style={{ margin: "0 0 12px", fontSize: 13, color: "#475569" }}>
            {lang === "hi"
              ? <>वर्तमान में आप <strong>{pn(activeDasha.mahadasha?.lord, lang)}</strong> की महादशा में <strong>{pn(activeDasha.antardasha?.lord, lang)}</strong> की अंतर्दशा में हैं। दशा स्वामी की ऊर्जा को संतुलित करने के लिए ये उपाय करें:</>
              : <>You are currently in the <strong>{activeDasha.mahadasha?.lord}</strong> major period and the <strong>{activeDasha.antardasha?.lord}</strong> sub-period. These remedies help balance the period lord's energy:</>}
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 12 }}>
            <div style={{ background: "#eff6ff", padding: "12px 14px", borderRadius: 10, borderLeft: "4px solid #3b82f6" }}>
              <strong style={{ color: "#1e40af", fontSize: 13 }}>{t("महादशा स्वामी", "Major period lord")} ({pn(activeDasha.mahadasha?.lord, lang)}) {t("उपाय", "remedy")}:</strong>
              <div style={{ fontSize: 12.5, color: "#1e3a8a", marginTop: 4 }}>
                {t(...(DASHA_UPAY[activeDasha.mahadasha?.lord] || DASHA_UPAY.Ketu))}
              </div>
            </div>
            <div style={{ background: "#fffbeb", padding: "12px 14px", borderRadius: 10, borderLeft: "4px solid #f59e0b" }}>
              <strong style={{ color: "#92400e", fontSize: 13 }}>{t("सख्त परहेज़", "Strict restrictions")}:</strong>
              <div style={{ fontSize: 12.5, color: "#78350f", marginTop: 4 }}>
                {t("शराब, मांसाहार, परस्त्री गमन एवं झूठी गवाही से पूर्णतः बचें। किसी से भी मुफ्त में वस्तु न लें।", "Avoid alcohol, meat, infidelity and false testimony. Do not accept things free from others.")}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Karmic Rins (Debts) Section */}
      {(domainFilter === "all" || domainFilter === "karmic") && karmicRins.length > 0 && (
        <div style={{ background: "#ffffff", borderRadius: 16, padding: 22, border: "1px solid #fecaca", marginBottom: 24 }}>
          <h4 style={{ margin: "0 0 14px", fontSize: 16, color: "#991b1b", display: "flex", alignItems: "center", gap: 8 }}>
            ⚖️ {t("पूर्वजन्म के ऋण व दोष", "Karmic debts and doshas")}
          </h4>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 14 }}>
            {karmicRins.map((rin, idx) => {
              const rinTitle = bi(rin.localized_name?.[lang] || rin.name, lang);
              const rinSymptom = rin.fal_and_symptoms?.[lang] || rin.localized?.symptoms?.[lang] || rin.explanation?.[lang] || rin.cause;
              const rinRemedy = rin.localized?.family_remedy?.[lang] || rin.family_remedy || rin.remedy;
              const easyList = rin.three_easy_remedies || [];
              return (
              <div key={idx} style={{ padding: 16, background: "#fef2f2", borderRadius: 12, border: "1px solid #fecaca" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: 8 }}>
                  <strong style={{ color: "#991b1b", fontSize: 14.5 }}>{rinTitle}</strong>
                  <span style={{ fontSize: 11, background: "#fee2e2", color: "#7f1d1d", padding: "2px 8px", borderRadius: 8, fontWeight: 700, whiteSpace: "nowrap" }}>
                    {t("सक्रिय दोष", "Active")}
                  </span>
                </div>
                {rinSymptom && (
                  <p style={{ fontSize: 12.5, color: "#7f1d1d", margin: "8px 0" }}>
                    {rinSymptom}
                  </p>
                )}
                {rinRemedy && (
                  <div style={{ marginTop: 8, padding: "8px 10px", background: "#ffffff", borderRadius: 8, borderLeft: "4px solid #dc2626", fontSize: 12, color: "#450a0a" }}>
                    <strong>{t("मुक्ति उपाय", "Remedy")}:</strong> {rinRemedy}
                  </div>
                )}
                {easyList.length > 0 && (
                  <ul style={{ margin: "8px 0 0", paddingLeft: 18, fontSize: 12, color: "#7f1d1d", lineHeight: 1.5 }}>
                    {easyList.slice(0, 3).map((item, rIdx) => (
                      <li key={rIdx}>{item.upay?.[lang] || item.upay?.en}</li>
                    ))}
                  </ul>
                )}
              </div>
              );
            })}
          </div>
        </div>
      )}

      {/* 43-Day Authentic Lal Kitab Remedies List */}
      {(domainFilter !== "karmic") && (
        <div style={{ background: "#ffffff", borderRadius: 16, padding: 22, border: "1px solid #e2e8f0" }}>
          <h4 style={{ margin: "0 0 14px", fontSize: 16, color: "#065f46", display: "flex", alignItems: "center", gap: 8 }}>
            🌿 {t("आपकी कुंडली के अनुसार ४३-दिवसीय उपाय व सावधानियां", "43-day remedies and cautions for your chart")}
          </h4>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 16 }}>
            {displayedRemedies.map((rem, idx) => {
              const actionText = rem.localized?.[lang]?.upay?.action || rem.upay?.action || rem.action || rem.remedy;
              const rawParhez = rem.localized?.[lang]?.parhez || rem.localized?.[lang]?.upay?.parhez || rem.parhez || "";
              const parhezText = rawParhez.replace("person?s", "person's");
              return (
              <div key={idx} style={{ padding: 18, background: "#f0fdf4", borderRadius: 14, border: "1px solid #bbf7d0" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong style={{ color: "#166534", fontSize: 14.5 }}>
                    {pn(rem.planet, lang)} ({t(`भाव ${rem.house} में`, `house ${rem.house}`)}{rem.chart ? ` · ${rem.chart === "varshphal" ? t("वर्षफल", "yearly") : t("जन्म", "birth")}` : ""})
                  </strong>
                  <span style={{ fontSize: 11, background: "#dcfce7", color: "#15803d", padding: "3px 10px", borderRadius: 12, fontWeight: 700 }}>
                    {t("४३ दिन लगातार", "43 days")}
                  </span>
                </div>

                {actionText && (
                  <div style={{ margin: "10px 0 6px", fontSize: 13, color: "#14532d", lineHeight: 1.5 }}>
                    <strong style={{ color: "#065f46" }}>{t("मुख्य उपाय", "Main remedy")}:</strong> {actionText}
                  </div>
                )}

                {parhezText && (
                  <div style={{
                    fontSize: 12,
                    color: "#92400e",
                    background: "#fef3c7",
                    padding: "8px 12px",
                    borderRadius: 8,
                    marginTop: 8,
                    borderLeft: "4px solid #f59e0b"
                  }}>
                    <strong>{t("परहेज़ (क्या न करें)", "Avoid")}:</strong> {parhezText}
                  </div>
                )}
              </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

// ── Guru Reading Panel (शास्त्रीय महाफलादेश) ─────────────────────────────
function GuruReadingPanel({ chart }) {
  const [readingText, setReadingText] = useState("");
  const [readingLoading, setReadingLoading] = useState(false);
  const [readingError, setReadingError] = useState("");
  const { lang: language, t } = useLang();
  const [focus, setFocus] = useState("overall");
  const abortRef = useRef(null);

  async function startReading() {
    setReadingText("");
    setReadingError("");
    setReadingLoading(true);

    const controller = new AbortController();
    abortRef.current = controller;

    try {
      const res = await fetch(`${API_BASE}/api/ai-interpret`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        signal: controller.signal,
        body: JSON.stringify({ chart_data: chart, focus, language }),
      });

      if (!res.ok) {
        throw new Error(`Server error ${res.status}`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop();

        for (const line of lines) {
          if (!line.startsWith("data:")) continue;
          const raw = line.slice(5).trim();
          if (!raw) continue;
          try {
            const msg = JSON.parse(raw);
            if (msg.error) {
              setReadingError(msg.error);
            } else if (msg.text) {
              setReadingText((prev) => prev + msg.text);
            }
          } catch {
            // ignore non-json SSE
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError") {
        setReadingError(err.message || t("फलादेश प्राप्त करने में रुकावट आई। कृपया पुनः प्रयास करें।", "Couldn't get the reading. Please try again."));
      }
    } finally {
      setReadingLoading(false);
    }
  }

  function stopReading() {
    abortRef.current?.abort();
    setReadingLoading(false);
  }

  const focusOptions = [
    { value: "overall", label: t("🌐 समग्र जीवन फलादेश", "🌐 Overall life") },
    { value: "career", label: t("💼 करियर, धन व आजीविका", "💼 Career & wealth") },
    { value: "relationships", label: t("💑 विवाह व पारिवारिक संबंध", "💑 Marriage & family") },
    { value: "health", label: t("🌿 स्वास्थ्य व दीर्घायु", "🌿 Health & vitality") },
  ];

  return (
    <div style={{
      padding: 24,
      borderRadius: 16,
      background: "linear-gradient(135deg, #fbfaff, #f3f6ff)",
      border: "1.5px solid #e4ddf8",
      boxShadow: "0 8px 30px rgba(112, 84, 200, 0.08)",
      margin: "16px 0"
    }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <h3 style={{ margin: 0, color: "#4338ca", display: "flex", alignItems: "center", gap: 8, fontSize: 18 }}>
          {t("✨ ज्योतिष गुरु परामर्श", "✨ Jyotish Guru reading")}
        </h3>
      </div>
      <p style={{ margin: "0 0 16px", fontSize: 13.5, color: "#64748b" }}>
        {t("आपकी कुंडली की गणनाओं के आधार पर सरल भाषा में पूरा फलादेश।", "A plain-language reading built from your chart's calculations.")}
      </p>

      {/* Focus selector */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
        {focusOptions.map((o) => (
          <button
            key={o.value}
            onClick={() => setFocus(o.value)}
            disabled={readingLoading}
            style={{
              padding: "7px 14px",
              borderRadius: 20,
              border: focus === o.value ? "1.5px solid #4f46e5" : "1.5px solid #cbd5e1",
              background: focus === o.value ? "#4f46e5" : "#fff",
              color: focus === o.value ? "#fff" : "#334155",
              fontSize: 13,
              fontWeight: 600,
              cursor: "pointer"
            }}
          >
            {o.label}
          </button>
        ))}
      </div>

      {/* Action button */}
      {!readingLoading ? (
        <button
          onClick={startReading}
          style={{
            padding: "11px 24px",
            background: "linear-gradient(135deg, #4f46e5, #7c3aed)",
            color: "#fff",
            border: 0,
            borderRadius: 10,
            fontWeight: 700,
            fontSize: 14,
            cursor: "pointer",
            boxShadow: "0 4px 14px rgba(79, 70, 229, 0.3)"
          }}
        >
          {readingText ? t("🔄 पुनः फलादेश प्राप्त करें", "🔄 Regenerate reading") : t("✨ गुरु फलादेश प्राप्त करें", "✨ Get my reading")}
        </button>
      ) : (
        <button
          onClick={stopReading}
          style={{
            padding: "11px 24px",
            background: "#ef4444",
            color: "#fff",
            border: 0,
            borderRadius: 10,
            fontWeight: 700,
            fontSize: 14,
            cursor: "pointer"
          }}
        >
          {t("⏹ रोकें", "⏹ Stop")}
        </button>
      )}

      {readingError && (
        <div style={{ marginTop: 14, padding: "12px 16px", background: "#fef2f2", borderRadius: 10, color: "#991b1b", fontSize: 13, border: "1px solid #fecaca" }}>
          ⚠️ <strong>{t("सूचना", "Notice")}:</strong> {readingError}
        </div>
      )}

      {(readingText || readingLoading) && (
        <div style={{
          marginTop: 18,
          padding: 20,
          borderRadius: 12,
          background: "#fff",
          border: "1px solid #e0e7ff",
          lineHeight: 1.8,
          fontSize: 14.5,
          color: "#1e293b",
          maxHeight: 500,
          overflowY: "auto"
        }}>
          {renderFormattedReading(readingText)}
          {readingLoading && (
            <span style={{
              display: "inline-block",
              width: 8,
              height: 16,
              marginLeft: 4,
              background: "#4f46e5",
              borderRadius: 2,
              animation: "blink 1s infinite"
            }} />
          )}
        </div>
      )}
    </div>
  );
}

// ── Main Astro Pro Application ───────────────────────────────────────────────
const KUT_HI = { Varna: "वर्ण", Vashya: "वश्य", Tara: "तारा", Yoni: "योनि", "Graha Maitri": "ग्रह मैत्री", Gana: "गण", Bhakoot: "भकूट", Nadi: "नाड़ी" };
const TIER = {
  "Not Recommended": ["Low match (below 18/36)", "कम मिलान (18/36 से कम)"],
  "Average/Acceptable with Remedies": ["Average — acceptable with remedies", "औसत — उपाय सहित स्वीकार्य"],
  "Very Good": ["Very good", "बहुत अच्छा"],
  Excellent: ["Excellent", "उत्तम"],
};

function MatchModule({ chart }) {
  const { lang, t } = useLang();
  const [b, setB] = useState({ name: "", birth_date: "", birth_time: "", city: "" });
  const [place, setPlace] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const set = (k) => (e) => setB({ ...b, [k]: e.target.value });
  const input = { padding: "10px 12px", borderRadius: 10, border: "1px solid #cbd5e1", fontSize: 14, flex: "1 1 160px", minWidth: 0 };

  const run = async (e) => {
    e.preventDefault();
    setLoading(true); setError(""); setResult(null);
    try {
      const geo = await fetch(`${API_BASE}/api/geocode?q=${encodeURIComponent(b.city)}`).then((r) => r.json());
      const pl = geo.places?.[0];
      if (!pl) throw new Error(t("साथी का जन्म स्थान नहीं मिला", "Partner's birth place not found"));
      setPlace(pl);
      const a = chart.birth_details;
      const tz = a.timezone_name ? { timezone_name: a.timezone_name } : { utc_offset: a.utc_offset };
      const body = {
        partner_a: { name: chart.name || "A", birth_date: a.date, birth_time: a.time.slice(0, 5), location: a.location, latitude: a.latitude, longitude: a.longitude, ...tz },
        partner_b: { name: b.name || "B", birth_date: b.birth_date, birth_time: b.birth_time, location: pl.display_name, latitude: pl.latitude, longitude: pl.longitude, timezone_name: pl.timezone_name },
      };
      const res = await fetch(`${API_BASE}/api/match-kundali`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      const data = await res.json();
      if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : t("मिलान नहीं हो सका", "Matching failed"));
      setResult(data);
    } catch (err) { setError(err.message); } finally { setLoading(false); }
  };

  const m = result?.ashtakoota;
  const mg = result?.manglik_analysis;
  const yn = (v) => (v ? t("हाँ", "Yes") : t("नहीं", "No"));
  return (
    <div style={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: 14, padding: 20 }}>
      <h3 style={{ margin: "0 0 4px" }}>💑 {t("कुंडली मिलान (अष्टकूट गुण मिलान)", "Kundali matching (Ashtakoota)")}</h3>
      <p style={{ margin: "0 0 14px", color: "#64748b", fontSize: 13 }}>
        {t("पक्ष A", "Partner A")}: {chart.name} ({chart.birth_details.date}). {t("पक्ष B का विवरण भरें।", "Enter partner B's details.")}
      </p>
      <form onSubmit={run} style={{ display: "flex", flexWrap: "wrap", gap: 10, marginBottom: 14 }}>
        <input style={input} placeholder={t("नाम", "Name")} value={b.name} onChange={set("name")} required />
        <input style={input} type="date" value={b.birth_date} onChange={set("birth_date")} required />
        <input style={input} type="time" value={b.birth_time} onChange={set("birth_time")} required />
        <input style={input} placeholder={t("जन्म स्थान", "Birth city")} value={b.city} onChange={set("city")} required />
        <button type="submit" disabled={loading} style={{ padding: "10px 18px", borderRadius: 10, border: 0, background: "#be185d", color: "#fff", fontWeight: 600, cursor: "pointer" }}>
          {loading ? t("गणना…", "Calculating…") : t("मिलान करें", "Match")}
        </button>
      </form>
      {place && <div style={{ fontSize: 12, color: "#64748b", marginBottom: 8 }}>{t("साथी का स्थान", "Partner B place used")}: {place.display_name}</div>}
      {error && <div style={{ color: "#b91c1c", marginBottom: 8 }}>{error}</div>}
      {m && (
        <>
          <div style={{ fontSize: 28, fontWeight: 700 }}>{m.total_score} / {m.maximum_score} <span style={{ fontSize: 15, color: "#475569" }}>{(TIER[m.verdict_tier] || [m.verdict_tier, m.verdict_tier])[lang === "hi" ? 1 : 0]}</span></div>
          <div style={{ overflowX: "auto", margin: "12px 0" }}>
            <table style={{ borderCollapse: "collapse", width: "100%", fontSize: 13 }}>
              <thead><tr style={{ textAlign: "left", borderBottom: "2px solid #e2e8f0" }}><th>{t("कूट", "Factor")}</th><th>A</th><th>B</th><th>{t("अंक", "Points")}</th></tr></thead>
              <tbody>
                {m.breakdown.map((r) => (
                  <tr key={r.name} style={{ borderBottom: "1px solid #f1f5f9" }}>
                    <td style={{ padding: "6px 8px 6px 0" }}>{lang === "hi" ? KUT_HI[r.name] || r.name : r.name}</td><td>{String(r.partner_a_value)}</td><td>{String(r.partner_b_value)}</td><td>{r.obtained_points} / {r.max_points}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {mg && <div style={{ fontSize: 13 }}>{t("मांगलिक", "Manglik")} — A: {yn(mg.partner_a.effective_manglik)}, B: {yn(mg.partner_b.effective_manglik)}</div>}
          <p style={{ fontSize: 12, color: "#94a3b8" }}>{t("पारंपरिक ज्योतिषीय संकेत — निजी निर्णय का विकल्प नहीं।", "Traditional astrology indications — not a substitute for personal judgement.")}</p>
        </>
      )}
    </div>
  );
}

export default function App() {
  const { lang, t } = useLang();
  const [form, setForm] = useState(initialForm);
  const [manualCoords, setManualCoords] = useState(false);
  const [cityQuery, setCityQuery] = useState(initialForm.location);
  const [suggestions, setSuggestions] = useState([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [chart, setChart] = useState(null);
  const [activeModule, setActiveModule] = useState("kundali"); // kundali | ask | upay | match | guru
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const searchTimeout = useRef(null);

  // Debounced City Autocomplete using bundled GeoNames SQLite database
  useEffect(() => {
    if (manualCoords || cityQuery.trim().length < 2) {
      return;
    }
    clearTimeout(searchTimeout.current);
    searchTimeout.current = setTimeout(async () => {
      try {
        const res = await fetch(`${API_BASE}/api/geocode?q=${encodeURIComponent(cityQuery)}`);
        if (res.ok) {
          const data = await res.json();
          setSuggestions(data.places || []);
          setShowDropdown(true);
        }
      } catch {
        // fail silently for offline/background lookup
      }
    }, 300);
    return () => clearTimeout(searchTimeout.current);
  }, [cityQuery, manualCoords]);

  function selectCity(place) {
    setForm((prev) => ({
      ...prev,
      location: place.display_name,
      latitude: String(place.latitude),
      longitude: String(place.longitude),
      timezone_name: place.timezone_name || "Asia/Kolkata",
      utc_offset: "",
    }));
    setCityQuery(place.display_name);
    setShowDropdown(false);
  }

  function updateField(e) {
    const { name, value } = e.target;
    setForm((prev) => ({ ...prev, [name]: value }));
  }

  async function submitForm(e) {
    e.preventDefault();
    setLoading(true);
    setError("");

    const payload = {
      name: form.name.trim(),
      birth_date: form.birth_date,
      birth_time: form.birth_time,
      location: form.location.trim() || cityQuery.trim(),
      latitude: parseFloat(form.latitude),
      longitude: parseFloat(form.longitude),
    };

    if (manualCoords && form.utc_offset !== "") {
      payload.utc_offset = parseFloat(form.utc_offset);
    } else if (form.timezone_name) {
      payload.timezone_name = form.timezone_name;
    } else {
      payload.utc_offset = 5.5;
    }

    try {
      const res = await fetch(`${API_BASE}/api/chart?slim=true`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || `Server returned error ${res.status}`);
      }

      const data = await res.json();
      setChart(data);
    } catch (err) {
      setError(err.message || t("कुंडली की गणना नहीं हो सकी।", "Failed to calculate the chart."));
    } finally {
      setLoading(false);
    }
  }

  // 4 Main Architecture Pillars drawn by the user:
  const modules = [
    { id: "kundali", title: t("🏛️ कुंडली व वर्ग चक्र", "🏛️ Kundali & divisional charts"), subtitle: t("लग्न कुंडली, D1 से D24 वर्ग चार्ट, पंचांग व दशा", "Birth chart, D1–D24 charts, panchang and dasha"), color: "#4f46e5" },
    { id: "ask", title: t("💬 ज्योतिषी से पूछें", "💬 Ask the astrologer"), subtitle: t("अपना कोई भी प्रश्न पूछें — उत्तर आपकी कुंडली से", "Ask anything — answers come from your chart"), color: "#0284c7" },
    { id: "upay", title: t("🌿 उपाय व परहेज़", "🌿 Remedies & restrictions"), subtitle: t("स्वास्थ्य, धन, ऋण मुक्ति के ४३-दिवसीय लाल किताब उपाय", "43-day Lal Kitab remedies for health, wealth and debt"), color: "#059669" },
    { id: "match", title: t("💑 कुंडली मिलान", "💑 Kundali matching"), subtitle: t("अष्टकूट गुण मिलान (36 में से), मांगलिक विश्लेषण", "Ashtakoota score out of 36, Manglik analysis"), color: "#be185d" },
    { id: "guru", title: t("✨ ज्योतिष गुरु परामर्श", "✨ Jyotish Guru reading"), subtitle: t("कुंडली व दशा का विस्तृत फलादेश", "Detailed reading of your chart and dasha"), color: "#7c3aed" },
  ];

  return (
    <main style={{
      maxWidth: 1140,
      margin: "0 auto",
      padding: "32px 18px 80px",
      fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
      color: "#0f172a"
    }}>
      {/* Language switch (always visible at the top) */}
      <div style={{ position: "sticky", top: 0, zIndex: 40, display: "flex", justifyContent: "flex-end", padding: "6px 0 10px", background: "#f7f5f0" }}>
        <LanguageToggle />
      </div>

      {/* Header */}
      <header style={{ textAlign: "center", marginBottom: 28 }}>
        <div style={{
          display: "inline-flex",
          alignItems: "center",
          gap: 6,
          background: "#e0e7ff",
          color: "#4338ca",
          padding: "4px 14px",
          borderRadius: 20,
          fontSize: 12,
          fontWeight: 700,
          letterSpacing: 1.2,
          textTransform: "uppercase"
        }}>
          ✦ Jyotish Vigyan
        </div>
        <h1 style={{ fontSize: "clamp(2rem, 4.5vw, 2.7rem)", margin: "10px 0 6px", color: "#1e1b4b", fontWeight: 900 }}>
          {t("वैदिक कुंडली, प्रश्न-उत्तर एवं लाल किताब उपाय", "Vedic Kundali, Q&A and Lal Kitab Remedies")}
        </h1>
        <p style={{ color: "#64748b", fontSize: 14.5, maxWidth: 650, margin: "0 auto", lineHeight: 1.5 }}>
          {t("लग्न कुंडली व वर्ग चक्र, अपने प्रश्न पूछें, और स्वास्थ्य, धन व कर्ज मुक्ति के उपाय", "Your birth chart and divisional charts, ask your own questions, and remedies for health, wealth and debt")}
        </p>
      </header>

      {/* Birth Form Card */}
      <div style={{
        background: "#ffffff",
        borderRadius: 20,
        padding: "24px 28px",
        boxShadow: "0 10px 40px rgba(0, 0, 0, 0.05)",
        border: "1px solid #e2e8f0",
        marginBottom: 28
      }}>
        <h3 style={{ margin: "0 0 16px", fontSize: 16.5, color: "#334155", display: "flex", alignItems: "center", gap: 8 }}>
          📝 {t("जन्म विवरण दर्ज करें", "Enter birth details")}
        </h3>

        <form onSubmit={submitForm} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 16 }}>
          <div>
            <label style={{ display: "block", fontSize: 12.5, fontWeight: 600, color: "#475569", marginBottom: 5 }}>
              {t("नाम", "Full name")}
            </label>
            <input
              type="text"
              name="name"
              value={form.name}
              onChange={updateField}
              required
              style={{ width: "100%", padding: "10px 12px", borderRadius: 10, border: "1px solid #cbd5e1", fontSize: 14, boxSizing: "border-box" }}
            />
          </div>

          <div>
            <label style={{ display: "block", fontSize: 12.5, fontWeight: 600, color: "#475569", marginBottom: 5 }}>
              {t("जन्म दिनांक", "Date of birth")}
            </label>
            <input
              type="date"
              name="birth_date"
              value={form.birth_date}
              onChange={updateField}
              required
              style={{ width: "100%", padding: "10px 12px", borderRadius: 10, border: "1px solid #cbd5e1", fontSize: 14, boxSizing: "border-box" }}
            />
          </div>

          <div>
            <label style={{ display: "block", fontSize: 12.5, fontWeight: 600, color: "#475569", marginBottom: 5 }}>
              {t("जन्म समय", "Time of birth")}
            </label>
            <input
              type="time"
              name="birth_time"
              value={form.birth_time}
              onChange={updateField}
              required
              style={{ width: "100%", padding: "10px 12px", borderRadius: 10, border: "1px solid #cbd5e1", fontSize: 14, boxSizing: "border-box" }}
            />
          </div>

          {/* Location Autocomplete Input */}
          <div style={{ position: "relative" }}>
            <label style={{ display: "block", fontSize: 12.5, fontWeight: 600, color: "#475569", marginBottom: 5 }}>
              {t("जन्म स्थान (शहर खोजें)", "Place of birth (search city)")}
            </label>
            <input
              type="text"
              value={cityQuery}
              onChange={(e) => {
                setCityQuery(e.target.value);
                setForm((prev) => ({ ...prev, location: e.target.value }));
                if (e.target.value.trim().length < 2) setSuggestions([]);
              }}
              onFocus={() => suggestions.length > 0 && setShowDropdown(true)}
              placeholder={t("शहर लिखें (जैसे दिल्ली, मुंबई, जयपुर)", "Type a city (e.g. Delhi, Mumbai, Jaipur)")}
              required
              style={{ width: "100%", padding: "10px 12px", borderRadius: 10, border: "1px solid #cbd5e1", fontSize: 14, boxSizing: "border-box" }}
            />
            {showDropdown && suggestions.length > 0 && (
              <ul style={{
                position: "absolute",
                top: "100%",
                left: 0,
                right: 0,
                background: "#ffffff",
                border: "1.5px solid #cbd5e1",
                borderRadius: 10,
                margin: "4px 0 0",
                padding: 0,
                listStyle: "none",
                maxHeight: 220,
                overflowY: "auto",
                zIndex: 50,
                boxShadow: "0 10px 25px rgba(0,0,0,0.1)"
              }}>
                {suggestions.map((p, idx) => (
                  <li
                    key={idx}
                    onClick={() => selectCity(p)}
                    style={{
                      padding: "8px 12px",
                      cursor: "pointer",
                      fontSize: 13,
                      borderBottom: "1px solid #f1f5f9"
                    }}
                    onMouseEnter={(e) => (e.currentTarget.style.background = "#f8fafc")}
                    onMouseLeave={(e) => (e.currentTarget.style.background = "#ffffff")}
                  >
                    <strong>{p.name}</strong>, {p.state ? `${p.state}, ` : ""}{p.country}
                    <div style={{ fontSize: 11, color: "#94a3b8" }}>
                      Lat: {p.latitude.toFixed(2)}°, Lon: {p.longitude.toFixed(2)}°
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {/* Toggle Manual Coordinates */}
          <div style={{ gridColumn: "1 / -1" }}>
            <button
              type="button"
              onClick={() => setManualCoords(!manualCoords)}
              style={{
                background: "none",
                border: "none",
                color: "#4f46e5",
                fontSize: 12,
                fontWeight: 600,
                cursor: "pointer",
                padding: 0
              }}
            >
              {manualCoords ? t("✕ अक्षांश / देशांतर छिपाएं", "✕ Hide coordinates") : t("⚙️ कस्टम अक्षांश, देशांतर व समय (वैकल्पिक)", "⚙️ Custom latitude, longitude and time zone (optional)")}
            </button>
          </div>

          {manualCoords && (
            <>
              <div>
                <label style={{ display: "block", fontSize: 12, color: "#64748b" }}>Latitude</label>
                <input type="number" step="any" name="latitude" value={form.latitude} onChange={updateField} style={{ width: "100%", padding: "8px", borderRadius: 8, border: "1px solid #cbd5e1" }} />
              </div>
              <div>
                <label style={{ display: "block", fontSize: 12, color: "#64748b" }}>Longitude</label>
                <input type="number" step="any" name="longitude" value={form.longitude} onChange={updateField} style={{ width: "100%", padding: "8px", borderRadius: 8, border: "1px solid #cbd5e1" }} />
              </div>
              <div>
                <label style={{ display: "block", fontSize: 12, color: "#64748b" }}>UTC Offset</label>
                <input type="number" step="0.25" name="utc_offset" value={form.utc_offset} onChange={updateField} placeholder="5.5" style={{ width: "100%", padding: "8px", borderRadius: 8, border: "1px solid #cbd5e1" }} />
              </div>
            </>
          )}

          <div style={{ gridColumn: "1 / -1", marginTop: 4 }}>
            <button
              type="submit"
              disabled={loading}
              style={{
                padding: "12px 28px",
                background: loading ? "#94a3b8" : "linear-gradient(135deg, #4338ca, #6366f1)",
                color: "#fff",
                border: 0,
                borderRadius: 12,
                fontSize: 15,
                fontWeight: 700,
                cursor: loading ? "wait" : "pointer",
                boxShadow: "0 4px 16px rgba(79, 70, 229, 0.25)"
              }}
            >
              {loading ? t("कुंडली तैयार हो रही है...", "Preparing your chart...") : t("🔮 कुंडली तैयार करें", "🔮 Generate my chart")}
            </button>
          </div>
        </form>

        {error && (
          <div style={{ marginTop: 18, padding: "12px 16px", background: "#fef2f2", color: "#b91c1c", borderRadius: 10, border: "1px solid #fecaca", fontSize: 13.5 }}>
            ⚠️ <strong>{t("त्रुटि", "Error")}:</strong> {error}
          </div>
        )}
      </div>

      {/* ── CALCULATED DASHBOARD (USER ARCHITECTURE) ─────────────────────────── */}
      {chart && (
        <section style={{ animation: "fadeIn 0.3s ease-in" }}>
          {/* Header Action Bar */}
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 20, flexWrap: "wrap", gap: 12 }}>
            <div>
              <h2 style={{ margin: 0, fontSize: 24, color: "#1e1b4b" }}>
                {t(`${chart.name} का ज्योतिषीय विश्लेषण`, `Astrological analysis of ${chart.name}`)}
              </h2>
              <p style={{ margin: "4px 0 0", color: "#64748b", fontSize: 13 }}>
                {t("अयनांश", "Ayanamsha")}: <strong>{bi(chart.ayanamsha, lang)}</strong> ({chart.ayanamsha_degrees}°) · {t("भाव प्रणाली", "House system")}: {chart.house_system}
              </p>
            </div>
            <button
              onClick={() => window.print()}
              style={{
                padding: "8px 16px",
                background: "#f1f5f9",
                border: "1px solid #cbd5e1",
                borderRadius: 10,
                fontSize: 13,
                fontWeight: 600,
                color: "#334155",
                cursor: "pointer"
              }}
            >
              {t("🖨️ रिपोर्ट प्रिंट / PDF", "🖨️ Print / save PDF")}
            </button>
          </div>

          {/* 4 PRIMARY ARCHITECTURAL PILLARS (Requested by user) */}
          <div style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
            gap: 12,
            marginBottom: 24
          }}>
            {modules.map((m) => {
              const active = activeModule === m.id;
              return (
                <button
                  key={m.id}
                  onClick={() => setActiveModule(m.id)}
                  style={{
                    padding: "16px 18px",
                    borderRadius: 14,
                    border: active ? `2px solid ${m.color}` : "1.5px solid #e2e8f0",
                    background: active ? `${m.color}0a` : "#ffffff",
                    textAlign: "left",
                    cursor: "pointer",
                    boxShadow: active ? `0 6px 20px ${m.color}25` : "0 2px 8px rgba(0,0,0,0.02)",
                    transition: "all 0.15s ease",
                    position: "relative"
                  }}
                >
                  <div style={{ fontSize: 16, fontWeight: 800, color: active ? m.color : "#1e293b", marginBottom: 4 }}>
                    {m.title}
                  </div>
                  <div style={{ fontSize: 12, color: "#64748b", lineHeight: 1.4 }}>
                    {m.subtitle}
                  </div>
                  {active && (
                    <div style={{
                      position: "absolute",
                      bottom: 0,
                      left: 18,
                      right: 18,
                      height: 3,
                      background: m.color,
                      borderRadius: "3px 3px 0 0"
                    }} />
                  )}
                </button>
              );
            })}
          </div>

          {/* ── PILLAR 1: KUNDALI & DIVISIONAL CHARTS (D1 to D24) ── */}
          {activeModule === "kundali" && (
            <div>
              {/* North Indian Kundali Visualizer with D1-D24 Switcher */}
              <KundaliChart chart={chart} />

              {/* Panchang Summary */}
              {chart.panchang && (() => {
                const p = formatPanchang(chart.panchang, lang);
                return (
                <div style={{ background: "#fff", borderRadius: 16, padding: 20, border: "1px solid #e2e8f0", marginBottom: 20 }}>
                  <h4 style={{ margin: "0 0 12px", fontSize: 15, color: "#334155" }}>
                    🗓️ {t("जन्म समय का पंचांग", "Birth panchang")}
                  </h4>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>{t("तिथि", "Tithi")}</div>
                      <strong style={{ fontSize: 14 }}>{p.tithiLabel}</strong>
                    </div>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>{t("नक्षत्र व स्वामी", "Nakshatra & lord")}</div>
                      <strong style={{ fontSize: 14 }}>
                        {p.nakshatraLabel}{p.nakshatraLord ? ` (${pn(p.nakshatraLord, lang)})` : ""}
                      </strong>
                    </div>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>{t("योग", "Yoga")}</div>
                      <strong style={{ fontSize: 14 }}>{p.yogaLabel}</strong>
                    </div>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>{t("करण", "Karana")}</div>
                      <strong style={{ fontSize: 14 }}>{p.karanaLabel}</strong>
                    </div>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>{t("वार", "Weekday")}</div>
                      <strong style={{ fontSize: 14 }}>{p.vaarLabel}</strong>
                    </div>
                  </div>
                </div>
                );
              })()}

              {/* 120-Year Vimshottari Mahadasha Timeline */}
              {chart.vimshottari_dasha && (
                <div style={{ background: "#fff", borderRadius: 16, padding: 20, border: "1px solid #e2e8f0", marginBottom: 20 }}>
                  <h4 style={{ margin: "0 0 12px", fontSize: 15, color: "#334155" }}>
                    🪐 {t("१२०-वर्षीय विंशोत्तरी दशा चक्र", "120-year Vimshottari dasha timeline")}
                  </h4>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 12 }}>
                    {(chart.vimshottari_dasha.mahadashas || []).map((m) => (
                      <div key={m.lord + m.start_date} style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10, border: "1px solid #e2e8f0" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                          <strong style={{ fontSize: 14, color: "#1e293b" }}>{t(`${pn(m.lord, lang)} दशा`, `${m.lord} dasha`)}</strong>
                          <span style={{ fontSize: 11, color: "#64748b" }}>{m.duration_years} {t("वर्ष", "yrs")}</span>
                        </div>
                        <div style={{ fontSize: 12, color: "#64748b", marginTop: 4 }}>
                          {m.start_date} {t("से", "to")} {m.end_date}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* ── PILLAR 2: ASK THE ASTROLOGER (chat) ── */}
          {activeModule === "ask" && (
            <AskModule chart={chart} API_BASE={API_BASE}>
              <DecisionMatrix items={chart.decision_matrix || []} />
            </AskModule>
          )}

          {/* ── PILLAR 3: UPAY (स्वतः कुंडली उपाय व परहेज़) ── */}
          {activeModule === "upay" && (
            <UpayModule chart={chart} />
          )}

          {/* ── PILLAR 4: JYOTISH GURU CONSULTATION ── */}
          {activeModule === "match" && (
            <MatchModule chart={chart} />
          )}

          {activeModule === "guru" && (
            <GuruReadingPanel chart={chart} />
          )}

          {/* Footer Notice */}
          <footer style={{ marginTop: 36, textAlign: "center", color: "#94a3b8", fontSize: 12 }}>
            {t("ज्योतिषीय फलादेश सांस्कृतिक व जीवन चिंतन हेतु हैं; यह चिकित्सीय, कानूनी अथवा वित्तीय सलाह का विकल्प नहीं हैं।", "Astrological readings are for cultural reflection and are not a substitute for medical, legal or financial advice.")}
            <div style={{ marginTop: 6 }}>
              {t("अस्वीकरण: परिणाम गारंटीकृत नहीं हैं; ये पारंपरिक पद्धतियों के संकेत हैं और इनकी सटीकता का स्वतंत्र सत्यापन नहीं हुआ है।", "Disclaimer: results are not guaranteed; they are indications from traditional methods and their accuracy has not been independently validated.")}
            </div>
          </footer>
        </section>
      )}
    </main>
  );
}
