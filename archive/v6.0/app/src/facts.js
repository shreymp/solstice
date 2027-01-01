import { h } from "./dom.js";
export const ROLE = {
  md_canopy: "Tuning and confirmation. The retest policy was developed on 2017 and 2018 and confirmed once on 2015 and 2016.",
  md_ground: "Training, tuning and future-date tests.",
  ca_2107: "Training, tuning and future-date tests.",
  ga_9069: "Independent test only. Nothing was trained or tuned on it.",
};
export const TYPE = { md_canopy: "Carport, fixed panels, 7 circuits measured on the DC side", ca_2107: "Ground mount, fixed panels, 24 inverters measured on the AC side", ga_9069: "Ground mount, fixed panels, 40 inverters measured on the AC side" };
const CHANNELS = { md_canopy: "Power per circuit, light on two tilted planes, direct beam, temperature, wind", ca_2107: "Power, voltage and current per inverter. No light sensor in the release we could use", ga_9069: "Power per inverter. No usable light split" };
export function siteFacts(c) {
  const rows = [["Site", `${c.siteInfo.name}, ${c.siteInfo.place}`], ["Type", c.type ?? TYPE[c.site]], ["This circuit", c.circuitName ?? `${c.site.startsWith("md") ? "Circuit" : "Inverter"} ${c.circuit}, compared with ${c.peers.join(", ")}`],
    ["Clock", c.tzText ?? (c.tz === "Etc/GMT+5" ? "Local standard time, UTC−5 all year" : c.tz.replace("_", " "))], ["Cadence", c.step === 60 ? "One reading a minute here, five-minute averages for the retest" : `One reading every ${c.step / 60} minutes`],
    ["Measured", c.channels ?? CHANNELS[c.site]], ["Used for", ROLE[c.site] ?? "Your file. It stays in this browser tab."]];
  return h("dl", { class: "facts" }, rows.filter((r) => r[1]).map(([a, b]) => h("div", {}, h("dt", {}, a), h("dd", {}, b))));
}
