import { MessageCircleMore, RotateCcw } from 'lucide-react';
import { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { getClinic } from '../api/clinic';
import { warmUpService } from '../api/health';
import type { ClinicProfile } from '../api/types';
import {
  CLINIC_NAME,
  ContactCard,
  DoctorCard,
  Hero,
  HoursTable,
  ServicesGrid,
  SiteFooter,
  SiteHeader,
} from '../components/landing/sections';
import { WhatsAppFab } from '../components/landing/WhatsAppFab';
import { Button, Skeleton } from '../components/ui';
import styles from '../components/landing/Landing.module.css';

type Status = 'loading' | 'ready' | 'error';

export function LandingPage() {
  const navigate = useNavigate();
  const [profile, setProfile] = useState<ClinicProfile | null>(null);
  const [status, setStatus] = useState<Status>('loading');

  const load = useCallback(() => {
    getClinic()
      .then((p) => {
        setProfile(p);
        setStatus('ready');
      })
      .catch(() => setStatus('error'));
  }, []);

  useEffect(() => {
    document.title = `${CLINIC_NAME} · Madhapur, Hyderabad`;
    warmUpService().catch(() => undefined); // FR-051: start waking the backend immediately
    load();
  }, [load]);

  const openChat = () => navigate('/chat');

  return (
    <div className={styles.page}>
      <a className={styles.skip} href="#main">
        Skip to content
      </a>
      <SiteHeader onChat={openChat} />
      <main id="main">
        {status === 'ready' && profile ? (
          <>
            <Hero profile={profile} onChat={openChat} />
            <ServicesGrid profile={profile} />
            <section className={styles.section} id="visit" aria-labelledby="visit-title">
              <div className={styles.container}>
                <div className={styles.sectionHead}>
                  <p className={styles.kicker}>Plan your visit</p>
                  <h2 id="visit-title" className={styles.sectionTitle}>
                    We're here for your smile
                  </h2>
                </div>
                <div className={styles.visitGrid}>
                  <DoctorCard profile={profile} />
                  <HoursTable profile={profile} />
                  <ContactCard profile={profile} onChat={openChat} />
                </div>
              </div>
            </section>
          </>
        ) : status === 'loading' ? (
          <section className={styles.hero} aria-busy="true" aria-label="Loading clinic details">
            <div className={[styles.container, styles.heroGrid].join(' ')}>
              <div className={styles.heroCopy}>
                <Skeleton width={180} height={16} />
                <Skeleton height={48} style={{ marginTop: 16 }} />
                <Skeleton height={48} width="80%" style={{ marginTop: 8 }} />
                <Skeleton height={18} width="70%" style={{ marginTop: 20 }} />
              </div>
            </div>
          </section>
        ) : (
          // FR-055: only the clinic name, a retry and a working chat CTA.
          <section className={styles.hero} data-testid="landing-fallback">
            <div className={[styles.container, styles.fallback].join(' ')}>
              <h1 className={styles.heroTitle}>{CLINIC_NAME}</h1>
              <p className={styles.heroSub} role="alert">
                Clinic details are temporarily unavailable.
              </p>
              <div className={styles.heroActions}>
                <Button variant="whatsapp" onClick={openChat}>
                  <MessageCircleMore size={18} aria-hidden="true" />
                  Chat with us on WhatsApp
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => {
                    setStatus('loading');
                    load();
                  }}
                >
                  <RotateCcw size={16} aria-hidden="true" />
                  Retry
                </Button>
              </div>
            </div>
          </section>
        )}
      </main>
      <SiteFooter profile={profile} />
      <WhatsAppFab onClick={openChat} />
    </div>
  );
}
