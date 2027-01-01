import test from "node:test";
import assert from "node:assert/strict";
import { NEED, scenario } from "../tools/v6_scenario.mjs";
const x = { circuits: 10, kw: 100, sun_hours: 5, loss: 0.1, losses_per_circuit_year: 0.1, days_found_now: 30, days_found_with: 10, share_fixable: 0.5, extra_visits: 2, visits_avoided: 1, hours_per_visit: 2, wage: 50, visit_cost: 100, price: 0.1, share_due_to_tool: 0.5 };
test("scenario: hand-checked arithmetic, and theory stays apart from attribution", () => { const r = scenario(x); assert.equal(r.theoretical_loss_kwh, 1500); assert.equal(r.recoverable_if_found_sooner_kwh, 500); assert.equal(r.attributable_kwh, 250); assert.equal(r.net_value, 25 - 100 - 100); assert.equal(scenario({ ...x, share_due_to_tool: 0 }).attributable_kwh, 0); });
test("scenario: finding losses later than today costs energy", () => assert.ok(scenario({ ...x, days_found_with: 40 }).attributable_kwh < 0));
test("scenario: nothing is assumed for you", () => { for (const k of NEED) assert.throws(() => scenario({ ...x, [k]: undefined }), new RegExp(k)); assert.throws(() => scenario({ ...x, loss: 1.2 }), /loss/); assert.throws(() => scenario({ ...x, wage: NaN }), /wage/); });
