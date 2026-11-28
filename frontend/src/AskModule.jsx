import { useEffect, useRef, useState } from "react";
import { useLang } from "./i18n.jsx";

const QUICK = [
  ["💼", "नौकरी", "Job", "मेरी नौकरी कब लगेगी?", "When will I get a job?"],
  ["💍", "विवाह", "Marriage", "मेरी शादी कब होगी?", "When will I get married?"],
  ["🏢", "व्यापार", "Business", "क्या मुझे व्यापार शुरू करना चाहिए?", "Should I start a business?"],
  ["🎓", "शिक्षा", "Education", "मेरी पढ़ाई और परीक्षा कैसी रहेगी?", "How will my studies and exams go?"],
  ["🏠", "संपत्ति", "Property", "मैं घर कब खरीद पाऊँगा?", "When can I buy a house?"],
  ["👶", "संतान", "Children", "संतान सुख कब मिलेगा?", "When will I have children?"],
  ["🚗", "वाहन", "Vehicle", "नया वाहन कब लूँ?", "When should I buy a car?"],
  ["💰", "धन", "Money", "मेरी आर्थिक स्थिति कब सुधरेगी?", "When will my finances improve?"],
  ["✈️", "विदेश", "Abroad", "क्या मैं विदेश जा पाऊँगा?", "Will I go abroad?"],
  ["🌿", "स्वास्थ्य", "Health", "मेरा स्वास्थ्य कैसा रहेगा?", "How will my health be?"],
];

const TONE = {
  yes: ["#16a34a", "#f0fdf4", "#86efac"],
  caution: ["#d97706", "#fffbeb", "#fde68a"],
  no: ["#dc2626", "#fef2f2", "#fecaca"],
};

function birthPayload(chart) {
  const b = chart.birth_details;
  return {
    name: chart.name || "—",
    birth_date: b.date,
    birth_time: b.time.slice(0, 5),
    location: b.location,
    latitude: b.latitude,
    longitude: b.longitude,
    ...(b.timezone_name ? { timezone_name: b.timezone_name } : { utc_offset: b.utc_offset }),
  };
}

function Answer({ a }) {
  const { t } = useLang();
  const [color, bg, border] = TONE[a.verdict] || ["#4338ca", "#eef2ff", "#c7d2fe"];
  const strength = { strong: t("प्रबल", "Strong"), moderate: t("मध्यम", "Moderate"), weak: t("कमज़ोर", "Weak") };
  return (
    <div style={{ background: bg, border: `1px solid ${border}`, borderRadius: 14, padding: "12px 14px" }}>
      <div style={{ display: "flex", justifyContent: "space-between", gap: 10, flexWrap: "wrap", alignItems: "baseline" }}>
        <strong style={{ color, fontSize: 15 }}>{a.headline}</strong>
        {a.score != null && (
          <span style={{ fontSize: 12, color: "#475569" }}>{t("अनुकूलता", "Favourability")}: <strong style={{ color }}>{a.score}%</strong></span>
        )}
      </div>
      {a.points.length > 0 && (
        <ul style={{ margin: "8px 0 0", paddingLeft: 18, fontSize: 13, lineHeight: 1.55, color: "#334155" }}>
          {a.points.map((p, i) => <li key={i}>{p}</li>)}
        </ul>
      )}
      {a.windows.length > 0 && (
        <div style={{ marginTop: 10 }}>
          <div style={{ fontSize: 12, fontWeight: 700, color: "#334155" }}>⏳ {t("अनुकूल समय अवधि", "Favourable periods")}</div>
          <div style={{ display: "grid", gap: 4, marginTop: 4 }}>
            {a.windows.map((w, i) => (
              <div key={i} style={{ display: "flex", justifyContent: "space-between", gap: 8, fontSize: 12.5, background: "#fff", borderRadius: 8, padding: "5px 9px", border: "1px solid #e2e8f0" }}>
                <span><strong>{w.label}</strong> <span style={{ color: "#64748b" }}>· {w.period}</span></span>
                <span style={{ color: w.strength === "strong" ? "#16a34a" : w.strength === "moderate" ? "#d97706" : "#94a3b8", fontWeight: 700 }}>{strength[w.strength]}</span>
              </div>
            ))}
          </div>
        </div>
      )}
      {a.remedy && (
        <div style={{ marginTop: 10, fontSize: 12.5, background: "#fff", borderLeft: "4px solid #059669", borderRadius: 6, padding: "6px 10px", color: "#14532d" }}>
          🌿 <strong>{t("सरल उपाय", "Simple remedy")}:</strong> {a.remedy}
        </div>
      )}
    </div>
  );
}

