import { registerTheme } from "../themes.js";
import bar from "./bar/world.js";
import zoo from "./zoo/world.js";
import critters from "./critters/world.js";
import hotel from "./hotel/world.js";
import lab from "./lab/world.js";

for (const t of [bar, zoo, lab, critters, hotel]) registerTheme(t);
