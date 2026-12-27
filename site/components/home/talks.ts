export type Line = { at: number; text: string };
export type Talk = { title: string; language: "ar" | "en"; lines: Line[] };
export type Question = { text: string; language: "ar" | "en"; talk: "radio" | "minutes"; from: number; to: number };

export const RADIO: Talk = {
  title: "Repairing my grandfather's radio",
  language: "en",
  lines: [
    { at: 1, text: "This radio sat on a shelf for thirty years without a sound." },
    { at: 7, text: "When I plugged it in, there was only a low hum." },
    { at: 13, text: "I wanted to open it right away, but old sets hold a charge." },
    { at: 20, text: "So the first rule is to unplug it and wait before you touch anything inside." },
    { at: 28, text: "I took a photo of every step, because I knew I would forget which wire went where." },
    { at: 37, text: "The hum came from one tired capacitor near the power supply." },
    { at: 43, text: "It cost less than a cup of coffee to replace." },
    { at: 49, text: "Then the speaker came back, but the voice was thin and far away." },
    { at: 56, text: "I cleaned the tuning dial with a soft brush, slowly, a little at a time." },
    { at: 64, text: "And suddenly there was a station, someone reading the evening news in Arabic." },
  ],
};

export const MINUTES: Talk = {
  title: "ابدأ بخمس دقايق",
  language: "ar",
  lines: [
    { at: 12, text: "مش كسل، المخ بيهرب من الحاجة اللي شكلها كبير ومش واضح." },
    { at: 18, text: "كل ما المهمة تبقى غامضة، كل ما تأجيلها يبقى أسهل." },
    { at: 23, text: "أول حل جربته هو قاعدة الخمس دقايق." },
    { at: 28, text: "بقول لنفسي هشتغل خمس دقايق بس، وبعدها أقدر أقوم." },
    { at: 33, text: "الغريب إن في أغلب الأيام مش بقوم، لأن أصعب جزء هو البداية." },
    { at: 39, text: "تاني حاجة، سيب التليفون في أوضة تانية." },
    { at: 54, text: "تالت حاجة، اكتب الخطوة الجاية بالظبط قبل ما تقفل الشغل." },
    { at: 64, text: "كده بكرة الصبح هتعرف تبدأ منين من غير تفكير." },
    { at: 70, text: "ولو ضاع منك يوم، متحاولش تعوضه في اليوم اللي بعده." },
    { at: 75, text: "ارجع للخمس دقايق وابدأ من جديد بهدوء." },
  ],
};

// What the search returned first for each question over the sample talks, with bge-m3 in vector mode.
export const QUESTIONS: Question[] = [
  { text: "How do I start a task that feels too big?", language: "en", talk: "minutes", from: 33, to: 39 },
  { text: "أعمل إيه قبل ما أفتح جهاز كهربا؟", language: "ar", talk: "radio", from: 13, to: 20 },
  { text: "Why do I put off unclear work?", language: "en", talk: "minutes", from: 12, to: 18 },
  { text: "ازاي أصلح راديو قديم", language: "ar", talk: "radio", from: 1, to: 7 },
];