export default function AskModule({ chart, API_BASE, children }) {
  const { lang, t } = useLang();
  const [messages, setMessages] = useState([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const endRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" });
  }, [messages, busy]);

  async function send(question) {
    const q = question.trim();
    if (!q || busy) return;
    setText("");
    setMessages((m) => [...m, { role: "user", text: q }]);
    setBusy(true);
    try {
      const res = await fetch(`${API_BASE}/api/ask`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...birthPayload(chart), question: q, language: lang }),
      });
      if (!res.ok) throw new Error(`${res.status}`);
      const answer = await res.json();
      setMessages((m) => [...m, { role: "bot", answer }]);
    } catch {
      setMessages((m) => [...m, { role: "bot", error: t("उत्तर नहीं मिल सका। कृपया पुनः प्रयास करें।", "Couldn't get an answer. Please try again.") }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div>
      <div style={{ background: "#fff", border: "1.5px solid #e2e8f0", borderRadius: 16, overflow: "hidden" }}>
        <div style={{ background: "linear-gradient(135deg, #1e1b4b, #312e81)", color: "#fff", padding: "14px 18px" }}>
          <strong style={{ fontSize: 16 }}>💬 {t("ज्योतिषी से पूछें", "Ask the Astrologer")}</strong>
          <div style={{ fontSize: 12.5, color: "#c7d2fe", marginTop: 2 }}>
            {t("कोई भी प्रश्न पूछें — नौकरी, विवाह, स्वास्थ्य, परिवार, विदेश या कुछ भी। उत्तर आपकी कुंडली से।",
               "Ask anything — job, marriage, health, family, travel or more. Answers come from your chart.")}
          </div>
        </div>

        <div style={{ padding: 16, minHeight: 260, maxHeight: 520, overflowY: "auto", display: "grid", gap: 10, alignContent: "start", background: "#f8fafc" }}>
          <div style={{ fontSize: 13.5, color: "#334155", background: "#fff", border: "1px solid #e2e8f0", borderRadius: 14, padding: "10px 14px", maxWidth: "85%" }}>
            🙏 {t(`नमस्ते ${chart.name}! अपना प्रश्न नीचे लिखें या किसी विषय पर टैप करें।`,
                  `Namaste ${chart.name}! Type your question below or tap a topic.`)}
          </div>
          {messages.map((m, i) =>
            m.role === "user" ? (
              <div key={i} style={{ justifySelf: "end", maxWidth: "85%", background: "#4f46e5", color: "#fff", borderRadius: 14, padding: "9px 14px", fontSize: 14 }}>{m.text}</div>
            ) : (
              <div key={i} style={{ maxWidth: "95%" }}>
                {m.error ? <div style={{ color: "#b91c1c", fontSize: 13 }}>⚠️ {m.error}</div> : <Answer a={m.answer} />}
              </div>
            )
          )}
          {busy && <div style={{ color: "#64748b", fontSize: 13 }}>✨ {t("कुंडली देख रहा हूँ…", "Reading your chart…")}</div>}
          <div ref={endRef} />
        </div>

        <div style={{ padding: "10px 14px", borderTop: "1px solid #e2e8f0", display: "flex", gap: 6, flexWrap: "wrap" }}>
          {QUICK.map(([icon, hi, en, qHi, qEn]) => (
            <button key={en} type="button" disabled={busy} onClick={() => send(lang === "hi" ? qHi : qEn)}
                    style={{ padding: "5px 11px", borderRadius: 16, border: "1px solid #cbd5e1", background: "#fff", fontSize: 12.5, color: "#334155", cursor: "pointer" }}>
              {icon} {t(hi, en)}
            </button>
          ))}
        </div>

        <form onSubmit={(e) => { e.preventDefault(); send(text); }} style={{ display: "flex", gap: 8, padding: "0 14px 14px" }}>
          <input value={text} onChange={(e) => setText(e.target.value)} maxLength={500}
                 placeholder={t("अपना प्रश्न लिखें… (जैसे: क्या मुझे प्रमोशन मिलेगा?)", "Type your question… (e.g. Will I get a promotion?)")}
                 aria-label={t("प्रश्न", "Question")}
                 style={{ flex: 1, minWidth: 0, padding: "11px 14px", borderRadius: 12, border: "1px solid #cbd5e1", fontSize: 14 }} />
          <button type="submit" disabled={busy || !text.trim()}
                  style={{ padding: "0 20px", borderRadius: 12, border: 0, background: busy || !text.trim() ? "#a5b4fc" : "#4f46e5", color: "#fff", fontWeight: 700 }}>
            {t("पूछें", "Ask")}
          </button>
        </form>
      </div>
      <p style={{ fontSize: 11.5, color: "#94a3b8", margin: "8px 4px 0" }}>
        {t("उत्तर पारंपरिक ज्योतिष पर आधारित संकेत हैं, गारंटी नहीं।", "Answers are traditional-astrology indications, not guarantees.")}
      </p>
      {children}
    </div>
  );
}
