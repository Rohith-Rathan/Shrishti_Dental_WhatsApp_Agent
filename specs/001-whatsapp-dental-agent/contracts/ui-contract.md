# UI Contract: Landing Page, Chat Simulator and Campaign Panel

**Feature**: `001-whatsapp-dental-agent` | **Date**: 2026-11-29

This contract defines the visual system, layout rules, component responsibilities and
interaction states that the frontend must follow (Constitution IX; spec FR-001 to FR-015 and
FR-042 to FR-045).

---

## 1. Design direction

- **Landing page**: a calm, premium dental-clinic look. It uses lots of white space, a deep teal
  brand colour with a warm off-white background, rounded cards, and soft shadows. Typography is
  confident and modern.
- **Chat simulator**: follows WhatsApp closely. It uses WhatsApp's colour roles, bubble
  geometry, density and iconography conventions, rebuilt with our own CSS and SVG. It must not
  include WhatsApp or Meta logos, the official wallpaper art, or proprietary fonts.
- **Simulation controls**: look like developer or demo tooling, clearly not part of WhatsApp.
  They use neutral slate surfaces, a dashed outline, and an amber "DEMO" badge.

These three visual layers must never be confused with one another.

## 2. Design tokens (`src/styles/tokens.css`)

### Brand and landing tokens

| Token | Value | Use |
|---|---|---|
| `--brand-700` | `#0B5D63` | Primary buttons, headings accent |
| `--brand-600` | `#0E7C86` | Links, icons |
| `--brand-100` | `#E3F4F4` | Tinted sections |
| `--accent-500` | `#F2A541` | Highlights (sparingly) |
| `--ink-900` | `#0F1F24` | Body text |
| `--ink-600` | `#4A5A60` | Secondary text |
| `--surface-0` | `#FFFFFF` | Cards |
| `--surface-50` | `#F7F5F0` | Page background (warm) |
| `--border-200` | `#E4E2DC` | Card borders |

### WhatsApp-style chat tokens (light theme)

| Token | Value | Use |
|---|---|---|
| `--wa-header-bg` | `#008069` | Mobile header (on desktop, `#F0F2F5` with dark text) |
| `--wa-header-fg` | `#FFFFFF` | Header text on mobile |
| `--wa-chat-bg` | `#EFEAE2` | Wallpaper base colour |
| `--wa-doodle` | `rgba(0,0,0,.06)` | Original dental-doodle SVG pattern overlay |
| `--wa-bubble-in` | `#FFFFFF` | Incoming bubble |
| `--wa-bubble-out` | `#D9FDD3` | Outgoing bubble |
| `--wa-text` | `#111B21` | Bubble text |
| `--wa-meta` | `#54656F` | Timestamps. Real WhatsApp uses `#667781`, but that is about 4.0:1 on the outgoing bubble and fails WCAG AA. `#54656F` is 5.5:1 on `#D9FDD3` and 6.1:1 on white |
| `--wa-tick-read` | `#53BDEB` | Read ticks |
| `--wa-green` | `#00A884` | Send-button and floating-button backgrounds (icon-only, 3:1 non-text contrast) |
| `--wa-green-text` | `#008069` | Quick-reply button labels and links on white (about 4.9:1, which passes AA for normal text; `#00A884` is only about 3.0:1) |
| `--wa-composer-bg` | `#F0F2F5` | Composer bar |
| `--wa-input-bg` | `#FFFFFF` | Text input |
| `--wa-date-chip` | `#FFFFFF` with 92% opacity, text `#54656F` | Date separators |
| `--wa-system-chip` | `#FFEECD`, text `#54656F` | "Messages are simulated" notice |

A dark theme is **out of scope** for this release (spec FR-042): the app always renders the
light theme, whatever `prefers-color-scheme` says. All colours are referenced only through
tokens, so a future dark theme can redefine them (for example chat background `#0B141A`, incoming
`#202C33`, outgoing `#005C4B`) without changing components.

