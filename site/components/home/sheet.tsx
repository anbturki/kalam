"use client";
import { useState } from "react";
import styles from "./sheet.module.css";
import { MINUTES, QUESTIONS, RADIO, type Question, type Talk } from "./talks";

function clock(seconds: number): string {
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

function direction(language: Talk["language"]): "rtl" | "ltr" {
  return language === "ar" ? "rtl" : "ltr";
}

type TalkColumnProps = { talk: Talk; side: "start" | "end"; found: Question | null };

function TalkColumn({ talk, side, found }: TalkColumnProps) {
  return (
    <section className={styles.talk} data-side={side} data-answers={found !== null} aria-label={talk.title}>
      <h2 lang={talk.language} dir={direction(talk.language)}>
        {talk.title}
      </h2>
      <ol>
        {talk.lines.map((line) => {
          const isFound = found !== null && line.at >= found.from && line.at <= found.to;
          return (
            <li key={line.at} data-found={isFound}>
              <span className={styles.time}>{clock(line.at)}</span>
              <span className={styles.words} lang={talk.language} dir={direction(talk.language)}>
                {isFound ? <mark>{line.text}</mark> : line.text}
              </span>
            </li>
          );
        })}
      </ol>
    </section>
  );
}

export function Sheet() {
  const [asked, setAsked] = useState<Question>(QUESTIONS[0]);
  return (
    <div className={styles.sheet}>
      <div className={styles.questions} role="group" aria-label="Ask one of these questions">
        {QUESTIONS.map((question) => (
          <button
            key={question.text}
            type="button"
            lang={question.language}
            dir={direction(question.language)}
            aria-pressed={question === asked}
            onClick={() => setAsked(question)}
          >
            {question.text}
          </button>
        ))}
      </div>
      <div className={styles.talks}>
        <TalkColumn talk={RADIO} side="start" found={asked.talk === "radio" ? asked : null} />
        <TalkColumn talk={MINUTES} side="end" found={asked.talk === "minutes" ? asked : null} />
      </div>
      <p className={styles.note}>
        Two of the four sample talks that come with Kalam. The marked lines are what its search by meaning returned
        first for each question.
      </p>
    </div>
  );
}
