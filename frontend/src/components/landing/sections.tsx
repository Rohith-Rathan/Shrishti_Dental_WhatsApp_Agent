import {
  Baby,
  Clock,
  HeartPulse,
  MapPin,
  MessageCircleMore,
  Phone,
  ShieldPlus,
  Smile,
  Sparkles,
  Stethoscope,
} from 'lucide-react';
import type { ClinicProfile } from '../../api/types';
import { formatClockTime, todayInClinicTz } from '../../lib/time';
import { Badge, Button } from '../ui';
import { ToothIcon } from '../ui/icons';
import styles from './Landing.module.css';

export const CLINIC_NAME = 'Srishti Dental Clinic';

function locality(address: string): string {
  const parts = address.split(',').map((p) => p.trim());
  const madhapur = parts.find((p) => /madhapur/i.test(p));
  return madhapur ? `${madhapur}, Hyderabad` : 'Hyderabad';
}

export function SiteHeader({ onChat }: { onChat: () => void }) {
  return (
    <header className={styles.siteHeader}>
      <div className={styles.container}>
        <a className={styles.brand} href="#top" aria-label={`${CLINIC_NAME} home`}>
          <span className={styles.brandMark} aria-hidden="true">
            <ToothIcon size={22} />
          </span>
          <span className={styles.brandText}>
            Srishti <span>Dental</span>
          </span>
        </a>
        <nav className={styles.nav} aria-label="Primary">
          <a href="#services">Services</a>
          <a href="#doctor">Doctor</a>
          <a href="#visit">Visit us</a>
        </nav>
        <Button variant="whatsapp" size="small" onClick={onChat} className={styles.headerCta}>
          <MessageCircleMore size={16} aria-hidden="true" />
          Chat with us
        </Button>
      </div>
    </header>
  );
}

export function Hero({ profile, onChat }: { profile: ClinicProfile; onChat: () => void }) {
  const [headline, ...rest] = profile.taglines;
  return (
    <section className={styles.hero} id="top">
      <div className={[styles.container, styles.heroGrid].join(' ')}>
        <div className={styles.heroCopy}>
          <p className={styles.eyebrow}>
            <MapPin size={14} aria-hidden="true" />
            {locality(profile.address)}
            {profile.founded ? ` · Since ${profile.founded}` : ''}
          </p>
          <h1 className={styles.heroTitle}>{headline ?? CLINIC_NAME}</h1>
          {rest.length > 0 ? <p className={styles.heroLead}>{rest.join(' · ')}</p> : null}
          <p className={styles.heroSub}>
            Have a question about treatments, timings or booking a visit? Chat with our WhatsApp
            assistant and get an answer right away.
          </p>
          <div className={styles.heroActions}>
            <Button variant="whatsapp" onClick={onChat}>
              <MessageCircleMore size={18} aria-hidden="true" />
              Chat with us on WhatsApp
            </Button>
            <a className={styles.linkButton} href="#services">
              Explore services
            </a>
          </div>
          {profile.website_highlights.length > 0 ? (
            <ul className={styles.highlights} aria-label="Highlights stated on the clinic website">
              {profile.website_highlights.map((h) => {
                const [figure, ...words] = h.split(' ');
                return (
                  <li key={h}>
                    <strong>{figure}</strong>
                    <span>{words.join(' ')}</span>
                  </li>
                );
              })}
              <li className={styles.highlightNote}>As stated on the clinic website</li>
            </ul>
          ) : null}
        </div>
        <div className={styles.heroArt} aria-hidden="true">
          <div className={styles.phone}>
            <div className={styles.phoneHeader}>
              <span className={styles.phoneAvatar}>
                <ToothIcon size={16} />
              </span>
              <span>
                <strong>{CLINIC_NAME}</strong>
                <small>online</small>
              </span>
            </div>
            <div className={styles.phoneBody}>
              <span className={[styles.mini, styles.miniOut].join(' ')}>
                Hi! When are you open on Sunday?
              </span>
              <span className={[styles.mini, styles.miniIn].join(' ')}>
                {(() => {
                  const sunday = profile.hours.find((h) => h.day === 'Sunday');
                  return sunday && !sunday.closed && sunday.open && sunday.close
                    ? `On Sundays we're open ${formatClockTime(sunday.open)} – ${formatClockTime(sunday.close)} (IST).`
                    : 'Happy to help with our timings!';
                })()}
              </span>
              <span className={[styles.mini, styles.miniOut].join(' ')}>Great, thank you 🙂</span>
            </div>
            <span className={styles.phoneBadge}>Simulated demo</span>
          </div>
        </div>
      </div>
    </section>
  );
}

const CATEGORY_ICONS = [HeartPulse, Sparkles, Smile, ShieldPlus, Stethoscope, Baby];