### Simulation-panel tokens

| Token | Value |
|---|---|
| `--sim-bg` | `#F8FAFC` |
| `--sim-border` | `#CBD5E1` (dashed, 1px) |
| `--sim-ink` | `#1E293B` |
| `--sim-badge-bg` | `#FEF3C7` |
| `--sim-badge-fg` | `#92400E` |

### Scales

| Scale | Values |
|---|---|
| Spacing (4px base) | `--space-1: 4px`, `-2: 8px`, `-3: 12px`, `-4: 16px`, `-5: 20px`, `-6: 24px`, `-8: 32px`, `-10: 40px`, `-12: 48px`, `-16: 64px` |
| Radii | `--radius-bubble: 7.5px`, `--radius-sm: 6px`, `--radius-md: 12px`, `--radius-lg: 20px`, `--radius-pill: 999px` |
| Shadows | `--shadow-bubble: 0 1px 0.5px rgba(11,20,26,.13)`, `--shadow-card: 0 1px 2px rgba(15,31,36,.06), 0 8px 24px rgba(15,31,36,.06)`, `--shadow-fab: 0 6px 20px rgba(0,168,132,.35)` |
| Motion | `--ease-out: cubic-bezier(.2,.8,.2,1)`, `--dur-fast: 120ms`, `--dur-base: 200ms`, `--dur-slow: 300ms`. All animation is disabled under `prefers-reduced-motion: reduce` |

### Typography

| Context | Font stack and sizes |
|---|---|
| Chat | `"Segoe UI", "Helvetica Neue", Helvetica, "Lucida Grande", Arial, Ubuntu, Cantarell, "Fira Sans", sans-serif`. Bubble text 14.2px with 19px line height; meta 11px; header name 16px/500 |
| Landing | `"Plus Jakarta Sans"` (Google Fonts) for headings and body, falling back to the system UI font. Scale: 14 / 16 / 18 / 22 / 28 / 36 / 48px |

## 3. Routes and layouts

| Route | Layout |
|---|---|
| `/` | Landing page: header, hero, services, doctor, hours and contact sections, footer, and a floating chat button fixed to the bottom-right (56×56, `--wa-green`, `--shadow-fab`, safe-area aware). The hero has a "Chat with us on WhatsApp" button that also opens `/chat` |
| `/chat` | Simulator page (see below). Opening it plays a 250 ms fade and slide-up. A back arrow returns to `/` |
| `*` | Redirect to `/` |

### `/chat` at desktop widths (≥ 1024px)

```text
┌──────────────────────────────────────────────────────────────────────────┐
│ top strip (app bg #DADBD3 upper 127px band in WhatsApp-Web style)        │
│  ┌──────────────────────────────────────────────┐ ┌───────────────────┐  │
│  │ ChatHeader  (avatar · name · "online")  ⋮    │ │ SimulationPanel   │  │
│  ├──────────────────────────────────────────────┤ │ [DEMO] Campaigns  │  │
│  │ MessageList  (wallpaper)                     │ │ ▸ Free Check-up   │  │
│  │   date chip · bubbles · campaign msgs        │ │ ▸ Whitening Offer │  │
│  │                                              │ │ ▸ Braces/Aligners │  │
│  │                                              │ │ small note: demo  │  │
│  ├──────────────────────────────────────────────┤ │ New chat ⟲        │  │
│  │ Composer  ☺  [ Type a message        ]  ➤    │ └───────────────────┘  │
│  └──────────────────────────────────────────────┘                        │
└──────────────────────────────────────────────────────────────────────────┘
```

- The chat column is at most 860px wide and centred.
- The panel is a 272px column outside the chat frame, separated by a 24px gap.
- The panel never overlaps the chat, and the chat keeps at least 560px of width.

### `/chat` at tablet widths (768–1023px)

- The chat takes the full width minus a 56px collapsed panel rail on the right (an icon with a
  "Demo" label).
