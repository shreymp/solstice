// Routes under #/v6: the scan, the retest, the visibility map, your own file and the results.
import { cases, has } from "./data.js";
import { filePage } from "./file.js";
import { map } from "./map.js";
import { results } from "./results.js";
import { retest } from "./retest.js";
import { scan } from "./scan.js";
export const v6 = async (a, b) => {
  if (a === "map") return map(); if (a === "file") return filePage(); if (a === "results") return results();
  const known = b === "yours" ? has("yours") : (await cases()).some((c) => c.key === b), key = known ? b : "a"; return a === "retest" && known ? retest(key) : scan(key);
};
