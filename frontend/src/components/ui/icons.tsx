/** Custom SVG icons (original artwork; no WhatsApp/Meta assets — FR-003, FR-067). */
import type { SVGProps } from 'react';

type IconProps = SVGProps<SVGSVGElement> & { size?: number };

export function ToothIcon({ size = 24, ...rest }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true" {...rest}>
      <path
        d="M8.2 3.5c-2.6 0-4.4 2.1-4 4.9.3 2.3 1.4 3.6 1.9 5.9.4 2 .8 5.2 2.3 5.2 1.4 0 1.5-2.1 1.9-3.8.3-1.2.8-2 1.7-2s1.4.8 1.7 2c.4 1.7.5 3.8 1.9 3.8 1.5 0 1.9-3.2 2.3-5.2.5-2.3 1.6-3.6 1.9-5.9.4-2.8-1.4-4.9-4-4.9-1.6 0-2.4.8-3.8.8s-2.2-.8-3.8-.8z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
      />
    </svg>
  );
}

/** Message status ticks (DM §4 tick table). */
export function SingleTick({ size = 16, ...rest }: IconProps) {
  return (
    <svg
      width={size}
      height={size * 0.69}
      viewBox="0 0 16 11"
      fill="none"
      aria-hidden="true"
      {...rest}
    >
      <path
        d="M1.5 6.2 4.6 9.3 11.8 1.7"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function DoubleTick({ size = 16, ...rest }: IconProps) {
  return (
    <svg
      width={size}
      height={size * 0.69}
      viewBox="0 0 16 11"
      fill="none"
      aria-hidden="true"
      {...rest}
    >
      <path
        d="M0.8 6.2 3.9 9.3 11.1 1.7"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <path
        d="M7.4 8.6 8.2 9.3 15.2 1.7"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

export function ClockIcon({ size = 14, ...rest }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 16 16" fill="none" aria-hidden="true" {...rest}>
      <circle cx="8" cy="8" r="6.2" stroke="currentColor" strokeWidth="1.4" />
      <path d="M8 4.6V8l2.2 1.4" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
    </svg>
  );
}

/** Bubble tail drawn outside the bubble corner. */
export function TailIn(props: IconProps) {
  return (
    <svg viewBox="0 0 8 13" width="8" height="13" aria-hidden="true" {...props}>
      <path d="M1.533 3.568 8 12.193V1H2.812C1.042 1 .474 2.156 1.533 3.568z" fill="currentColor" />
    </svg>
  );
}

export function TailOut(props: IconProps) {
  return (
    <svg viewBox="0 0 8 13" width="8" height="13" aria-hidden="true" {...props}>
      <path
        d="M6.467 3.568 0 12.193V1h5.188C6.958 1 7.526 2.156 6.467 3.568z"
        fill="currentColor"
      />
    </svg>
  );
}