- Expanding the rail pushes the panel in as a 272px column. It never overlays messages.

### `/chat` at mobile widths (< 768px)

- The chat is full-screen: the header is 56px, the composer sticks to the bottom, and the page
  height uses `100dvh`.
- The header has a "View Campaigns" button (megaphone icon, hidden below 420px) that opens a bottom
  sheet:
  - maximum height 55% of the viewport;
  - a drag handle, a title and three campaign buttons;
  - a scrim covers only the chat area above the sheet.
- The sheet closes on: a campaign being sent, tapping the scrim, Escape, or a swipe down.
- The sheet cannot be open while the composer is focused: focusing the composer closes it.
  Message entry is never blocked.
- The keyboard is handled with the `visualViewport` resize event so the composer stays above it.

## 4. Components and responsibilities

| Component | Responsibility | Key states |
|---|---|---|
| `WhatsAppFab` | Floating button on `/`; navigates to `/chat`; tooltip "Chat on WhatsApp (simulated)" | hover lift, focus ring, pressed |
| `ChatScreen` | Composes the header, list, composer and panel; owns the layout breakpoints | |
| `ChatHeader` | Back arrow, clinic avatar (initials "SD" on a teal circle, or a clinic logo if supplied), "Srishti Dental Clinic", a status line ("online", or "typing…" while waiting), the "Simulated · Demo" pill, and the mobile Demo button | typing status |
| `MessageList` | Scroll container with `role="log"` and `aria-live="polite"`; groups messages by day with `DateSeparator`; auto-scrolls to the bottom on new messages unless the user has scrolled up, in which case a "↓ new messages" chip appears | empty, loading-history |
| `MessageBubble` | Incoming or outgoing bubble with a tail on the first bubble of a group, text with WhatsApp-style `*bold*`/`_italic_` and line breaks, timestamp and ticks in the bottom-right | pending / sent / delivered / read / failed (with retry) |
| `CampaignMessage` | Incoming bubble plus a small "Demo campaign" label and title row, the message text and timestamp, followed by `ReplyButtons` attached directly beneath with no gap | default; responded (selected button shows a ✓ and both are disabled); answered elsewhere (same as responded, after a 409 `ALREADY_RESPONDED` from another tab, spec FR-048); expired (both disabled with an "Expired" caption, spec FR-047) |
| `ReplyButtons` | Two full-width stacked buttons in bubble style (white, `--wa-green-text` labels, reply-arrow icon, 1px dividers), each at least 44px tall | hover, focus, pressed, loading (spinner on the tapped button), disabled, selected |
| `TypingIndicator` | Incoming bubble with three dots pulsing at 1.2 s; shown within 0.5 s of sending | — |
| `Composer` | Emoji icon (decorative), an auto-growing textarea (1–5 lines), and a send button that is a mic icon when empty and a send icon when there is text. Enter sends; Shift+Enter adds a new line; a counter appears near the 2000-character limit | empty (send disabled), typing, sending (input stays enabled, and up to 5 messages can be pending; at 5, send pauses with the hint "Please wait for a reply", spec FR-046), rate-limited (send disabled with a countdown, spec FR-049) |
| `SystemNotice` | Centred chip. The fixed notice texts are listed in §4a | info, warning, error |
| `SimulationPanel` / `CampaignSheet` | Lists campaigns from `GET /campaigns`; each trigger shows the title, a type label and a short validity line; plus a "New chat" button | loading skeleton (3 rows), error with retry, sending (spinner on that trigger, others disabled), sent (✓ flash for 1.2 s) |
| `LandingSections` | Hero, website highlights ("6000+ smiles transformed", "7400+ teeth saved", attributed to the clinic website), services grid (from `service_categories`), doctor card, hours table, and a contact card. The hours table is headed "Opening hours (IST)", highlights today's row in Asia/Kolkata time, and shows Monday as "Closed". All data comes from `GET /clinic`, with a skeleton while loading. Never shown: any experience figure, prices, insurance, parking, email or campaign offers (spec FR-054) | loading; error (spec FR-055): a minimal hero with only the clinic name, "Clinic details are temporarily unavailable" with Retry, and a working chat CTA |

