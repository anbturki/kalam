import Link from "next/link";
import { Command } from "@/components/home/command";
import styles from "@/components/home/home.module.css";
import { Sheet } from "@/components/home/sheet";
import { basePath, installCommand, repositoryUrl } from "@/lib/shared";

const FEATURES = [
  {
    name: "Search by meaning",
    text: "Ask in Arabic, Egyptian or English. Each result is a passage with its time, and similar passages are one click away.",
  },
  {
    name: "Bring in what you have",
    text: "YouTube videos, playlists and channels, your own caption files, or recordings that Whisper writes down for you.",
  },
  {
    name: "Write the way you speak",
    text: "Translate English into spoken Egyptian. The model checks words against your own recordings when it is unsure.",
  },
  {
    name: "Run steps as a workflow",
    text: "Chain prompts, word checks and spelling rules in a visual editor, then compare what each step changed.",
  },
  {
    name: "Plan and record",
    text: "Keep a series with its playlists and episodes, and read the script from the built-in teleprompter.",
  },
  {
    name: "Connect your assistant",
    text: "The included MCP server gives Claude and other clients search, word counts and your series plans.",
  },
];

const NEEDS = [
  { name: "Docker", text: "With Compose 2.24 or newer. It runs the web app, the API, the MCP server and Postgres." },
  { name: "uv", text: "It fetches Kalam and the right Python. Nothing else is installed on your computer." },
  {
    name: "A Cloudflare account",
    text: "Every model runs on Workers AI, with a free daily allowance and then paid use on your own account.",
  },
];

const LIMITS = [
  {
    name: "Text leaves your computer",
    text: "Transcripts stay in your database, but the text to embed or translate, and the audio to transcribe, go to Cloudflare.",
  },
  {
    name: "One shared password at most",
    text: "There are no user accounts. For more than one person, put it behind a proxy that signs people in.",
  },
  {
    name: "Arabic questions, English talks",
    text: "The default search also matches words, which favours Arabic passages for Arabic questions. Vector mode crosses over better.",
  },
  {
    name: "YouTube can refuse",
    text: "Downloads depend on yt-dlp. YouTube sometimes asks for a bot check, and then the job fails and can be retried.",
  },
];

type Fact = { name: string; text: string };

function Facts({ items, layout = "" }: { items: Fact[]; layout?: string }) {
  return (
    <dl className={`${styles.facts} ${layout}`}>
      {items.map((item) => (
        <div key={item.name}>
          <dt>{item.name}</dt>
          <dd>{item.text}</dd>
        </div>
      ))}
    </dl>
  );
}

export default function HomePage() {
  return (
    <main className={styles.page}>
      <header className={styles.titles}>
        <h1>Find the moment someone said it.</h1>
        <p lang="ar" dir="rtl">
          لاقي اللحظة اللي اتقال فيها الكلام.
        </p>
      </header>
      <div className={styles.lead}>
        <p>
          Kalam searches your own talks, videos and voice notes by meaning. Ask in Arabic or English and get the line
          and its time. It is open source, and you run it yourself.
        </p>
        <Command text={installCommand} />
      </div>
      <Sheet />

      <section className={styles.section}>
        <h2>One command asks, checks and starts it</h2>
        <p>
          Setup explains each question, tries your credentials against the real service before saving them, and writes
          everything to <code>~/.kalam</code>. Run it again to change an answer.
        </p>
        <div className={styles.split}>
          <pre className={styles.terminal} tabIndex={0}>
            <b>Cloudflare Workers AI</b>
            {"\n"}? Account id <i>...</i>
            {"\n"}? API token <i>****************</i>
            {"\n"}  ok  Workers AI works: bge-m3 answered with 1024 numbers{"\n\n"}
            <b>Where your library lives</b>
            {"\n"}? Database <i>Start one for me in Docker, on this computer</i>
            {"\n\n"}
            <b>Who can reach it</b>
            {"\n"}? Open it from <i>This computer only</i>
            {"\n\n"}
            <b>Samples</b>
            {"\n"}? Load the samples? <i>Yes</i>
            {"\n\n"}Kalam is running.{"\n"}  Web app     http://localhost:3550
          </pre>
          <Facts items={NEEDS} />
        </div>
      </section>

      <section className={styles.section}>
        <h2>The web app, with the sample talks</h2>
        <figure className={styles.shot}>
          <picture>
            <source media="(width < 40rem)" srcSet={`${basePath}/screens/search-narrow.png`} width={375} height={812} />
            <img
              src={`${basePath}/screens/search.png`}
              width={1440}
              height={900}
              alt="Kalam's search page. An English question about starting a big task returns timed passages from an Arabic talk."
            />
          </picture>
          <figcaption>An English question, answered from a talk in Egyptian Arabic. The talks are invented.</figcaption>
        </figure>
      </section>

      <section className={styles.section}>
        <h2>What it does</h2>
        <Facts items={FEATURES} layout={styles.thirds} />
      </section>

      <section className={styles.section}>
        <h2>Know this before you rely on it</h2>
        <Facts items={LIMITS} layout={styles.halves} />
      </section>

      <section className={styles.section}>
        <h2>Read it, change it, send it back</h2>
        <p>
          Kalam is a Python API and command line with a Next.js web app, under the MIT licence.{" "}
          <Link href="/docs/development">Set up a clone</Link>, or{" "}
          <a href={`${repositoryUrl}/issues`}>open an issue</a> before a large change.
        </p>
      </section>

      <footer className={styles.footer}>
        <Link href="/docs">Docs</Link>
        <Link href="/docs/security">Security</Link>
        <a href={repositoryUrl}>GitHub</a>
        <a href={`${repositoryUrl}/blob/main/LICENSE`}>MIT licence</a>
      </footer>
    </main>
  );
}
