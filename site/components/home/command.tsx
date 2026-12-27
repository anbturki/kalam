import { CopyButton } from "./copy-button";
import styles from "./home.module.css";

export function Command({ text }: { text: string }) {
  return (
    <div className={styles.command}>
      <code dir="ltr">{text}</code>
      <CopyButton text={text} className={styles.copy} />
    </div>
  );
}