### 4a. Fixed notice texts (`SystemNotice`)

| Notice | Type | Text | Spec |
|---|---|---|---|
| Intro (always the first row of a chat) | info | "You're chatting with Srishti Dental Clinic's automated assistant in a simulated WhatsApp demo. Campaign offers here are fictional. Please don't share sensitive personal or medical details. This conversation is stored in your browser." | FR-003, FR-057, FR-064 |
| Connecting | info | "Connecting to the clinic assistant…", shown if the health check has not answered within 3 s and removed when it answers | FR-051 |
| Context reset | warning | "Our assistant no longer has the earlier part of this chat. You can keep chatting, but please repeat any details I need." | FR-047 |
| Rate limited | warning | "You're sending messages too quickly. Please wait {n} seconds." (with a countdown) | FR-049 |
| Request failed | error | "Couldn't reach the clinic assistant." plus a Retry action | FR-009, FR-050 |
| Button tap failed | error | "Couldn't send your reply." plus Retry; the buttons are unlocked again | FR-008 |

## 5. Interaction rules

1. **Sending a message**:
   - The message appears instantly as an outgoing bubble with a clock icon. After the API
     accepts it, the icon becomes a single tick and then a double grey tick.
   - The typing indicator shows until the reply arrives.
   - The reply bubble fades in, and the patient's ticks turn blue.
2. **Triggering a campaign**:
   - The trigger shows a spinner.
   - The campaign bubble appears with its buttons and the list scrolls to it.
   - On mobile, the sheet closes.
   - No other UI changes.
3. **Tapping a reply button**:
   - The button shows a loading state and both buttons lock.
   - A patient bubble with the button label appears (kind `campaign_reply`).
   - The typing indicator shows, then the reply.
   - On failure, the buttons unlock and an inline error with retry appears.
4. **Errors**: shown inline as `SystemNotice` rows, never as `alert()` or modal dialogs. Failed
   patient messages show a red icon and a "Tap to retry" action.
5. **Persistence**: messages persist per session in `localStorage`, so a refresh restores the
   transcript. "New chat" asks for confirmation inline in the panel, then clears it.
6. **Animation**: limited to fades and translateY of at most 8px. Dots pulse in the typing
   indicator. No bouncing, confetti or parallax.

## 6. Accessibility requirements

- Every interactive control is reachable by keyboard and has a visible 2px focus ring in
  `--brand-600` (or `--wa-green` inside the chat).
- Touch targets are at least 44×44px. Text contrast meets WCAG 2.1 AA, including timestamps on
  the bubble background (`--wa-meta` `#54656F` on `#D9FDD3` is about 5.5:1).
- Icon-only buttons have `aria-label` attributes ("Send message", "View Campaigns",
  "Back to website").
- The bottom sheet uses `role="dialog"` with `aria-modal="true"` and traps focus while open. On
  close, focus returns to the View Campaigns button.
- New clinic replies, campaign messages and system notices are announced through the polite
  `aria-live` log without moving focus. Campaign messages are announced as "Demo campaign from
  Srishti Dental Clinic: {title}. {text}. Reply options: I'm Interested, Not Interested". The
  typing indicator has `aria-label="Srishti Dental Clinic is typing"`.
- Reply buttons expose state through `aria-pressed` (on the selected button) and `disabled` (on
  both). After a tap, a visually hidden live message "You replied: {label}" is announced. Expired
  buttons have `aria-describedby` pointing at their "Expired" caption.
- Timestamps carry a full accessible label (for example "Sent 9:16 AM, read"), so the tick
  status is not conveyed by colour alone.
- Layout is checked at 360, 390, 768, 1280 and 1920px widths with no horizontal scroll, and
  `@axe-core/playwright` must report no critical or serious violations.
