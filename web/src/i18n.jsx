import { createContext, useContext, useState } from "react";

const LangContext = createContext({ lang: "hi", setLang: () => {} });

function readSavedLang() {
  try {
    return localStorage.getItem("jv-lang") === "en" ? "en" : "hi";
  } catch {
    return "hi"; // storage can be blocked (private mode)
  }
}

export function LangProvider({ children }) {
  const [lang, setLangState] = useState(readSavedLang);
  const setLang = (next) => {
    setLangState(next);
    try {
      localStorage.setItem("jv-lang", next);
    } catch {
      /* ignore */
    }
  };
  return <LangContext.Provider value={{ lang, setLang }}>{children}</LangContext.Provider>;
}

export function useLang() {
  const { lang, setLang } = useContext(LangContext);
  return { lang, setLang, t: (hi, en) => (lang === "hi" ? hi : en) };
}

const DEVANAGARI = /[ऀ-ॿ]/;
const BILINGUAL = /^(.*?)\s*\(([^()]*)\)\s*$/;

// "हिंदी (English)" -> one side by language. Anything else is returned unchanged.
export function bi(text, lang) {
  if (typeof text !== "string") return text;
  const m = text.match(BILINGUAL);
  if (!m || !DEVANAGARI.test(m[1]) || DEVANAGARI.test(m[2])) return text;
  return lang === "hi" ? m[1] : m[2];
}

export function LanguageToggle() {
  const { lang, setLang } = useLang();
  const btn = (code, label) => (
    <button
      type="button"
      onClick={() => setLang(code)}
      aria-pressed={lang === code}
      style={{
        padding: "6px 14px",
        border: 0,
        borderRadius: 16,
        fontSize: 13,
        fontWeight: 700,
        cursor: "pointer",
        background: lang === code ? "#4f46e5" : "transparent",
        color: lang === code ? "#fff" : "#334155",
      }}
    >
      {label}
    </button>
  );
  return (
    <div role="group" aria-label="Language" style={{ display: "inline-flex", gap: 2, padding: 3, background: "#fff", border: "1px solid #cbd5e1", borderRadius: 20 }}>
      {btn("hi", "हिंदी")}
      {btn("en", "English")}
    </div>
  );
}

const PLANET_HI = { Sun: "सूर्य", Moon: "चंद्र", Mars: "मंगल", Mercury: "बुध", Jupiter: "गुरु", Venus: "शुक्र", Saturn: "शनि", Rahu: "राहु", Ketu: "केतु" };
export const pn = (planet, lang) => (lang === "hi" ? PLANET_HI[planet] || planet : planet);
