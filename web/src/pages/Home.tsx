import { Link, useNavigate } from "@tanstack/react-router";
import { useEffect, useRef, useState } from "react";
import type { ApiClient } from "../api/client";
import { Brand } from "../components/Brand";
import { ThemeToggle } from "../components/ThemeToggle";
import { copy } from "../copy";
import { SAMPLE_BALANCE, SAMPLE_ROWS } from "./homeSample";

type HealthState = "checking" | "up" | "down";

function fetchHealth(apiClient: ApiClient): Promise<HealthState> {
  return apiClient
    .GET("/api/v1/health")
    .then(({ data }): HealthState => (data?.api === "up" && data.database === "connected" ? "up" : "down"))
    .catch((): HealthState => "down");
}

const g = copy.general;
const STEPS = [
  [g.step1Title, g.step1Text],
  [g.step2Title, g.step2Text],
  [g.step3Title, g.step3Text],
  [g.step4Title, g.step4Text],
] as const;
const REASONS = [
  [g.why1Title, g.why1Text],
  [g.why2Title, g.why2Text],
  [g.why3Title, g.why3Text],
  [g.why4Title, g.why4Text],
] as const;

function CheckIcon({ size = 18 }: { size?: number }) {
  return (
    <svg
      className="icon"
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2.2"
      strokeLinecap="square"
      strokeLinejoin="miter"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M4 12.5l5 5L20 6.5" />
    </svg>
  );
}

const SECTION_IDS = ["topo", "como", "pq", "piloto"] as const;

function prefersReducedMotion() {
  return typeof matchMedia === "function" && matchMedia("(prefers-reduced-motion: reduce)").matches;
}

/** Barra fixa: marca a seção atual e move o indicador conforme a rolagem. */
function useSectionSpy(navRef: React.RefObject<HTMLElement | null>, barRef: React.RefObject<HTMLElement | null>) {
  useEffect(() => {
    function update() {
      const bar = barRef.current;
      const nav = navRef.current;
      if (!bar || !nav) return;
      bar.classList.toggle("stuck", window.scrollY > 120);
      const line = bar.offsetHeight + 90;
      let current: string = SECTION_IDS[0];
      for (const id of SECTION_IDS) {
        const el = document.getElementById(id);
        if (el && el.getBoundingClientRect().top <= line) current = id;
      }
      if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 4) current = "piloto";
      let active: HTMLElement | null = null;
      for (const button of nav.querySelectorAll<HTMLElement>("[data-section]")) {
        const on = button.dataset.section === current;
        button.classList.toggle("on", on);
        if (on) {
          button.setAttribute("aria-current", "true");
          active = button;
        } else {
          button.removeAttribute("aria-current");
        }
      }
      const indicator = nav.querySelector<HTMLElement>(".site-nav-indicator");
      if (active && indicator) {
        indicator.style.width = `${active.offsetWidth - 24}px`;
        indicator.style.transform = `translateX(${active.offsetLeft + 12}px)`;
      }
    }
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    return () => {
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, [navRef, barRef]);
}

/** Rota dos quatro passos: o traço se desenha conforme a rolagem e acende cada passo. */
function useStepsRoute(
  routeRef: React.RefObject<HTMLDivElement | null>,
  listRef: React.RefObject<HTMLOListElement | null>,
) {
  useEffect(() => {
    const route = routeRef.current;
    const list = listRef.current;
    if (!route || !list) return;
    const cards = [...list.querySelectorAll<HTMLElement>("li")];
    const nodes = [...route.querySelectorAll<HTMLElement>(".route-node")];
    const front = route.querySelector<SVGPathElement>(".route-front");
    const back = route.querySelector<SVGPathElement>(".route-back");
    const finish = route.querySelector<HTMLElement>(".route-finish");
    if (!front || !back || !finish) return;
    let width = -1;
    let length = 0;

    function layout() {
      if (!route || !front || !back || !finish) return;
      const box = route.getBoundingClientRect();
      width = Math.round(box.width);
      const y = route.clientHeight / 2;
      const xs = cards.map((card) => card.getBoundingClientRect().left - box.left + 18);
      let d = `M${xs[0]},${y}`;
      for (let i = 1; i < xs.length; i++) {
        const a = xs[i - 1] ?? 0;
        const b = xs[i] ?? 0;
        const dy = (i % 2 ? -1 : 1) * 20;
        d += ` C${a + (b - a) * 0.32},${y + dy} ${b - (b - a) * 0.32},${y + dy} ${b},${y}`;
      }
      front.setAttribute("d", d);
      back.setAttribute("d", d);
      nodes.forEach((node, i) => {
        node.style.left = `${xs[i]}px`;
      });
      finish.style.left = `${(xs[xs.length - 1] ?? 0) + 30}px`;
      length = typeof front.getTotalLength === "function" ? front.getTotalLength() : 0;
      front.style.strokeDasharray = `${length}`;
    }

    function update() {
      if (!route || !front || !finish) return;
      if (Math.round(route.getBoundingClientRect().width) !== width) layout();
      const reduced = prefersReducedMotion();
      const vh = window.innerHeight;
      const top = route.getBoundingClientRect().top;
      const p = reduced ? 1 : Math.min(1, Math.max(0, (vh * 0.9 - top) / (vh * 0.55)));
      front.style.strokeDashoffset = `${length * (1 - p)}`;
      const last = nodes.length - 1;
      nodes.forEach((node, i) => {
        const t = i / last;
        const active = p > 0 && p >= t - 0.001;
        const done = i < last ? p >= t + 0.1 : p >= 0.999;
        node.classList.toggle("on", active);
        node.classList.toggle("done", done);
        cards[i]?.classList.toggle("in", active || reduced);
      });
      finish.classList.toggle("in", p >= 0.999);
    }

    layout();
    update();
    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update);
    void document.fonts?.ready.then(() => {
      width = -1;
      update();
    });
    return () => {
      window.removeEventListener("scroll", update);
      window.removeEventListener("resize", update);
    };
  }, [routeRef, listRef]);
}

