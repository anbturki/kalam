import { Readex_Pro } from "next/font/google";

// One family drawn for both scripts, so Arabic and English speak in the same voice.
const readex = Readex_Pro({
  subsets: ["latin", "arabic"],
  variable: "--font-readex",
});

export const fontVariables = readex.variable;
