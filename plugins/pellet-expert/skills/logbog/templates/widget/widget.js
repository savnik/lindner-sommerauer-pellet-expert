// Pellet store widget. All figures come from data.json, written by scripts/widget.py.
const P = (light, dark) => ({ light, dark });
const FULL = { maxWidth: "infinity", maxHeight: "infinity" };
const LEFT = { maxWidth: "infinity", frameAlign: "leading" };
const GROUND = P("#F4F6F3", "#141A17"), INK = P("#1D2A24", "#EEF2EE"), GRAY = P("#1D2A24B8", "#EEF2EEB8");
const PELLET = P("#B8692E", "#E09A5B"), TRACK = P("#1D2A2426", "#EEF2EE2E"), LATE = P("#B3261E", "#FF9A8C");

const DAY = 86400000;
const dayAt = (year, month, day) => Date.UTC(year, month - 1, day) / DAY;
const FORMATS = new Map(), formatOf = (locale, options) => { const key = locale + JSON.stringify(options); if (!FORMATS.has(key)) FORMATS.set(key, new Intl.DateTimeFormat(locale, options)); return FORMATS.get(key); };
const dayOf = (when, zone) => {
  if (typeof when === "string" && /^\d{4}-\d{2}-\d{2}([T ][\d:.]+)?$/.test(when)) return dayAt(+when.slice(0, 4), +when.slice(5, 7), +when.slice(8, 10));
  if (typeof when === "number" && Math.abs(when) < 1e7) return when;
  const date = new Date(typeof when === "number" && when >= 1e9 && when < 4e9 ? when * 1000 : when ?? NaN), p = {};
  if (isNaN(date)) return NaN;
  for (const { type, value } of formatOf("en-US", { timeZone: zone, year: "numeric", month: "numeric", day: "numeric" }).formatToParts(date)) p[type] = +value;
  return dayAt(p.year, p.month, p.day);
};
const partsOf = day => { const d = new Date(day * DAY); return { year: d.getUTCFullYear(), month: d.getUTCMonth() + 1, n: d.getUTCDate(), weekday: d.getUTCDay() }; };
const midnights = (now, n = 3) => Array.from({ length: n }, (_, i) => { const d = new Date(now); return { at: new Date(d.getFullYear(), d.getMonth(), d.getDate() + i + 1).getTime() + 1000, state: {} }; });

const MONTHS = ["jan.", "feb.", "mar.", "apr.", "maj", "jun.", "jul.", "aug.", "sep.", "okt.", "nov.", "dec."];
const say = day => { const p = partsOf(day); return p.n + ". " + MONTHS[p.month - 1]; };
const days = n => n + (n === 1 ? " dag" : " dage");
const t = (s, font, weight, o = {}) => Text(String(s), { font, weight, color: INK, lineLimit: 1, ...o });
const second = (s, font = 15, o = {}) => t(s, font, "regular", { color: GRAY, ...o });

// The store at a moment, on the straight lines between the points of the forecast.
function levelAt(points, ms) {
  const at = p => new Date(p[0]).getTime();
  if (!points.length) return null;
  if (ms <= at(points[0])) return points[0][1];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i];
    if (ms <= at(b)) return a[1] + (b[1] - a[1]) * (ms - at(a)) / (at(b) - at(a));
  }
  return points[points.length - 1][1];
}

