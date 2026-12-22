import { useEffect, useId, useRef, useState } from "react";
import { useTranslation } from "react-i18next";
import { BarChart3, ChevronUp, CircleCheck, Sparkles, X } from "lucide-react";
import cx from "classnames";
import type { TokenUsage } from "../../../api/types/chat";
import styles from "./ChatComposerChrome.module.less";

interface ChatComposerChromeProps {
  usage: TokenUsage | null;
  points: number | null;
}

function formatCount(value: number | undefined): string {
  const count = typeof value === "number" && Number.isFinite(value) ? value : 0;
  return count.toLocaleString();
}

export default function ChatComposerChrome({
  usage,
  points,
}: ChatComposerChromeProps) {
  const { t } = useTranslation();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const toggleRef = useRef<HTMLButtonElement>(null);
  const panelId = useId();
  const visible = Boolean(usage) || (points != null && points > 0);

  useEffect(() => {
    if (!open) return;
    const onPointer = (event: MouseEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    };
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        toggleRef.current?.focus();
      }
    };
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  useEffect(() => {
    if (!visible) setOpen(false);
  }, [visible]);

  if (!visible) return null;

  const input = usage?.input_tokens ?? 0;
  const reused = usage?.cache_read_tokens ?? 0;
  const generated = usage?.output_tokens ?? 0;
  const processed =
    typeof usage?.total_tokens === "number"
      ? usage.total_tokens
      : input + generated;
  const reusePercent = input > 0 ? Math.round((reused / input) * 100) : 0;

  return (
    <div className={styles.anchor} ref={rootRef}>
      <div
        id={panelId}
        role="dialog"
        aria-label={t("chatUsage.floatTitle")}
        aria-hidden={!open}
        className={cx(styles.panel, open && styles.panelOpen)}
      >
        <div className={styles.panelHead}>
          <div>
            <div className={styles.title}>{t("chatUsage.floatTitle")}</div>
            <div className={styles.subtitle}>
              {t("chatUsage.floatSubtitle")}
            </div>
          </div>
          <button
            type="button"
            className={styles.close}
            aria-label={t("chatUsage.closeStats")}
            onClick={() => {
              setOpen(false);
              toggleRef.current?.focus();
            }}
          >
            <X size={16} strokeWidth={1.8} />
          </button>
        </div>
        {usage ? (
          <div className={styles.grid}>
            <div className={styles.card}>
              <div className={styles.cardLabel}>{t("chatUsage.readIn")}</div>
              <div className={styles.cardValue}>{formatCount(input)}</div>
            </div>
            <div className={cx(styles.card, styles.cardReuse)}>
              <div className={styles.cardLabelRow}>
                <span className={styles.cardLabel}>
                  {t("chatUsage.reused")}
                </span>
                {reusePercent > 0 && (
                  <span className={styles.percent}>{reusePercent}%</span>
                )}
              </div>
              <div className={styles.cardValue}>{formatCount(reused)}</div>
            </div>
            <div className={styles.card}>
              <div className={styles.cardLabel}>{t("chatUsage.generated")}</div>
              <div className={styles.cardValue}>{formatCount(generated)}</div>
            </div>
            <div className={styles.card}>
              <div className={styles.cardLabel}>{t("chatUsage.processed")}</div>
              <div className={styles.cardValue}>{formatCount(processed)}</div>
            </div>
          </div>
        ) : null}
        {points != null && (
          <div className={styles.points}>
            <span className={styles.pointsLabel}>
              <Sparkles size={16} strokeWidth={1.6} />
              {t("chatUsage.pointsSpent")}
            </span>
            <span className={styles.pointsValue}>{formatCount(points)}</span>
          </div>
        )}
        {usage && reusePercent > 0 && (
          <div className={styles.hint}>
            <CircleCheck size={15} strokeWidth={1.6} />
            <p>{t("chatUsage.reuseHint", { percent: reusePercent })}</p>
          </div>
        )}
      </div>
      <button
        ref={toggleRef}
        type="button"
        className={styles.toggle}
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((current) => !current)}
      >
        <span className={styles.lightning} aria-hidden="true" />
        <BarChart3 size={16} strokeWidth={1.8} />
        <span>{t("chatUsage.floatToggle")}</span>
        <ChevronUp
          size={14}
          strokeWidth={1.8}
          className={cx(styles.chevron, open && styles.chevronOpen)}
        />
      </button>
    </div>
  );
}
