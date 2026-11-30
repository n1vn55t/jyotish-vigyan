import { useLang } from "./i18n.jsx";

// North Indian (diamond) chart: one square, houses fixed, signs rotate. Houses run anticlockwise from the top.
// Polygon points (viewBox 400x400): corners A,B,C,D; edge midpoints T,R,Bt,L; inner diamond P1..P4; centre O.
const A = "0,0", B = "400,0", C = "400,400", D = "0,400";
const T = "200,0", R = "400,200", Bt = "200,400", L = "0,200", O = "200,200";
const P1 = "100,100", P2 = "300,100", P3 = "300,300", P4 = "100,300";

// polygon, planet-text centre, sign-number position
const HOUSES = {
  1: [[T, P1, O, P2], [200, 92], [200, 178]],
  2: [[A, T, P1], [100, 38], [100, 82]],
  3: [[A, P1, L], [38, 100], [72, 100]],
  4: [[L, P1, O, P4], [92, 200], [178, 200]],
  5: [[L, P4, D], [38, 300], [72, 300]],
  6: [[D, P4, Bt], [100, 362], [100, 318]],
  7: [[P4, Bt, P3, O], [200, 308], [200, 224]],
  8: [[Bt, P3, C], [300, 362], [300, 318]],
  9: [[P3, C, R], [362, 300], [328, 300]],
  10: [[O, P3, R, P2], [308, 200], [224, 200]],
  11: [[R, P2, B], [362, 100], [328, 100]],
  12: [[B, P2, T], [300, 38], [300, 82]],
};

const ABBR = {
  hi: { Sun: "सू", Moon: "चं", Mars: "मं", Mercury: "बु", Jupiter: "गु", Venus: "शु", Saturn: "श", Rahu: "रा", Ketu: "के" },
  en: { Sun: "Su", Moon: "Mo", Mars: "Ma", Mercury: "Me", Jupiter: "Ju", Venus: "Ve", Saturn: "Sa", Rahu: "Ra", Ketu: "Ke" },
};

export default function NorthChart({ lagnaSign, occupants, isRetro = () => false }) {
  const { lang, t } = useLang();
  const abbr = ABBR[lang];

  return (
    <svg viewBox="0 0 400 400" role="img" aria-label={t("उत्तर भारतीय कुंडली", "North Indian chart")}
         style={{ width: "100%", maxWidth: 460, display: "block", margin: "0 auto", filter: "drop-shadow(0 6px 14px rgba(61,47,143,.15))" }}>
      {Object.entries(HOUSES).map(([h, [points, [px, py], [sx, sy]]]) => {
        const house = Number(h);
        const planets = occupants[house] || [];
        const sign = ((lagnaSign - 1 + house - 1) % 12) + 1;
        const rows = [];
        for (let i = 0; i < planets.length; i += 2) rows.push(planets.slice(i, i + 2));
        const size = [1, 4, 7, 10].includes(house) ? 17 : 14;
        const top = py - ((rows.length - 1) * (size + 3)) / 2;
        return (
          <g key={house}>
            <polygon points={points.join(" ")} style={{ fill: house === 1 ? "var(--chart-lagna)" : "var(--chart-fill)", stroke: "var(--chart-line)" }} strokeWidth="2" strokeLinejoin="round" />
            <text x={sx} y={sy} textAnchor="middle" dominantBaseline="middle" fontSize="12" style={{ fill: "var(--chart-sign)" }} fontWeight="700">{sign}</text>
            {rows.map((row, i) => (
              <text key={i} x={px} y={top + i * (size + 3)} textAnchor="middle" dominantBaseline="middle" fontSize={size} fontWeight="700" style={{ fill: "var(--chart-text)" }}>
                {row.map((p) => abbr[p] + (isRetro(p) ? (lang === "hi" ? "(व)" : "(R)") : "")).join(" ")}
              </text>
            ))}
          </g>
        );
      })}
      <title>{t("उत्तर भारतीय कुंडली", "North Indian chart")}</title>
    </svg>
  );
}