// What every family shows, worked out for ctx.now.
function read(ctx) {
  const d = ctx.state.d, today = dayOf(ctx.now, ctx.timeZone), num = v => typeof v === "number" && isFinite(v);
  if (!d) return { empty: true, sacks: null, share: 0, mark: 0.2, title: "Pillelager", hero: "Ingen tal", stock: "Venter på logbogen", rows: [], daily: [] };
  const points = (Array.isArray(d.level) ? d.level : []).filter(p => Array.isArray(p) && num(p[1]) && !isNaN(new Date(p[0]).getTime()));
  const sacks = levelAt(points, ctx.now), full = num(d.full) && d.full > 0 ? d.full : 1, refillAt = num(d.refillAt) ? d.refillAt : 0;
  const refill = dayOf(d.refill, ctx.timeZone), left = refill - today, known = !isNaN(refill), low = known && left <= 0;
  const empty = dayOf(d.empty, ctx.timeZone), old = today - dayOf(d.at, ctx.timeZone) > 14;
  const rows = (Array.isArray(d.tasks) ? d.tasks : []).filter(x => x && !isNaN(dayOf(x.due, ctx.timeZone))).map(x => {
    const n = dayOf(x.due, ctx.timeZone) - today;
    return { name: String(x.name), value: n < 0 ? days(-n) + " over" : n === 0 ? "I dag" : say(today + n), late: n < 0 };
  });
  const late = rows.filter(r => r.late).length, ash = d.ash ?? {};
  const ashText = num(ash.hours) && num(ash.left) ? Math.round(ash.hours) + " af " + Math.round(ash.hours + ash.left) + " timer" : "";
  if (ashText) rows.splice(late, 0, { name: "Askeskuffe", value: ashText });
  const faultDay = dayOf(d.fault?.on, ctx.timeZone);
  if (d.fault?.code && !isNaN(faultDay)) rows.push({ name: "Seneste fejl " + d.fault.code, value: say(faultDay) });
  const daily = Array.from({ length: 14 }, (_, i) => new Date(new Date(ctx.now).setHours(24 * (i + 1), 0, 0, 0)).getTime())
    .filter(ms => points.length > 1 && ms <= new Date(points[points.length - 1][0]).getTime())
    .map(ms => ({ x: String(partsOf(dayOf(ms, ctx.timeZone)).n), y: Math.max(0, Math.round(levelAt(points, ms) * 10) / 10) }));
  const about = sacks === null ? null : Math.max(0, Math.round(sacks));
  return {
    sacks: about, full, share: sacks === null ? 0 : Math.min(1, Math.max(0, sacks / full)), mark: Math.min(1, refillAt / full), low, late, left, known,
    title: !known ? "Påfyldning" : left < 0 ? "Fyld pillelageret" : left === 0 ? "Påfyldning i dag" : left === 1 ? "Påfyldning i morgen" : "Påfyldning om " + left + " dage",
    hero: known ? (low ? "Fyld nu" : say(refill)) : "–",
    stock: about === null ? "Mangler en aflæsning" : old ? "Tal fra " + say(dayOf(d.at, ctx.timeZone)) : "Ca. " + about + (about === 1 ? " sæk" : " sække"),
    few: about === null ? "Mangler en aflæsning" : old ? "Tal fra " + say(dayOf(d.at, ctx.timeZone)) : about + (about === 1 ? " sæk" : " sække"), wrap: about === null || old,
    use: num(d.kgPerDay) ? Math.round(d.kgPerDay) + " kg om dagen" : "",
    out: isNaN(empty) ? "" : (d.emptyEarliest ? "Tomt tidligst " : "Tomt ca. ") + say(empty),
    ash: ashText, rows, daily, url: typeof d.dashboard === "string" && d.dashboard.startsWith("https://claude.ai/") ? d.dashboard : "",
  };
}

// The store: straight walls and a sloped floor down to the auger. The pellets fill it to `share`.
const SLOPE = 0.62, NECK = 0.34;
const wall = y => (y <= SLOPE ? 0 : NECK * (y - SLOPE) / (1 - SLOPE));
const body = y => [["M", wall(y), y], ["L", 1 - wall(y), y], ...(y < SLOPE ? [["L", 1, SLOPE]] : []), ["L", 1 - NECK, 1], ["L", NECK, 1], ...(y < SLOPE ? [["L", 0, SLOPE]] : []), ["Z"]];
function store(v, width, height) {
  const y = 1 - v.mark, x = wall(y);
  const drawing = ZStack({ width, height, label: v.sacks === null ? "Pillelager uden aflæsning" : v.low ? "Pillelageret skal fyldes" : "Pillelagerets niveau" },
    Path({ d: body(0), fill: TRACK, width, height }),
    v.share > 0.01 ? Path({ d: body(1 - v.share), fill: v.low ? LATE : PELLET, width, height, accentable: true }) : null,
    Path({ d: [["M", x, y], ["L", 1 - x, y]], stroke: INK, lineWidth: 2, dash: [5, 4], width, height }));
  return v.url ? Link(v.url, drawing) : drawing;   // opens the owner's dashboard
}