function scrollTo(id: string) {
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  document.getElementById(id)?.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
}

export function Home({ apiClient }: { apiClient: ApiClient }) {
  const navigate = useNavigate();
  const barRef = useRef<HTMLElement>(null);
  const navRef = useRef<HTMLElement>(null);
  const routeRef = useRef<HTMLDivElement>(null);
  const listRef = useRef<HTMLOListElement>(null);
  useSectionSpy(navRef, barRef);
  useStepsRoute(routeRef, listRef);
  const goToSignIn = () => void navigate({ to: "/entrar" });
  const [health, setHealth] = useState<HealthState>("checking");

  useEffect(() => {
    let active = true;
    fetchHealth(apiClient).then((result) => {
      if (active) setHealth(result);
    });
    return () => {
      active = false;
    };
  }, [apiClient]);

  const text = { checking: g.healthChecking, up: g.healthUp, down: g.healthDown }[health];

  return (
    <div className="site">
      <header className="site-nav" ref={barRef}>
        <Brand variant="dark" height={32} />
        <nav aria-label={g.navLabel} ref={navRef}>
          {(
            [
              ["topo", g.navStart],
              ["como", g.navHow],
              ["pq", g.navWhy],
              ["piloto", g.navBegin],
            ] as const
          ).map(([id, label]) => (
            <button key={id} type="button" className="site-nav-link" data-section={id} onClick={() => scrollTo(id)}>
              {label}
            </button>
          ))}
          <i className="site-nav-indicator" aria-hidden="true" />
        </nav>
        <div className="site-nav-actions">
          <ThemeToggle />
          <Link className="button button-ghost-light" to="/entrar">
            {g.signIn}
          </Link>
        </div>
      </header>
      <main>
        <section className="hero" id="topo" aria-labelledby="hero-title">
          <div className="hero-copy">
            <h1 id="hero-title">
              {g.homeTitle} <span className="hero-highlight">{g.homeTitleHighlight}</span>
            </h1>
            <p className="hero-lead">{g.homeLead}</p>
            <button className="button button-on-navy" type="button" onClick={goToSignIn}>
              {g.homeCta}
            </button>
          </div>
          <div className="hero-visual">
            <figure className="sheet" aria-label={g.sheetLabel}>
              <div className="sheet-head">
                <b>{g.sheetTitle}</b>
              </div>
              {SAMPLE_ROWS.map((row, index) => (
                <div className="sheet-row" key={row.description} style={{ "--i": index } as React.CSSProperties}>
                  <span className="sheet-date">{row.date}</span>
                  <span className="sheet-desc">{row.description}</span>
                  <span className={row.value.startsWith("+") ? "sheet-value pos" : "sheet-value neg"}>{row.value}</span>
                  <span className="sheet-tag-cell">
                    <i className="sheet-skeleton" />
                    <span className={row.tag === "question" ? "sheet-tag question" : "sheet-tag"}>
                      <CheckIcon size={15} />
                      {row.tag === "question" ? g.sheetClientAnswered : g[row.tag]}
                    </span>
                  </span>
                </div>
              ))}
              <div className="sheet-foot">
                <span>
                  <span className="money pos">{SAMPLE_BALANCE.start}</span>{" "}
                  <span className="money neg">{SAMPLE_BALANCE.movements}</span> ={" "}
                  <span className="money pos">{SAMPLE_BALANCE.end}</span>
                </span>
                <span className="sheet-stamp">
                  <CheckIcon size={16} />
                  {g.sheetBalance}
                </span>
              </div>
            </figure>
            <div className="file-chip" aria-hidden="true">
              <div>
                <b>{g.sheetFile}</b>
                <br />
                <span>{g.sheetFileNote}</span>
              </div>
            </div>
          </div>
        </section>
        <div className="site-wrap">
          <section className="problem">
            <h2>
              {g.problemTitle} <em>{g.problemTitleHighlight}</em>
            </h2>
            <p>{g.problemText}</p>
          </section>
          <section className="site-section" id="como">
            <h2>{g.stepsTitle}</h2>
            <p className="site-sub">{g.stepsSub}</p>
            <div className="route" ref={routeRef} aria-hidden="true">
              <svg className="route-svg" aria-hidden="true" focusable="false">
                <path className="route-back" />
                <path className="route-front" />
              </svg>
              {STEPS.map(([title], index) => (
                <span className="route-node" key={title}>
                  <b>{index + 1}</b>
                  <CheckIcon size={18} />
                </span>
              ))}
              <span className="route-finish">
                <CheckIcon size={14} />
                {g.routeDone}
              </span>
            </div>
            <ol className="steps" ref={listRef}>
              {STEPS.map(([title, body], index) => (
                <li key={title}>
                  <span className="step-number">{`0${index + 1}`}</span>
                  <h3>{title}</h3>
                  <p>{body}</p>
                </li>
              ))}
            </ol>
          </section>
        </div>
        <section className="why-band" id="pq">
          <div className="site-wrap why">
            <div>
              <h2>{g.whyTitle}</h2>
              <p className="site-sub">{g.whySub}</p>
            </div>
            <ul className="why-list">
              {REASONS.map(([title, body]) => (
                <li key={title}>
                  <CheckIcon size={20} />
                  <div>
                    <b>{title}</b>
                    <span>{body}</span>
                  </div>
                </li>
              ))}
            </ul>
          </div>
        </section>
        <div className="site-wrap">
          <section className="pilot" id="piloto">
            <div>
              <h2>{g.pilotTitle}</h2>
              <p>{g.pilotText}</p>
            </div>
            <button className="button button-on-navy" type="button" onClick={goToSignIn}>
              {g.signIn}
            </button>
          </section>
        </div>
      </main>
      <footer className="site-wrap site-footer">
        <Brand variant="light" height={22} />
        <span>{g.footerRights}</span>
        <span role="status">{text}</span>
      </footer>
    </div>
  );
}
