import type { ButtonHTMLAttributes, CSSProperties, ReactNode } from 'react';
import styles from './ui.module.css';

type Variant = 'primary' | 'secondary' | 'ghost' | 'whatsapp';

export function Button({
  variant = 'primary',
  size,
  className,
  children,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; size?: 'small' }) {
  const classes = [styles.button, styles[variant], size ? styles.small : '', className ?? '']
    .filter(Boolean)
    .join(' ');
  return (
    <button type="button" className={classes} {...rest}>
      {children}
    </button>
  );
}

export function IconButton({
  label,
  className,
  children,
  ...rest
}: ButtonHTMLAttributes<HTMLButtonElement> & { label: string }) {
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      className={[styles.iconButton, className ?? ''].join(' ')}
      {...rest}
    >
      {children}
    </button>
  );
}

export function Badge({
  tone = 'demo',
  children,
  className,
}: {
  tone?: 'demo' | 'neutral';
  children: ReactNode;
  className?: string;
}) {
  return (
    <span className={[styles.badge, styles[tone], className ?? ''].join(' ')}>{children}</span>
  );
}

export function Skeleton({
  width,
  height = 14,
  style,
}: {
  width?: number | string;
  height?: number;
  style?: CSSProperties;
}) {
  return (
    <span
      aria-hidden="true"
      className={styles.skeleton}
      style={{ width: width ?? '100%', height, ...style }}
    />
  );
}

export function Spinner({ label }: { label?: string }) {
  return (
    <span role={label ? 'status' : undefined} aria-label={label} className={styles.spinner}>
      {label ? <VisuallyHidden>{label}</VisuallyHidden> : null}
    </span>
  );
}

export function VisuallyHidden({ children }: { children: ReactNode }) {
  return <span className="visually-hidden">{children}</span>;
}