// Small and medium turn between the store and the service list.
const turn = (icon, label, o) => Button({ action: "turn" }, Icon(icon, { label, font: 17, width: 32, height: 32, frameAlign: "topTrailing", color: GRAY, ...o }));
const toService = v => v.rows.length ? (v.late ? turn("wrench", "Service, opgaver over tid", { style: "fill", color: LATE }) : turn("wrench", "Service")) : null;
const head = (v, title, button) => VStack({ align: "leading", spacing: button ? 0 : 2, ...LEFT },
  button ? HStack({ spacing: 4, height: 32, align: "top", ...LEFT }, second(title ?? v.title, 15, LEFT), button) : second(title ?? v.title, 15, LEFT),
  t(v.hero, 34, "bold", { color: v.low ? LATE : INK, contentTransition: "numericText", accentable: true, minScale: 0.7, ...LEFT }));
const lateLine = (v, font) => v.late ? t(v.late === 1 ? "1 opgave over tid" : v.late + " opgaver over tid", font, "semibold", { color: LATE }) : null;

const service = (v, height, trailing = 0) => List({ id: "service", spacing: 0 },
  Header({ height: 32, padding: { trailing } }, t("Service", 17, "semibold", { ...LEFT, minScale: 0.8 })),
  v.rows.map(r => HStack({ spacing: 8, height, maxWidth: "infinity" }, t(r.name, 15, "semibold", LEFT),
    t(r.value, 15, r.late ? "semibold" : "regular", { color: r.late ? LATE : GRAY, fixedSize: true }))));
// Small: one task at a time, its state under its name.
const serviceSmall = v => VStack({ align: "leading", spacing: 8, ...FULL },
  HStack({ spacing: 4, height: 32, align: "top", ...LEFT }, t("Service", 15, "semibold", LEFT), turn("arrow-left", "Tilbage til pillelageret")),
  List({ id: "service", spacing: 0 }, v.rows.map(r => VStack({ align: "leading", spacing: 4, height: 44, ...LEFT }, t(r.name, 13, "semibold", { ...LEFT, minScale: 0.85 }),
    t(r.value, 13, r.late ? "semibold" : "regular", { color: r.late ? LATE : GRAY })))));
const serviceOr = (v, height) => v.rows.length ? service(v, height)
  : VStack({ align: "leading", spacing: 6, ...FULL, frameAlign: "topLeading" }, t("Service", 17, "semibold"), second("Ingen opgaver i logbogen"));

const top = (v, w, h) => HStack({ spacing: 16, height: h, align: "top" }, store(v, w, h),
  VStack({ align: "leading", spacing: 6, ...LEFT }, head(v), second(v.stock), v.use ? second(v.use) : null, v.out ? second(v.out) : null));
const forecast = (v, height) => VStack({ align: "leading", spacing: 8, ...LEFT },
  t("Sække de næste dage", 17, "semibold"),
  v.daily.length > 1
    ? Chart({ type: "bar", data: v.daily, color: PELLET, goal: v.mark * v.full, barRadius: 3, barWidth: 0.6, yAxis: false, height, maxWidth: "infinity", label: "Pillelagerets forventede niveau dag for dag" })
    : second("Prognosen er udløbet", 15, { height, ...LEFT, frameAlign: "topLeading" }));

