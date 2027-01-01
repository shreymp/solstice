// Scenario arithmetic for one site. Every input is YOUR assumption. There are no defaults, so nothing here can pass for a finding.
// usage: node tools/v6_scenario.mjs circuits=24 kw=37 sun_hours=5 loss=0.17 losses_per_circuit_year=0.2 days_found_now=60 days_found_with=20 share_fixable=0.8 extra_visits=4 visits_avoided=1 hours_per_visit=3 wage=45 visit_cost=150 price=0.05 share_due_to_tool=1
export const NEED = ["circuits", "kw", "sun_hours", "loss", "losses_per_circuit_year", "days_found_now", "days_found_with", "share_fixable", "extra_visits", "visits_avoided", "hours_per_visit", "wage", "visit_cost", "price", "share_due_to_tool"];
const SHARES = ["loss", "share_fixable", "share_due_to_tool"];
export function scenario(x) {
  const bad = NEED.filter((k) => typeof x[k] !== "number" || !Number.isFinite(x[k]) || x[k] < 0 || (SHARES.includes(k) && x[k] > 1));
  if (bad.length) throw new Error(`Give a number of 0 or more (shares at most 1) for: ${bad.join(", ")}`);
  const events = x.circuits * x.losses_per_circuit_year, perDay = x.kw * x.sun_hours * x.loss;
  const lostNow = events * perDay * x.days_found_now, found = events * perDay * x.share_fixable * (x.days_found_now - x.days_found_with), due = found * x.share_due_to_tool;
  const visits = x.extra_visits - x.visits_avoided, labor = visits * x.hours_per_visit * x.wage, travel = visits * x.visit_cost;
  return { losses_per_year: events, theoretical_loss_kwh: lostNow, recoverable_if_found_sooner_kwh: found, attributable_kwh: due, value_of_attributable: due * x.price, net_visits: visits, labor_cost: labor, travel_cost: travel, net_value: due * x.price - labor - travel, note: "Arithmetic on assumed inputs. Not a measurement, forecast or national figure. share_due_to_tool can only come from a controlled trial." };
}
if (process.argv[1]?.endsWith("v6_scenario.mjs")) {
  try { console.log(JSON.stringify(scenario(Object.fromEntries(process.argv.slice(2).map((a) => { const [k, v] = a.split("="); return [k, v === undefined || v === "" ? NaN : Number(v)]; }))), null, 1)); } catch (e) { console.error(e.message); process.exit(2); }
}