export function ServicesGrid({ profile }: { profile: ClinicProfile }) {
  return (
    <section className={styles.section} id="services" aria-labelledby="services-title">
      <div className={styles.container}>
        <div className={styles.sectionHead}>
          <p className={styles.kicker}>What we do</p>
          <h2 id="services-title" className={styles.sectionTitle}>
            Complete dental care, one clinic
          </h2>
        </div>
        <div className={styles.servicesGrid}>
          {profile.service_categories.map((category, i) => {
            const Icon = CATEGORY_ICONS[i % CATEGORY_ICONS.length]!;
            return (
              <article key={category.name} className={styles.serviceCard}>
                <span className={styles.serviceIcon} aria-hidden="true">
                  <Icon size={20} />
                </span>
                <h3>{category.name}</h3>
                <ul>
                  {category.treatments.map((t) => (
                    <li key={t}>{t}</li>
                  ))}
                </ul>
              </article>
            );
          })}
        </div>
        <p className={styles.note}>Questions about a treatment? Ask our WhatsApp assistant.</p>
      </div>
    </section>
  );
}

export function DoctorCard({ profile }: { profile: ClinicProfile }) {
  if (!profile.doctor.name) return null;
  return (
    <article
      className={[styles.card, styles.doctorCard].join(' ')}
      id="doctor"
      aria-labelledby="doctor-name"
    >
      <span className={styles.doctorAvatar} aria-hidden="true">
        <Stethoscope size={26} />
      </span>
      <div>
        <p className={styles.kicker}>Your dentist</p>
        <h3 id="doctor-name">{profile.doctor.name}</h3>
        <p className={styles.muted}>{profile.doctor.role}</p>
      </div>
    </article>
  );
}

export function HoursTable({ profile, now }: { profile: ClinicProfile; now?: Date }) {
  const today = todayInClinicTz(now);
  return (
    <article className={styles.card} aria-labelledby="hours-title">
      <h3 id="hours-title" className={styles.cardTitle}>
        <Clock size={18} aria-hidden="true" /> Opening hours (IST)
      </h3>
      <table className={styles.hours}>
        <caption className="visually-hidden">Opening hours in India Standard Time</caption>
        <tbody>
          {profile.hours.map((h) => (
            <tr
              key={h.day}
              className={h.day === today ? styles.today : undefined}
              aria-current={h.day === today ? 'date' : undefined}
            >
              <th scope="row">
                {h.day}
                {h.day === today ? (
                  <Badge tone="neutral" className={styles.todayBadge}>
                    Today
                  </Badge>
                ) : null}
              </th>
              <td>
                {h.closed || !h.open || !h.close
                  ? 'Closed'
                  : `${formatClockTime(h.open)} – ${formatClockTime(h.close)}`}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </article>
  );
}

export function ContactCard({ profile, onChat }: { profile: ClinicProfile; onChat: () => void }) {
  return (
    <article className={styles.card} aria-labelledby="contact-title">
      <h3 id="contact-title" className={styles.cardTitle}>
        <MapPin size={18} aria-hidden="true" /> Find us
      </h3>
      <address className={styles.address}>{profile.address}</address>
      <ul className={styles.contactList}>
        {profile.phones.map((phone) => (
          <li key={phone}>
            <Phone size={15} aria-hidden="true" />
            <a href={`tel:${phone.replace(/\s+/g, '')}`}>{phone}</a>
          </li>
        ))}
        <li>
          <MessageCircleMore size={15} aria-hidden="true" />
          <span>WhatsApp {profile.whatsapp}</span>
        </li>
      </ul>
      {profile.booking_methods.length > 0 ? (
        <p className={styles.muted}>
          Book via{' '}
          {profile.booking_methods.length > 1
            ? `${profile.booking_methods.slice(0, -1).join(', ')} or ${profile.booking_methods.at(-1)}`
            : profile.booking_methods[0]}
          .
        </p>
      ) : null}
      <Button variant="whatsapp" onClick={onChat} className={styles.cardCta}>
        Ask on WhatsApp (simulated)
      </Button>
    </article>
  );
}

export function SiteFooter({ profile }: { profile?: ClinicProfile | null }) {
  return (
    <footer className={styles.footer}>
      <div className={styles.container}>
        <p>
          <strong>{CLINIC_NAME}</strong>
          {profile ? ` · ${locality(profile.address)}` : ''}
        </p>
        <p className={styles.disclaimer}>
          This website includes a <strong>simulated WhatsApp chat</strong> for demonstration. It is
          not an official WhatsApp service and is not affiliated with WhatsApp or Meta. Campaign
          offers shown in the demo are fictional and are not confirmed clinic offers.
        </p>
      </div>
    </footer>
  );
}