widget = {
  layout: 2,
  initialState: { d: null, service: {} },
  refreshMinutes: 60,
  load(ctx) {
    const d = storage.get("data", null);
    if (d && typeof d === "object") ctx.state.d = d;
  },
  actions: {
    turn(ctx) { ctx.state.service = { ...ctx.state.service, [ctx.family]: !ctx.state.service?.[ctx.family] }; },
  },
  leftOut: { large: ["turn"], extraLarge: ["turn"] },   // both views show there
  timeline(ctx) { return midnights(ctx.now); },
  relevantNow(ctx) { const v = read(ctx); return !!v.known && v.left <= 1; },
  render(ctx) {
    const v = read(ctx), f = ctx.family, root = { containerBackground: { linear: [GROUND, GROUND] }, tint: PELLET, color: INK, design: "rounded", lineGap: 3, padding: 4, ...FULL };
    const gap = Spacer({ minLength: 8 });
    let view;
    const flipped = ctx.state.service?.[f] && v.rows.length > 0;
    if (f === "small" && flipped) view = serviceSmall(v);
    else if (f === "medium" && flipped) view = ZStack({ align: "topTrailing", ...FULL }, service(v, 30, 40), turn("arrow-left", "Tilbage til pillelageret"));
    else if (f === "small") view = VStack({ align: "leading", spacing: 0, ...FULL }, head(v, v.empty || v.low ? "Pillelager" : "Påfyldning", toService(v)), Spacer({ minLength: 4 }),
      HStack({ spacing: 8, ...LEFT }, store(v, 40, 44), VStack({ align: "leading", spacing: 4, ...LEFT },
        v.known && !v.low && !v.wrap ? t(v.left === 1 ? "I morgen" : days(v.left), 13, "semibold") : null, second(v.few ?? v.stock, 13, { lineLimit: v.wrap || v.empty ? 3 : 1 }))));
    else if (f === "medium") view = HStack({ spacing: 18, ...FULL }, store(v, 78, 122), VStack({ align: "leading", spacing: 0, ...FULL, frameAlign: "topLeading" }, head(v, v.title.replace("Påfyldning om", "Fyldes om"), toService(v)), Spacer({ minLength: 4 }),
      VStack({ align: "leading", spacing: 8, ...LEFT }, second(v.wrap ? v.few : (v.few ?? v.stock) + (v.use ? " · " + v.use.replace(" om dagen", "/dag") : ""), 15), lateLine(v, 15) ?? (v.ash ? second("Aske " + v.ash, 15) : null))));
    else if (f === "large") view = VStack({ align: "leading", spacing: 14, ...FULL }, top(v, 104, 136), serviceOr(v, (ctx.height - 40 - 150 - 32) / 4));
    else if (f === "extraWide") view = HStack({ spacing: 32, ...FULL }, VStack({ align: "leading", spacing: 16, width: (ctx.width - 72) / 2, maxHeight: "infinity" }, top(v, 104, 136), forecast(v, 134)), serviceOr(v, 44));
    else view = VStack({ align: "leading", spacing: 16, ...FULL }, top(v, 104, 136), forecast(v, 130), serviceOr(v, (ctx.height - 40 - 136 - 32 - 159 - 32) / 4));
    return ZStack(root, view);
  },
  extraWide: ctx => widget.render(ctx),
  lockScreen: {
    circular: ctx => { const v = read(ctx); return Gauge({ value: v.share, min: 0, max: 1, valueLabel: v.sacks === null ? "–" : String(v.sacks), label: "Sække piller", style: "circularCapacity" }); },
    rectangular: ctx => { const v = read(ctx); return VStack({ align: "leading", spacing: 0, maxWidth: "infinity", frameAlign: "leading" },
      Text(v.empty ? "Pillelager" : v.low ? "Fyld piller nu" : "Fyld piller " + v.hero, { font: 15, weight: "semibold", lineLimit: 1, minScale: 0.8 }),
      Text(v.stock, { font: 15, lineLimit: 1, minScale: 0.8 }), Progress({ value: v.share, total: 1 })); },
    inline: ctx => { const v = read(ctx); return Text(v.empty ? "Pillelager: ingen tal" : v.low ? "Fyld piller nu" : "Fyld piller " + v.hero); },
  },
};
