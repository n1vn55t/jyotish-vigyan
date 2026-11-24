import { useState, useRef, useEffect } from "react";

const API_BASE = import.meta.env?.VITE_API_BASE_URL || "http://127.0.0.1:8000";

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

// ── North Indian Kundali & Divisional Charts Visualizer (D1 to D24) ────────
function KundaliChart({ chart }) {
  const [selectedVarga, setSelectedVarga] = useState("D1");

  const vargas = chart.divisional_charts || {};
  const currentChart = vargas[selectedVarga] || {
    name: "Rashi (Lagna)",
    name_hi: "राशि (लग्न)",
    purpose: "Physical body, vitality, overall life destiny",
    lagna_sign: chart.ascendant_sign || 1,
    lagna_name: ZODIAC_SIGNS[(chart.ascendant_sign || 1) - 1],
    house_occupants: (() => {
      const occ = { 1: [], 2: [], 3: [], 4: [], 5: [], 6: [], 7: [], 8: [], 9: [], 10: [], 11: [], 12: [] };
      Object.entries(chart.planetary_positions || {}).forEach(([p, d]) => {
        if (d.house >= 1 && d.house <= 12) occ[d.house].push(p);
      });
      return occ;
    })()
  };

  const lagnaSign = currentChart.lagna_sign || chart.ascendant_sign || 1;
  const houseOccupants = currentChart.house_occupants || {};

  const getSignForHouse = (h) => {
    return ((lagnaSign - 1 + (h - 1)) % 12) + 1;
  };

  const vargaList = [
    { code: "D1", label: "D1 Lagna", desc: "Overall Life" },
    { code: "D2", label: "D2 Hora", desc: "Wealth" },
    { code: "D3", label: "D3 Drekkana", desc: "Siblings & Courage" },
    { code: "D4", label: "D4 Chaturthamsha", desc: "Property & Home" },
    { code: "D7", label: "D7 Saptamsha", desc: "Children & Progeny" },
    { code: "D9", label: "D9 Navamsha", desc: "Spouse & Dharma" },
    { code: "D10", label: "D10 Dashamsha", desc: "Career & Status" },
    { code: "D12", label: "D12 Dwadashamsha", desc: "Parents & Lineage" },
    { code: "D16", label: "D16 Shodashamsha", desc: "Vehicles & Luxuries" },
    { code: "D20", label: "D20 Vimshamsha", desc: "Spiritual Worship" },
    { code: "D24", label: "D24 Siddhamsha", desc: "Education & Intellect" },
  ];

  return (
    <div style={{
      background: "#fff",
      border: "1.5px solid #e2e8f0",
      borderRadius: 16,
      padding: 20,
      margin: "16px 0 24px",
      boxShadow: "0 4px 20px rgba(0,0,0,0.04)"
    }}>
      {/* Varga Selector Bar */}
      <div style={{ marginBottom: 16 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: "#475569", marginBottom: 8, display: "flex", alignItems: "center", gap: 6 }}>
          <span>📊 वर्ग चक्र चुनें (Select Chart D1 to D24):</span>
        </div>
        <div style={{ display: "flex", gap: 6, flexWrap: "wrap", overflowX: "auto", paddingBottom: 4 }}>
          {vargaList.map((v) => (
            <button
              key={v.code}
              type="button"
              onClick={() => setSelectedVarga(v.code)}
              style={{
                padding: "6px 12px",
                borderRadius: 16,
                border: selectedVarga === v.code ? "1.5px solid #4f46e5" : "1px solid #cbd5e1",
                background: selectedVarga === v.code ? "#4f46e5" : "#f8fafc",
                color: selectedVarga === v.code ? "#fff" : "#334155",
                fontSize: 12,
                fontWeight: selectedVarga === v.code ? 700 : 500,
                cursor: "pointer",
                transition: "all 0.15s ease"
              }}
              title={v.desc}
            >
              {v.label}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12, flexWrap: "wrap", gap: 8 }}>
        <div>
          <h4 style={{ margin: 0, color: "#1e293b", fontSize: 16 }}>
            🏛️ {currentChart.name} {currentChart.name_hi ? `(${currentChart.name_hi})` : ""} — {selectedVarga} Chart
          </h4>
          <span style={{ fontSize: 12, color: "#64748b" }}>
            विशेष अध्ययन: {currentChart.purpose}
          </span>
        </div>
        <span style={{ fontSize: 12, background: "#f1f5f9", padding: "4px 10px", borderRadius: 20, color: "#475569", fontWeight: 600 }}>
          {selectedVarga} Lagna: {ZODIAC_SIGNS[lagnaSign - 1]}
        </span>
      </div>

      <div style={{
        display: "grid",
        gridTemplateColumns: "repeat(auto-fit, minmax(130px, 1fr))",
        gap: 12,
      }}>
        {Array.from({ length: 12 }, (_, i) => i + 1).map((h) => {
          const planets = houseOccupants[h] || [];
          const isLagna = h === 1;
          const isKendra = [1, 4, 7, 10].includes(h);
          const isTrikona = [1, 5, 9].includes(h);
          return (
            <div
              key={h}
              style={{
                background: isLagna ? "#f0fdf4" : isKendra ? "#f8fafc" : "#ffffff",
                border: isLagna ? "2px solid #22c55e" : isTrikona ? "1.5px solid #cbd5e1" : "1px solid #e2e8f0",
                borderRadius: 10,
                padding: "10px 12px",
                minHeight: 85,
                display: "flex",
                flexDirection: "column",
                justifyContent: "space-between",
                position: "relative"
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", fontSize: 11, color: "#64748b" }}>
                <strong>House {h}</strong>
                <span style={{ color: "#94a3b8" }}>Rashi {getSignForHouse(h)}</span>
              </div>
              <div style={{ margin: "6px 0", display: "flex", flexWrap: "wrap", gap: 4 }}>
                {planets.length > 0 ? (
                  planets.map((p) => (
                    <span
                      key={p}
                      style={{
                        fontSize: 12,
                        fontWeight: 700,
                        background: "#6366f1",
                        color: "#fff",
                        padding: "2px 6px",
                        borderRadius: 6
                      }}
                    >
                      {p.slice(0, 3)}
                    </span>
                  ))
                ) : (
                  <span style={{ fontSize: 11, color: "#cbd5e1" }}>—</span>
                )}
              </div>
              <div style={{ fontSize: 10, color: "#94a3b8" }}>
                {isLagna ? "Lagna / Tanu" : h === 4 ? "Sukha" : h === 7 ? "Jaya" : h === 10 ? "Karma" : ""}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

// ── MODULE 2: SAWAL - JAWAB (कार्य सिद्धि: "काम होगा या नहीं?") ──────────────
function SawalJawabModule({ chart }) {
  const harmonized = chart.harmonized_event_predictions || {};
  const decisionMatrix = chart.decision_matrix || [];

  const goalKeys = [
    { key: "job_career", label: "💼 नौकरी व प्रमोशन (Job & Career)", icon: "💼" },
    { key: "business_startup", label: "🏢 नया व्यापार व पार्टनरशिप (Business)", icon: "🏢" },
    { key: "marriage", label: "💍 विवाह व जीवनसाथी (Marriage)", icon: "💍" },
    { key: "house_property", label: "🏠 मकान व प्रॉपर्टी निर्माण (Property)", icon: "🏠" },
    { key: "child_birth", label: "👶 संतान सुख व समय (Progeny)", icon: "👶" },
    { key: "vehicle", label: "🚗 नया वाहन खरीद (Vehicle)", icon: "🚗" },
    { key: "wealth_debt", label: "💰 कर्ज मुक्ति व धन लाभ (Wealth & Debt)", icon: "💰" },
    { key: "foreign_travel", label: "✈️ विदेश यात्रा व सेटलमेंट (Foreign Travel)", icon: "✈️" },
    { key: "health_recovery", label: "🌿 रोग मुक्ति व स्वास्थ्य लाभ (Health)", icon: "🌿" },
  ];

  const [selectedGoal, setSelectedGoal] = useState("job_career");
  const currentPrediction = harmonized[selectedGoal] || null;

  // Determine clear binary-style verdict
  const isAffirmative = currentPrediction && (
    currentPrediction.verdict_code === "SUCCESS_PROMISED" ||
    currentPrediction.verdict_code === "PROMISED" ||
    (currentPrediction.unified_score >= 60)
  );

  const isChallenging = currentPrediction && (
    currentPrediction.verdict_code === "CHALLENGING_DELAY" ||
    currentPrediction.verdict_code === "AVOID" ||
    (currentPrediction.unified_score < 40)
  );

  return (
    <div>
      {/* Intro Banner */}
      <div style={{
        background: "linear-gradient(135deg, #1e1b4b, #312e81)",
        color: "#fff",
        borderRadius: 16,
        padding: "20px 24px",
        marginBottom: 24,
        boxShadow: "0 8px 24px rgba(49, 46, 129, 0.2)"
      }}>
        <div style={{ display: "inline-block", background: "rgba(255,255,255,0.15)", padding: "3px 10px", borderRadius: 12, fontSize: 11, fontWeight: 700, textTransform: "uppercase", letterSpacing: 1 }}>
          🎯 सवाल - जवाब एवं कार्य सिद्धि इंजन
        </div>
        <h3 style={{ margin: "8px 0 4px", fontSize: 22, fontWeight: 800 }}>
          "यह काम होगा या नहीं होगा?" — सीधा सटीक उत्तर
        </h3>
        <p style={{ margin: 0, fontSize: 13.5, color: "#c7d2fe", lineHeight: 1.5 }}>
          KP ज्योतिष (Cuspal Sub Lord), कार्य सिद्धि योग एवं विंशोत्तरी दशा चक्र के आधार पर आपके प्रश्न का स्पष्ट निर्णय एवं शुभ समय।
        </p>
      </div>

      {/* Goal Selector Pills */}
      <div style={{ marginBottom: 20 }}>
        <div style={{ fontSize: 13, fontWeight: 700, color: "#334155", marginBottom: 8 }}>
          प्रश्न का विषय चुनें (Select Your Question Area):
        </div>
        <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
          {goalKeys.map((g) => (
            <button
              key={g.key}
              type="button"
              onClick={() => setSelectedGoal(g.key)}
              style={{
                padding: "8px 14px",
                borderRadius: 12,
                border: selectedGoal === g.key ? "2px solid #4f46e5" : "1px solid #cbd5e1",
                background: selectedGoal === g.key ? "#4f46e5" : "#ffffff",
                color: selectedGoal === g.key ? "#ffffff" : "#334155",
                fontSize: 13,
                fontWeight: selectedGoal === g.key ? 700 : 500,
                cursor: "pointer",
                boxShadow: selectedGoal === g.key ? "0 4px 12px rgba(79, 70, 229, 0.25)" : "none",
                transition: "all 0.15s ease"
              }}
            >
              {g.label}
            </button>
          ))}
        </div>
      </div>

      {/* Direct Binary Verdict Card */}
      {currentPrediction ? (
        <div style={{
          background: "#ffffff",
          borderRadius: 18,
          padding: 24,
          border: isAffirmative ? "2px solid #22c55e" : isChallenging ? "2px solid #ef4444" : "2px solid #f59e0b",
          boxShadow: "0 8px 30px rgba(0,0,0,0.06)",
          marginBottom: 24
        }}>
          {/* Main Verdict Header */}
          <div style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            flexWrap: "wrap",
            gap: 12,
            paddingBottom: 16,
            borderBottom: "1px solid #f1f5f9"
          }}>
            <div>
              <span style={{ fontSize: 12, color: "#64748b", textTransform: "uppercase", fontWeight: 700 }}>
                {currentPrediction.title_hi} का स्पष्ट निर्णय:
              </span>
              <div style={{
                fontSize: 24,
                fontWeight: 900,
                color: isAffirmative ? "#16a34a" : isChallenging ? "#dc2626" : "#d97706",
                marginTop: 4,
                display: "flex",
                alignItems: "center",
                gap: 8
              }}>
                {isAffirmative ? "✅ हाँ — यह काम अनुकूल होगा!" :
                 isChallenging ? "🛑 नहीं — अभी यह काम टालें (भारी बाधा/विलंब)!" :
                 "⚠️ सावधानी के साथ — पूर्व उपाय के बाद संभव!"}
              </div>
              <div style={{ fontSize: 13, color: "#475569", marginTop: 4 }}>
                {currentPrediction.verdict_hi}
              </div>
            </div>

            {/* Score Pill */}
            <div style={{ textAlign: "right" }}>
              <div style={{ fontSize: 11, color: "#64748b" }}>कार्य सिद्धि संभावना</div>
              <div style={{
                fontSize: 28,
                fontWeight: 800,
                color: isAffirmative ? "#16a34a" : isChallenging ? "#dc2626" : "#d97706"
              }}>
                {Math.round(currentPrediction.unified_score || 50)}%
              </div>
            </div>
          </div>

          {/* Timing & Exact Dates */}
          {currentPrediction.exact_dates && currentPrediction.exact_dates.length > 0 && (
            <div style={{ marginTop: 18, padding: "14px 16px", background: "#f8fafc", borderRadius: 12, border: "1px solid #e2e8f0" }}>
              <strong style={{ fontSize: 14, color: "#1e293b", display: "flex", alignItems: "center", gap: 6 }}>
                ⏳ सर्वोत्तम शुभ समय व दिनांक (Auspicious Time Window):
              </strong>
              <div style={{ marginTop: 8, display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))", gap: 10 }}>
                {currentPrediction.exact_dates.slice(0, 2).map((d, i) => (
                  <div key={i} style={{ padding: "10px 12px", background: "#ffffff", borderRadius: 8, border: "1px solid #cbd5e1" }}>
                    <div style={{ fontWeight: 700, fontSize: 13.5, color: "#4f46e5" }}>
                      📅 {d.target_window}
                    </div>
                    {d.exact_hour_window && (
                      <div style={{ fontSize: 11.5, color: "#64748b", marginTop: 2 }}>
                        शुभ मुहूर्त काल: {d.exact_hour_window}
                      </div>
                    )}
                    {d.remedy_unlock_hi && (
                      <div style={{ fontSize: 11.5, color: "#166534", marginTop: 4, background: "#f0fdf4", padding: "4px 8px", borderRadius: 6 }}>
                        💡 {d.remedy_unlock_hi}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Blockers & Formed Yogas */}
          {currentPrediction.vedic_karya_siddhi && (
            <div style={{ marginTop: 16, display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 12 }}>
              {currentPrediction.vedic_karya_siddhi.formed_yogas && currentPrediction.vedic_karya_siddhi.formed_yogas.length > 0 && (
                <div style={{ padding: 12, background: "#f0fdf4", borderRadius: 10, border: "1px solid #bbf7d0" }}>
                  <div style={{ fontSize: 12, fontWeight: 700, color: "#166534", marginBottom: 4 }}>
                    ✨ सहायक योग (Favorable Indicators):
                  </div>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "#14532d" }}>
                    {currentPrediction.vedic_karya_siddhi.formed_yogas.map((y, idx) => (
                      <li key={idx}><strong>{y.name_hi}:</strong> {y.description}</li>
                    ))}
                  </ul>
                </div>
              )}

              {currentPrediction.vedic_karya_siddhi.blockers && currentPrediction.vedic_karya_siddhi.blockers.length > 0 && (
                <div style={{ padding: 12, background: "#fef2f2", borderRadius: 10, border: "1px solid #fecaca" }}>
                  <div style={{ fontSize: 12, fontWeight: 700, color: "#991b1b", marginBottom: 4 }}>
                    ⚠️ मुख्य बाधाएं (Critical Blockers):
                  </div>
                  <ul style={{ margin: 0, paddingLeft: 18, fontSize: 12, color: "#7f1d1d" }}>
                    {currentPrediction.vedic_karya_siddhi.blockers.map((b, idx) => (
                      <li key={idx}>{b}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
      ) : null}

      {/* Decision Matrix: 6 Instant Life Questions */}
      {decisionMatrix.length > 0 && (
        <div style={{ background: "#ffffff", borderRadius: 18, padding: 22, border: "1px solid #e2e8f0" }}>
          <h4 style={{ margin: "0 0 14px", fontSize: 16, color: "#1e293b", display: "flex", alignItems: "center", gap: 8 }}>
            ⚡ वर्षफल त्वरित निर्णय (6 Instant Life Decisions)
          </h4>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 14 }}>
            {decisionMatrix.map((item) => {
              const code = item.verdict_code;
              const isYes = code === "YES";
              const isAvoid = code === "AVOID";
              const borderColor = isYes ? "#22c55e" : isAvoid ? "#ef4444" : "#f59e0b";
              const badgeBg = isYes ? "#dcfce7" : isAvoid ? "#fee2e2" : "#fef3c7";
              const badgeColor = isYes ? "#15803d" : isAvoid ? "#b91c1c" : "#b45309";

              return (
                <div
                  key={item.id}
                  style={{
                    padding: 16,
                    background: "#f8fafc",
                    borderRadius: 12,
                    borderLeft: `5px solid ${borderColor}`,
                    border: `1px solid #e2e8f0`,
                    borderLeftWidth: 5
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: 8 }}>
                    <div style={{ fontWeight: 700, fontSize: 13.5, color: "#1e293b" }}>
                      {item.question?.hi || item.question?.en}
                    </div>
                    <span style={{
                      padding: "3px 10px",
                      borderRadius: 12,
                      fontSize: 11.5,
                      fontWeight: 800,
                      background: badgeBg,
                      color: badgeColor,
                      whiteSpace: "nowrap"
                    }}>
                      {item.verdict?.hi || item.verdict?.en}
                    </span>
                  </div>
                  <p style={{ margin: "8px 0 0", fontSize: 12, color: "#64748b", lineHeight: 1.5 }}>
                    {item.reason?.hi || item.reason?.en}
                  </p>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}

// ── MODULE 3: UPAY (स्वास्थ्य, धन, करियर आदि संपूर्ण उपाय व परहेज) ────────────
function UpayModule({ chart }) {
  const [domainFilter, setDomainFilter] = useState("all");

  const remedies = chart.prioritized_remedies || [];
  const karmicRins = chart.karmic_rins || [];
  const activeDasha = chart.vimshottari_dasha?.active_period || {};

  const domains = [
    { id: "all", label: "🌟 सभी उपाय (All)" },
    { id: "health", label: "🌿 स्वास्थ्य (Health)" },
    { id: "wealth", label: "💰 धन व कर्ज (Wealth & Debt)" },
    { id: "career", label: "💼 नौकरी व व्यापार (Career)" },
    { id: "karmic", label: "⚖️ पूर्वजन्म ऋण (Karmic Rins)" },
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
          🌿 स्वतः कुंडली विश्लेषण व उपाय परामर्श
        </div>
        <h3 style={{ margin: "8px 0 4px", fontSize: 22, fontWeight: 800 }}>
          कुंडली के मंदे ग्रह, स्वास्थ्य, धन व कर्ज मुक्ति के अचूक उपाय
        </h3>
        <p style={{ margin: 0, fontSize: 13.5, color: "#d1fae5", lineHeight: 1.5 }}>
          आपकी जन्म एवं वर्षफल कुंडली को स्वतः पढ़कर मंदे ग्रहों (Afflicted Planets) और ऋणों को दूर करने के प्रामाणिक ४३-दिवसीय लाल किताब उपाय व सख्त परहेज़।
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
              ⚡ सक्रिय विंशोत्तरी दशा संतुलन उपाय (Running Dasha Balance)
            </span>
            <span style={{ fontSize: 12, background: "#dbeafe", color: "#1e40af", padding: "2px 10px", borderRadius: 12, fontWeight: 600 }}>
              {activeDasha.mahadasha?.lord} (महा) → {activeDasha.antardasha?.lord} (अंतर)
            </span>
          </div>
          <p style={{ margin: "0 0 12px", fontSize: 13, color: "#475569" }}>
            वर्तमान में आप <strong>{activeDasha.mahadasha?.lord}</strong> की महादशा में <strong>{activeDasha.antardasha?.lord}</strong> की अंतर्दशा में हैं। इस समय दशा स्वामी की ऊर्जा को संतुलित करने के लिए निम्नलिखित उपाय अनिवार्य हैं:
          </p>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))", gap: 12 }}>
            <div style={{ background: "#eff6ff", padding: "12px 14px", borderRadius: 10, borderLeft: "4px solid #3b82f6" }}>
              <strong style={{ color: "#1e40af", fontSize: 13 }}>महादशा स्वामी ({activeDasha.mahadasha?.lord}) उपाय:</strong>
              <div style={{ fontSize: 12.5, color: "#1e3a8a", marginTop: 4 }}>
                {activeDasha.mahadasha?.lord === "Jupiter" ? "बृहस्पतिवार को चने की दाल व हल्दी का दान दें, गुरुजनों का आशीर्वाद लें।" :
                 activeDasha.mahadasha?.lord === "Saturn" ? "शनिवार को तिल या सरसों के तेल का छायापात्र दान करें, सफाई कर्मियों का सम्मान करें।" :
                 activeDasha.mahadasha?.lord === "Mercury" ? "बुधवार को हरी मूंग अथवा हरे वस्त्रों का दान दें, कन्याओं को मिष्ठान खिलाएं।" :
                 activeDasha.mahadasha?.lord === "Venus" ? "शुक्रवार को गाय को सफेद पेड़ा या ज्वार खिलाएं, परफ्यूम/स्वच्छता रखें।" :
                 activeDasha.mahadasha?.lord === "Mars" ? "मंगलवार को मीठी रोटियां या गुड़-चना बंदरों/जरूरतमंदों को दें।" :
                 activeDasha.mahadasha?.lord === "Moon" ? "सोमवार को कच्चा दूध या जल शिवलिंग पर अर्पित करें, माता का आशीर्वाद लें।" :
                 activeDasha.mahadasha?.lord === "Sun" ? "नित्य प्रातः तांबे के लोटे से सूर्य को जल दें, पिता का सम्मान रखें।" :
                 activeDasha.mahadasha?.lord === "Rahu" ? "बहते जल में नारियल या जौ प्रवाहित करें, भैरव जी की उपासना करें।" :
                 "कुत्तों को मीठी रोटी खिलाएं, गणेश जी की आराधना करें।"}
              </div>
            </div>
            <div style={{ background: "#fffbeb", padding: "12px 14px", borderRadius: 10, borderLeft: "4px solid #f59e0b" }}>
              <strong style={{ color: "#92400e", fontSize: 13 }}>सख्त परहेज़ (Strict Parhez):</strong>
              <div style={{ fontSize: 12.5, color: "#78350f", marginTop: 4 }}>
                शराब, मांसाहार, परस्त्री गमन एवं झूठी गवाही से पूर्णतः बचें। किसी से भी मुफ्त में वस्तु न लें।
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Karmic Rins (Debts) Section */}
      {(domainFilter === "all" || domainFilter === "karmic") && karmicRins.length > 0 && (
        <div style={{ background: "#ffffff", borderRadius: 16, padding: 22, border: "1px solid #fecaca", marginBottom: 24 }}>
          <h4 style={{ margin: "0 0 14px", fontSize: 16, color: "#991b1b", display: "flex", alignItems: "center", gap: 8 }}>
            ⚖️ पूर्वजन्म के ऋण व दोष मुक्ति (Karmic Debts Analysis)
          </h4>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 14 }}>
            {karmicRins.map((rin, idx) => (
              <div key={idx} style={{ padding: 16, background: "#fef2f2", borderRadius: 12, border: "1px solid #fecaca" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong style={{ color: "#991b1b", fontSize: 14.5 }}>{rin.name}</strong>
                  <span style={{ fontSize: 11, background: "#fee2e2", color: "#7f1d1d", padding: "2px 8px", borderRadius: 8, fontWeight: 700 }}>
                    सक्रिय दोष
                  </span>
                </div>
                <p style={{ fontSize: 12.5, color: "#7f1d1d", margin: "8px 0" }}>
                  {rin.explanation?.hi || rin.cause || rin.explanation?.en}
                </p>
                {rin.remedy && (
                  <div style={{ marginTop: 8, padding: "8px 10px", background: "#ffffff", borderRadius: 8, borderLeft: "4px solid #dc2626", fontSize: 12, color: "#450a0a" }}>
                    <strong>मुक्ति उपाय:</strong> {rin.remedy}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* 43-Day Authentic Lal Kitab Remedies List */}
      {(domainFilter !== "karmic") && (
        <div style={{ background: "#ffffff", borderRadius: 16, padding: 22, border: "1px solid #e2e8f0" }}>
          <h4 style={{ margin: "0 0 14px", fontSize: 16, color: "#065f46", display: "flex", alignItems: "center", gap: 8 }}>
            🌿 कुंडली अनुसार स्वतः अनुशंसित ४३-दिवसीय शास्त्रीय उपाय व सावधानियां
          </h4>
          <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: 16 }}>
            {remedies.map((rem, idx) => (
              <div key={idx} style={{ padding: 18, background: "#f0fdf4", borderRadius: 14, border: "1px solid #bbf7d0" }}>
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong style={{ color: "#166534", fontSize: 14.5 }}>
                    {rem.planet} (भाव {rem.house} में स्थित)
                  </strong>
                  <span style={{ fontSize: 11, background: "#dcfce7", color: "#15803d", padding: "3px 10px", borderRadius: 12, fontWeight: 700 }}>
                    ४३ दिन लगातार
                  </span>
                </div>

                <div style={{ margin: "10px 0 6px", fontSize: 13, color: "#14532d", lineHeight: 1.5 }}>
                  <strong style={{ color: "#065f46" }}>मुख्य शास्त्रीय उपाय:</strong> {rem.action || rem.remedy}
                </div>

                {rem.parhez && (
                  <div style={{
                    fontSize: 12,
                    color: "#92400e",
                    background: "#fef3c7",
                    padding: "8px 12px",
                    borderRadius: 8,
                    marginTop: 8,
                    borderLeft: "4px solid #f59e0b"
                  }}>
                    <strong>सख्त परहेज़ (क्या बिल्कुल न करें):</strong> {rem.parhez}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ── AI Reading Panel ──────────────────────────────────────────────────────────
function AIReadingPanel({ chart }) {
  const [aiText, setAiText] = useState("");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [focus, setFocus] = useState("overall");
  const [language, setLanguage] = useState("hi");
  const [tokenCount, setTokenCount] = useState(null);
  const abortRef = useRef(null);

  async function startReading() {
    setAiText("");
    setAiError("");
    setTokenCount(null);
    setAiLoading(true);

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
              setAiError(msg.error);
            } else if (msg.text) {
              setAiText((prev) => prev + msg.text);
            } else if (msg.done && msg.total_tokens) {
              setTokenCount(msg.total_tokens);
            }
          } catch {
            // ignore non-json SSE
          }
        }
      }
    } catch (err) {
      if (err.name !== "AbortError") {
        setAiError(err.message || "Could not connect to the AI service.");
      }
    } finally {
      setAiLoading(false);
    }
  }

  function stopReading() {
    abortRef.current?.abort();
    setAiLoading(false);
  }

  const focusOptions = [
    { value: "overall", label: "🌐 समग्र जीवन फलादेश (Overall)" },
    { value: "career", label: "💼 करियर, धन व आजीविका (Career)" },
    { value: "relationships", label: "💑 विवाह व पारिवारिक संबंध (Relationships)" },
    { value: "health", label: "🌿 स्वास्थ्य व दीर्घायु (Health)" },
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
          ✨ AI ज्योतिष गुरु परामर्श (Live Gemini AI)
        </h3>
        <span style={{ fontSize: 11, fontWeight: 600, color: "#6366f1", background: "#e0e7ff", padding: "3px 10px", borderRadius: 12 }}>
          Google Gemini AI
        </span>
      </div>
      <p style={{ margin: "0 0 16px", fontSize: 13, color: "#64748b" }}>
        आपकी संपूर्ण कुंडली एवं दशाओं को पढ़कर AI गुरु द्वारा सीधा व्यक्तिगत ज्योतिषीय फलादेश।
      </p>

      {/* Focus selector */}
      <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 12 }}>
        {focusOptions.map((o) => (
          <button
            key={o.value}
            onClick={() => setFocus(o.value)}
            disabled={aiLoading}
            style={{
              padding: "6px 14px",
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

      {/* Language selector */}
      <div style={{ display: "flex", gap: 8, marginBottom: 18 }}>
        <button
          onClick={() => setLanguage("hi")}
          disabled={aiLoading}
          style={{
            padding: "5px 14px",
            borderRadius: 16,
            border: language === "hi" ? "1.5px solid #4f46e5" : "1px solid #cbd5e1",
            background: language === "hi" ? "#4f46e5" : "#fff",
            color: language === "hi" ? "#fff" : "#334155",
            fontSize: 12,
            cursor: "pointer"
          }}
        >
          हिंदी (Devanagari)
        </button>
        <button
          onClick={() => setLanguage("en")}
          disabled={aiLoading}
          style={{
            padding: "5px 14px",
            borderRadius: 16,
            border: language === "en" ? "1.5px solid #4f46e5" : "1px solid #cbd5e1",
            background: language === "en" ? "#4f46e5" : "#fff",
            color: language === "en" ? "#fff" : "#334155",
            fontSize: 12,
            cursor: "pointer"
          }}
        >
          English
        </button>
      </div>

      {/* Action button */}
      {!aiLoading ? (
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
          {aiText ? "🔄 पुनः फलादेश प्राप्त करें" : "✨ AI गुरु से फलादेश पूछें"}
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
          ⏹ फलादेश रोकें (Stop)
        </button>
      )}

      {aiError && (
        <div style={{ marginTop: 14, padding: "12px 16px", background: "#fef2f2", borderRadius: 10, color: "#991b1b", fontSize: 13, border: "1px solid #fecaca" }}>
          ⚠️ <strong>त्रुटि:</strong> {aiError}
          {aiError.includes("GEMINI_API_KEY") && (
            <p style={{ margin: "4px 0 0" }}>AI फलादेश सक्रिय करने हेतु बैकएंड में <code>GEMINI_API_KEY</code> सेट करें।</p>
          )}
        </div>
      )}

      {(aiText || aiLoading) && (
        <div style={{
          marginTop: 18,
          padding: 20,
          borderRadius: 12,
          background: "#fff",
          border: "1px solid #e0e7ff",
          lineHeight: 1.8,
          fontSize: 14.5,
          color: "#1e293b",
          whiteSpace: "pre-wrap",
          maxHeight: 500,
          overflowY: "auto"
        }}>
          {aiText}
        </div>
      )}

      {tokenCount && !aiLoading && (
        <p style={{ fontSize: 11, color: "#94a3b8", marginTop: 8, textAlign: "right" }}>
          Tokens used: {tokenCount.toLocaleString()}
        </p>
      )}
    </div>
  );
}

// ── Main Astro Pro Application ───────────────────────────────────────────────
export default function App() {
  const [form, setForm] = useState(initialForm);
  const [manualCoords, setManualCoords] = useState(false);
  const [cityQuery, setCityQuery] = useState(initialForm.location);
  const [suggestions, setSuggestions] = useState([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [chart, setChart] = useState(null);
  const [activeModule, setActiveModule] = useState("kundali"); // 'kundali' | 'sawal' | 'upay' | 'ai'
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
      const res = await fetch(`${API_BASE}/api/chart`, {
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
      setError(err.message || "Failed to calculate astrological chart.");
    } finally {
      setLoading(false);
    }
  }

  // 4 Main Architecture Pillars drawn by the user:
  const modules = [
    {
      id: "kundali",
      title: "🏛️ कुंडली व वर्ग चक्र (D1-D24)",
      subtitle: "संपूर्ण कुंडली, D1 से D24 तक सभी वर्ग चार्ट, पंचांग व दशा",
      color: "#4f46e5"
    },
    {
      id: "sawal",
      title: "🎯 सवाल - जवाब (कार्य सिद्धि)",
      subtitle: "काम होगा या नहीं होगा? सीधा व सटीक निर्णय",
      color: "#0284c7"
    },
    {
      id: "upay",
      title: "🌿 स्वतः उपाय व परहेज़",
      subtitle: "स्वास्थ्य, धन, ऋण मुक्ति के अचूक ४३-दिवसीय लाल किताब उपाय",
      color: "#059669"
    },
    {
      id: "ai",
      title: "✨ AI गुरु परामर्श",
      subtitle: "Gemini AI द्वारा लाइव व्यक्तिगत फलादेश",
      color: "#7c3aed"
    },
  ];

  return (
    <main style={{
      maxWidth: 1140,
      margin: "0 auto",
      padding: "32px 18px 80px",
      fontFamily: "system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
      color: "#0f172a"
    }}>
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
          ✦ Astro Pro App
        </div>
        <h1 style={{ fontSize: "clamp(2rem, 4.5vw, 2.7rem)", margin: "10px 0 6px", color: "#1e1b4b", fontWeight: 900 }}>
          वैदिक कुंडली, कार्य सिद्धि एवं लाल किताब उपाय
        </h1>
        <p style={{ color: "#64748b", fontSize: 14.5, maxWidth: 650, margin: "0 auto", lineHeight: 1.5 }}>
          D1 से D24 वर्ग चक्र, प्रश्न निर्णय ("काम होगा या नहीं?"), एवं स्वतः स्वास्थ्य, धन व कर्ज मुक्ति उपाय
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
          📝 जन्म विवरण दर्ज करें (Birth Details)
        </h3>

        <form onSubmit={submitForm} style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))", gap: 16 }}>
          <div>
            <label style={{ display: "block", fontSize: 12.5, fontWeight: 600, color: "#475569", marginBottom: 5 }}>
              नाम (Full Name)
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
              जन्म दिनांक (Date of Birth)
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
              जन्म समय (Time of Birth)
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
              जन्म स्थान (City - स्वतः खोज)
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
              placeholder="शहर लिखें (e.g. Delhi, Mumbai, Jaipur)"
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
              {manualCoords ? "✕ अक्षांश / देशांतर छिपाएं" : "⚙️ कस्टम अक्षांश, देशांतर व समय (Optional)"}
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
              {loading ? "कुंडली तैयार हो रही है..." : "🔮 कुंडली व फलादेश तैयार करें"}
            </button>
          </div>
        </form>

        {error && (
          <div style={{ marginTop: 18, padding: "12px 16px", background: "#fef2f2", color: "#b91c1c", borderRadius: 10, border: "1px solid #fecaca", fontSize: 13.5 }}>
            ⚠️ <strong>त्रुटि:</strong> {error}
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
                {chart.name} का संपूर्ण ज्योतिषीय विश्लेषण
              </h2>
              <p style={{ margin: "4px 0 0", color: "#64748b", fontSize: 13 }}>
                अयनांश: <strong>{chart.ayanamsha}</strong> ({chart.ayanamsha_degrees}°) · {chart.house_system} भाव प्रणाली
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
              🖨️ रिपोर्ट प्रिंट / PDF सेव करें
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
              {chart.panchang && (
                <div style={{ background: "#fff", borderRadius: 16, padding: 20, border: "1px solid #e2e8f0", marginBottom: 20 }}>
                  <h4 style={{ margin: "0 0 12px", fontSize: 15, color: "#334155" }}>
                    🗓️ जन्म समय का पंचांग विवरण (Birth Panchang)
                  </h4>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))", gap: 12 }}>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>तिथि</div>
                      <strong style={{ fontSize: 14 }}>{chart.panchang.tithi?.name || "—"}</strong>
                    </div>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>नक्षत्र व स्वामी</div>
                      <strong style={{ fontSize: 14 }}>
                        {chart.panchang.nakshatra?.name || "—"} ({chart.panchang.nakshatra?.lord} स्वामी)
                      </strong>
                    </div>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>योग</div>
                      <strong style={{ fontSize: 14 }}>{chart.panchang.yoga?.name || "—"}</strong>
                    </div>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>करण</div>
                      <strong style={{ fontSize: 14 }}>{chart.panchang.karana?.name || "—"}</strong>
                    </div>
                    <div style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10 }}>
                      <div style={{ fontSize: 11, color: "#64748b" }}>वार (Day)</div>
                      <strong style={{ fontSize: 14 }}>{chart.panchang.vaar || "—"}</strong>
                    </div>
                  </div>
                </div>
              )}

              {/* 120-Year Vimshottari Mahadasha Timeline */}
              {chart.vimshottari_dasha && (
                <div style={{ background: "#fff", borderRadius: 16, padding: 20, border: "1px solid #e2e8f0", marginBottom: 20 }}>
                  <h4 style={{ margin: "0 0 12px", fontSize: 15, color: "#334155" }}>
                    🪐 १२०-वर्षीय विंशोत्तरी दशा चक्र (120-Year Dasha Timeline)
                  </h4>
                  <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 12 }}>
                    {(chart.vimshottari_dasha.mahadashas || []).map((m) => (
                      <div key={m.lord + m.start_date} style={{ padding: "10px 14px", background: "#f8fafc", borderRadius: 10, border: "1px solid #e2e8f0" }}>
                        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                          <strong style={{ fontSize: 14, color: "#1e293b" }}>{m.lord} दशा</strong>
                          <span style={{ fontSize: 11, color: "#64748b" }}>{m.duration_years} वर्ष</span>
                        </div>
                        <div style={{ fontSize: 12, color: "#64748b", marginTop: 4 }}>
                          {m.start_date} से {m.end_date}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}

          {/* ── PILLAR 2: SAWAL - JAWAB (कार्य सिद्धि) ── */}
          {activeModule === "sawal" && (
            <SawalJawabModule chart={chart} />
          )}

          {/* ── PILLAR 3: UPAY (स्वतः कुंडली उपाय व परहेज़) ── */}
          {activeModule === "upay" && (
            <UpayModule chart={chart} />
          )}

          {/* ── PILLAR 4: AI GURU READING ── */}
          {activeModule === "ai" && (
            <AIReadingPanel chart={chart} />
          )}

          {/* Footer Notice */}
          <footer style={{ marginTop: 36, textAlign: "center", color: "#94a3b8", fontSize: 12 }}>
            {chart.notice || "ज्योतिषीय फलादेश सांस्कृतिक व जीवन चिंतन हेतु हैं, यह किसी चिकित्सीय, कानूनी अथवा वित्तीय सलाह का विकल्प नहीं हैं।"}
          </footer>
        </section>
      )}
    </main>
  );
}
