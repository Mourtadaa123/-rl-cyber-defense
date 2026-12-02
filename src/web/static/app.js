(function () {
  "use strict";

  const HOST_COORDS = {
    user0: { x: 145, y: 84 },
    user1: { x: 82, y: 186 },
    user2: { x: 208, y: 186 },
    user3: { x: 82, y: 298 },
    user4: { x: 208, y: 298 },
    def: { x: 438, y: 84 },
    ent0: { x: 374, y: 186 },
    ent1: { x: 374, y: 298 },
    ent2: { x: 506, y: 242 },
    ophost0: { x: 668, y: 100 },
    ophost1: { x: 668, y: 204 },
    ophost2: { x: 668, y: 308 },
    opserv: { x: 794, y: 242 },
  };

  const INTRA_LINKS = [
    ["user0", "user1"],
    ["user0", "user2"],
    ["user1", "user3"],
    ["user2", "user4"],
    ["def", "ent0"],
    ["ent0", "ent2"],
    ["ent1", "ent2"],
    ["ophost0", "opserv"],
    ["ophost1", "opserv"],
    ["ophost2", "opserv"],
  ];

  const ACTION_META = {
    decoy: {
      color: "#3b82f6",
      fr: "Leurres défensifs",
      en: "Defensive Decoys",
      desc_fr: "Piège l'attaquant avant intrusion",
      desc_en: "Deceives attacker exploits early",
    },
    restore: {
      color: "#ef4444",
      fr: "Restaurations",
      en: "Full Restores",
      desc_fr: "Remise au propre coûteuse du serveur",
      desc_en: "Expensive service reset to clean state",
    },
    remove: {
      color: "#f59e0b",
      fr: "Nettoyage ciblé",
      en: "Process Removal",
      desc_fr: "Tente d'éliminer l'accès utilisateur",
      desc_en: "Attempts lightweight user-access removal",
    },
    analyse: {
      color: "#06b6d4",
      fr: "Analyse réseau",
      en: "Host Analysis",
      desc_fr: "Inspecte les signaux suspects",
      desc_en: "Inspects compromised host alerts",
    },
    sleep: {
      color: "#64748b",
      fr: "Veille passive",
      en: "Standby (Sleep)",
      desc_fr: "Aucune action ce tour",
      desc_en: "No defensive intervention",
    },
  };

  const I18N = {
    fr: {
      brandSubtitle: "Centre de commandement cyberdéfense autonome",
      tabLive: "Vue Exécutive & Live",
      tabResults: "Performances & ROI",
      tabReference: "Architecture & Modèle",
      btnExpertSettings: "Réglages experts",
      btnThemeLight: "Clair",
      btnThemeDark: "Sombre",
      presetsKicker: "SCÉNARIOS DE DÉMONSTRATION",
      verdictReady: "EN ATTENTE",
      btnPlay: "Démarrer",
      btnPause: "Pause",
      btnStep: "Pas +1",
      btnFinish: "Terminer",
      btnReset: "Réinitialiser",
      lblCadence: "Cadence",
      kpiAvailTitle: "DISPONIBILITÉ CRITIQUE (OPSERV)",
      kpiCompTitle: "MACHINES COMPROMISES",
      kpiRestoreTitle: "RESTAURATIONS & LEURRES",
      kpiScoreTitle: "IMPACT OPÉRATIONNEL CUMULÉ",
      subNetwork: "Topologie & Contrôle",
      subCharts: "Graphiques & Stratégie",
      subFeed: "Journal des incidents",
      topoTitle: "Architecture réseau d'entreprise (3 zones / 13 hôtes)",
      topoSub: "Cliquez sur une machine pour inspecter son état réel et la télémétrie Blue.",
      miniFeedTitle: "Activité récente en direct",
      btnOpenFullFeed: "Journal complet",
      stClean: "Protégé",
      stScanned: "Repéré / Scanné",
      stCompromised: "Accès Utilisateur",
      stPrivileged: "Accès Administrateur",
      stImpacted: "Service Impacté",
      stDecoy: "Leurre actif",
      stRedTarget: "Cible attaque",
      stBlueTarget: "Action défense",
      chartScoreTitle: "Impact opérationnel cumulé (Score Blue)",
      chartScoreSub: "Plus la courbe reste haute (proche de 0), plus les pertes sont limitées.",
      lblShowRef: "Courbe Sans IA",
      chartSecTitle: "Machines compromises au fil du temps",
      chartSecSub: "Les zones rouges signalent une interruption du serveur critique OpServ.",
      legActiveDef: "Défense active",
      legActiveComp: "Hôtes compromis",
      legNoAiRef: "Sans IA (Sleep)",
      legOpImpact: "OpServ impacté",
      strategyTitle: "Stratégie décisionnelle du défenseur sur l'épisode",
      strategySub: "Arbitrage concret entre restaurations coûteuses, leurres préventifs et surveillance.",
      feedTitle: "Journal des incidents en temps réel",
      fltAll: "Tous",
      fltCritical: "Alertes OpServ",
      fltActions: "Restores & Leurres",
      resHeading: "Preuves expérimentales et retour sur investissement (Multi-Seeds)",
      resSubheading:
        "Synthèse évaluée sur 5 graines PPO (500 épisodes par condition) et 100 épisodes par baseline de référence.",
      tablesHeading: "Comparatif synthétique des stratégies",
      tablesSubheading: "Vue dirigeant épurée issue directement des journaux d'évaluation CSV.",
      lblRawStats: "Colonnes statistiques complètes (IQM, IC 95%)",
      figuresHeading: "Courbes et analyses scientifiques",
      figuresSubheading: "Cliquez sur une figure pour l'agrandir en plein écran pendant la présentation.",
      refZoneTitle: "Réseau d'entreprise cloisonné en 3 zones",
      refZoneBody:
        "L'infrastructure modélise 13 machines réparties en 3 niveaux de sensibilité : la zone Bureautique (user0 à user4), la zone Enterprise hébergeant les serveurs applicatifs (def, ent0 à ent2), et la zone de Production Critique contenant le serveur OpServ. L'attaquant démarre toujours avec un accès compromis sur user0 et cherche à pivoter jusqu'à OpServ.",
      refCostTitle: "Arbitrage Sécurité vs Coût opérationnel (restore_cost)",
      refCostBody:
        "Une restauration complète (Restore) nettoie une machine compromise mais interrompt le service et coûte cher (paramètre restore_cost de 0 à 4). Chaque impact sur OpServ pénalise lourdement (-10 par pas). Sous contrainte budgétaire forte, l'agent PPO apprend automatiquement à limiter les restaurations et à déployer davantage de leurres défensifs (Decoy).",
      refObsTitle: "Observabilité partielle et Généralisation",
      refObsBody:
        "Contrairement à un système omniscient, le défenseur Blue ne perçoit qu'un vecteur partiel de 78 signaux bruités (alertes de scan et processus suspects). Il doit combiner Analyse, leurres et restauration ciblée, puis démontrer sa robustesse face à des attaquants jamais rencontrés comme Meander ou un attaquant adaptatif entraîné par RL.",
      specHeading: "Spécifications techniques du benchmark MiniCAGE (CAGE-2)",
      specSubheading: "Paramètres exacts du MDP implémentés dans le simulateur.",
      specObsLbl: "Espace d'observation Blue",
      specObsDesc: "Activité, alertes de sécurité, mémoire de scan et leurres restants",
      specActLbl: "Espace d'action Blue",
      specActDesc: "Sleep, Analyse, Decoy, Remove, Restore (restore_user0 masqué)",
      specPenLbl: "Pénalités de compromission",
      specPenDesc: "User (-0.1), Enterprise (-1.0), OpServ impacté (-10.0 par pas)",
      specEnvLbl: "Protocole expérimental",
      specEnvDesc: "5 graines PPO (100k pas chacune), IC bootstrap 95% & IQM",
      footerDisclaimer: "Environnement de simulation expérimental uniquement",
      drawerTitle: "Réglages experts (Ingénieur)",
      drawerSub: "Contrôle complet des modèles, hyperparamètres et graines.",
      lblBlueAgent: "Défenseur (Blue Agent)",
      lblBlueCheckpoint: "Checkpoint PPO (Blue)",
      lblRedAgent: "Attaquant (Red Agent)",
      lblRedCheckpoint: "Checkpoint PPO (Red)",
      lblRestoreCost: "Coût de restauration (restore_cost)",
      lblHorizon: "Horizon (pas)",
      lblSeed: "Seed",
      btnRandomSeed: "Aléa",
      lblRemoveBugs: "Variante propre (remove_bugs=True)",
      lblDeterministic: "Politique PPO déterministe",
      btnApply: "Appliquer & Lancer la simulation",
    },
    en: {
      brandSubtitle: "Autonomous cyber defense command center",
      tabLive: "Executive Live View",
      tabResults: "Benchmarks & ROI",
      tabReference: "Architecture & Model",
      btnExpertSettings: "Expert settings",
      btnThemeLight: "Light",
      btnThemeDark: "Dark",
      presetsKicker: "DEMONSTRATION SCENARIOS",
      verdictReady: "READY",
      btnPlay: "Start",
      btnPause: "Pause",
      btnStep: "Step +1",
      btnFinish: "Finish",
      btnReset: "Reset",
      lblCadence: "Speed",
      kpiAvailTitle: "CRITICAL UPTIME (OPSERV)",
      kpiCompTitle: "COMPROMISED HOSTS",
      kpiRestoreTitle: "RESTORES & DECOYS",
      kpiScoreTitle: "CUMULATIVE OPERATIONAL IMPACT",
      subNetwork: "Topology & Control",
      subCharts: "Charts & Strategy",
      subFeed: "Incident Feed",
      topoTitle: "Enterprise Network Architecture (3 zones / 13 hosts)",
      topoSub: "Click any machine to inspect ground truth and partial Blue telemetry.",
      miniFeedTitle: "Live Recent Activity",
      btnOpenFullFeed: "Full log",
      stClean: "Protected",
      stScanned: "Scanned / Known",
      stCompromised: "User Access",
      stPrivileged: "Root Access",
      stImpacted: "Service Impacted",
      stDecoy: "Active Decoy",
      stRedTarget: "Attack Target",
      stBlueTarget: "Defense Action",
      chartScoreTitle: "Cumulative Operational Impact (Blue Score)",
      chartScoreSub: "Closer to 0 indicates lower operational disruption and compromise loss.",
      lblShowRef: "No-AI Baseline",
      chartSecTitle: "Compromised Hosts Over Time",
      chartSecSub: "Red shaded intervals indicate OpServer service disruption.",
      legActiveDef: "Active defense",
      legActiveComp: "Compromised hosts",
      legNoAiRef: "No AI (Sleep)",
      legOpImpact: "OpServ impacted",
      strategyTitle: "Defender Decision Strategy Mix",
      strategySub: "Real-time trade-off between expensive restores, decoys, and analysis.",
      feedTitle: "Real-Time Incident Feed",
      fltAll: "All",
      fltCritical: "OpServ Alerts",
      fltActions: "Restores & Decoys",
      resHeading: "Experimental Evidence & ROI (Multi-Seed)",
      resSubheading:
        "Evaluated across 5 PPO seeds (500 episodes per condition) and 100 episodes per baseline.",
      tablesHeading: "Executive Strategy Comparison",
      tablesSubheading: "Curated leadership view built directly from exported CSV evaluation logs.",
      lblRawStats: "Show full statistical columns (IQM, 95% CI)",
      figuresHeading: "Scientific Figures & Diagnostics",
      figuresSubheading: "Click any figure to expand full screen during presentation.",
      refZoneTitle: "Segmented 3-Zone Enterprise Network",
      refZoneBody:
        "The environment models 13 hosts across User workstations (user0..4), Enterprise application servers (def, ent0..2), and the Critical Operational zone (OpServ). The attacker always starts with a foothold on user0 and tries to pivot laterally toward OpServ.",
      refCostTitle: "Security vs. Operational Cost Trade-off (restore_cost)",
      refCostBody:
        "A full host restore cleans malware but disrupts operations at a configurable penalty (restore_cost from 0 to 4), while OpServ downtime incurs -10 per step. Under high restore cost, PPO learns to replace restores with proactive decoys.",
      refObsTitle: "Partial Observability & Generalization",
      refObsBody:
        "Blue sees only a noisy 78-dimensional partial observation vector rather than full attacker state. Agents are stress-tested both in-distribution (B-Line) and zero-shot against unseen Meander and adaptive PPO attackers.",
      specHeading: "MiniCAGE Benchmark Specifications (CAGE-2)",
      specSubheading: "Exact MDP parameters enforced inside the simulator.",
      specObsLbl: "Blue Observation Space",
      specObsDesc: "Host activity, safety indicators, scan memory, and free decoys",
      specActLbl: "Blue Action Space",
      specActDesc: "Sleep, Analyse, Decoy, Remove, Restore (restore_user0 masked)",
      specPenLbl: "Compromise Penalties",
      specPenDesc: "User (-0.1), Enterprise (-1.0), OpServ impacted (-10.0 per step)",
      specEnvLbl: "Experimental Protocol",
      specEnvDesc: "5 PPO seeds (100k steps each), bootstrap 95% CI & IQM",
      footerDisclaimer: "Experimental simulation environment only",
      drawerTitle: "Expert Controls (Engineer)",
      drawerSub: "Full access to checkpoints, hyperparameters, and seeds.",
      lblBlueAgent: "Defender (Blue Agent)",
      lblBlueCheckpoint: "PPO Checkpoint (Blue)",
      lblRedAgent: "Attacker (Red Agent)",
      lblRedCheckpoint: "PPO Checkpoint (Red)",
      lblRestoreCost: "Restore Cost (restore_cost)",
      lblHorizon: "Horizon (steps)",
      lblSeed: "Seed",
      btnRandomSeed: "Rand",
      lblRemoveBugs: "Clean variant (remove_bugs=True)",
      lblDeterministic: "Deterministic PPO policy",
      btnApply: "Apply & Launch Simulation",
    },
  };

  const state = {
    lang: "fr",
    theme: "dark",
    options: null,
    snapshot: null,
    results: null,
    activePresetId: "balanced_ppo",
    activeTableId: null,
    selectedHost: "opserv",
    feedFilter: "all",
    showReference: true,
    showRawStats: false,
    playing: false,
    busy: false,
    timerId: null,
  };

  function safeReadStorage(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (_) {
      return null;
    }
  }

  function safeWriteStorage(key, val) {
    try {
      window.localStorage.setItem(key, val);
    } catch (_) {
      // Storage may be unavailable in strict private contexts.
    }
  }

  function t(key) {
    return (I18N[state.lang] && I18N[state.lang][key]) || key;
  }

  function escapeHtml(raw) {
    return String(raw)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#039;");
  }

  function cssVar(name) {
    return getComputedStyle(document.body).getPropertyValue(name).trim();
  }

  function hostRole(hostObj) {
    if (!hostObj) return "";
    return state.lang === "fr" ? hostObj.role_fr || hostObj.name : hostObj.role_en || hostObj.name;
  }

  function hostLabelByName(hosts, name) {
    const found = hosts.find((h) => h.name === name);
    if (!found) return name;
    return `${hostRole(found)} (${name})`;
  }

  function statusText(status) {
    const map = {
      fr: {
        clean: "Protégé",
        known: "Visible",
        scanned: "Scanné",
        compromised: "Accès User",
        privileged: "Admin (Root)",
        impacted: "Impacté",
      },
      en: {
        clean: "Protected",
        known: "Visible",
        scanned: "Scanned",
        compromised: "User Access",
        privileged: "Root Access",
        impacted: "Impacted",
      },
    };
    return (map[state.lang] && map[state.lang][status]) || status;
  }

  function criticalityBadge(level) {
    const labels = {
      fr: { critical: "CRITIQUE", high: "ÉLEVÉE", medium: "MOYENNE", low: "STANDARD" },
      en: { critical: "CRITICAL", high: "HIGH", medium: "MEDIUM", low: "STANDARD" },
    };
    const cls =
      level === "critical"
        ? "mini-pill-danger"
        : level === "high"
        ? "mini-pill-ok"
        : "mini-pill-muted";
    const text = (labels[state.lang] && labels[state.lang][level]) || String(level || "").toUpperCase();
    return { cls, text };
  }

  function translateRedEvent(ev, hosts) {
    const target = ev.red_target === "none" ? "" : hostLabelByName(hosts, ev.red_target);
    const okFr = ev.red_success ? "Réussie" : "Bloquée / Échec";
    const okEn = ev.red_success ? "Succeeded" : "Blocked / Failed";
    if (state.lang === "fr") {
      switch (ev.red_category) {
        case "sleep":
          return "Attente / observation passive";
        case "remote":
          return `Découverte réseau sur ${ev.red_target} (${okFr})`;
        case "network":
          return `Scan de vulnérabilités sur ${target} (${okFr})`;
        case "exploit":
          return `Exploitation distante sur ${target} — ${okFr}`;
        case "escalate":
          return `Élévation de privilèges sur ${target} — ${okFr}`;
        case "impact":
          return `Tentative d'arrêt critique sur ${target} — ${okFr}`;
        default:
          return `${ev.red_action} (${okFr})`;
      }
    }
    switch (ev.red_category) {
      case "sleep":
        return "Passive wait / no action";
      case "remote":
        return `Remote subnet discovery on ${ev.red_target} (${okEn})`;
      case "network":
        return `Port scan on ${target} (${okEn})`;
      case "exploit":
        return `Remote exploit on ${target} — ${okEn}`;
      case "escalate":
        return `Privilege escalation on ${target} — ${okEn}`;
      case "impact":
        return `Service disruption attempt on ${target} — ${okEn}`;
      default:
        return `${ev.red_action} (${okEn})`;
    }
  }

  function translateBlueEvent(ev, hosts) {
    const target = ev.blue_target === "none" ? "" : hostLabelByName(hosts, ev.blue_target);
    const okFr = ev.blue_success ? "Exécutée" : "Sans effet";
    const okEn = ev.blue_success ? "Executed" : "No effect";
    if (state.lang === "fr") {
      switch (ev.blue_category) {
        case "sleep":
          return "Veille passive (aucune intervention)";
        case "analyse":
          return `Analyse d'intégrité sur ${target} (${okFr})`;
        case "decoy":
          return `Déploiement d'un leurre sur ${target} (${okFr})`;
        case "remove":
          return `Suppression de processus malveillant sur ${target} (${okFr})`;
        case "restore":
          return `Restauration système complète sur ${target} (${okFr})`;
        default:
          return `${ev.blue_action} (${okFr})`;
      }
    }
    switch (ev.blue_category) {
      case "sleep":
        return "Passive standby (no action)";
      case "analyse":
        return `Security analysis on ${target} (${okEn})`;
      case "decoy":
        return `Decoy deployed on ${target} (${okEn})`;
      case "remove":
        return `Malware process removal on ${target} (${okEn})`;
      case "restore":
        return `Full system restore on ${target} (${okEn})`;
      default:
        return `${ev.blue_action} (${okEn})`;
    }
  }

  async function apiGet(url) {
    const res = await fetch(url, { cache: "no-store" });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    return data;
  }

  async function apiPost(url, body) {
    const res = await fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body || {}),
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || `HTTP ${res.status}`);
    }
    return data;
  }

  function showError(msg) {
    const globalBox = document.getElementById("globalErrorBox");
    const cfgBox = document.getElementById("configErrorBox");
    if (!msg) {
      globalBox.classList.add("hidden");
      globalBox.textContent = "";
      cfgBox.classList.add("hidden");
      cfgBox.textContent = "";
      return;
    }
    globalBox.textContent = msg;
    globalBox.classList.remove("hidden");
    cfgBox.textContent = msg;
    cfgBox.classList.remove("hidden");
  }

  function stopPlayback() {
    state.playing = false;
    if (state.timerId !== null) {
      clearTimeout(state.timerId);
      state.timerId = null;
    }
  }

  function applyTheme(theme) {
    state.theme = theme === "light" ? "light" : "dark";
    document.body.setAttribute("data-theme", state.theme);
    safeWriteStorage("cybershield_theme", state.theme);
    const btn = document.getElementById("themeToggle");
    btn.textContent = state.theme === "dark" ? t("btnThemeLight") : t("btnThemeDark");
    if (state.snapshot) {
      renderSnapshot(state.snapshot);
    }
  }

  function applyTranslations() {
    document.documentElement.lang = state.lang;
    safeWriteStorage("cybershield_lang", state.lang);
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (key && I18N[state.lang][key]) {
        el.textContent = I18N[state.lang][key];
      }
    });
    document.getElementById("langToggle").textContent = state.lang === "fr" ? "EN" : "FR";
    document.getElementById("themeToggle").textContent =
      state.theme === "dark" ? t("btnThemeLight") : t("btnThemeDark");
    if (state.options) {
      renderPresets();
      updateCheckpointHint();
    }
    if (state.snapshot) {
      renderSnapshot(state.snapshot);
    }
    if (state.results) {
      renderBenchmarkResults();
    }
  }

  async function switchMainTab(target) {
    document.querySelectorAll(".nav-pill").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-tab") === target);
    });
    document.querySelectorAll(".tab-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `tab-${target}`);
    });
    if (target === "results" && !state.results) {
      try {
        state.results = await apiGet("/api/results");
        renderBenchmarkResults();
      } catch (err) {
        showError(err.message);
      }
    }
  }

  function switchSubTab(target) {
    document.querySelectorAll(".sub-pill").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-subtab") === target);
    });
    document.querySelectorAll(".sub-panel").forEach((panel) => {
      panel.classList.toggle("active", panel.id === `subtab-${target}`);
    });
  }

  function openDrawer() {
    document.getElementById("drawerBackdrop").classList.remove("hidden");
    document.getElementById("expertDrawer").classList.remove("hidden");
  }

  function closeDrawer() {
    document.getElementById("drawerBackdrop").classList.add("hidden");
    document.getElementById("expertDrawer").classList.add("hidden");
  }

  function openFigureModal(fig) {
    document.getElementById("figureModalTitle").textContent = fig.title;
    document.getElementById("figureModalCaption").textContent = fig.caption;
    const img = document.getElementById("figureModalImg");
    img.src = fig.url;
    img.alt = fig.title;
    document.getElementById("figureModal").classList.remove("hidden");
  }

  function closeFigureModal() {
    document.getElementById("figureModal").classList.add("hidden");
  }

  function detectMatchingPreset(cfg) {
    if (!state.options || !state.options.executive_presets) return null;
    for (const preset of state.options.executive_presets) {
      const pc = preset.config;
      if (
        pc.blue_agent === cfg.blue_agent &&
        pc.red_agent === cfg.red_agent &&
        Math.abs(Number(pc.restore_cost) - Number(cfg.restore_cost)) < 1e-6 &&
        Number(pc.seed) === Number(cfg.seed) &&
        (!pc.checkpoint_path || pc.checkpoint_path === cfg.checkpoint_path)
      ) {
        return preset.id;
      }
    }
    return null;
  }

  function renderPresets() {
    const opts = state.options;
    if (!opts || !opts.executive_presets) return;
    const row = document.getElementById("presetCardsRow");
    const descEl = document.getElementById("activePresetDesc");

    const activePreset = opts.executive_presets.find((p) => p.id === state.activePresetId);
    if (activePreset) {
      descEl.textContent = state.lang === "fr" ? activePreset.summary_fr : activePreset.summary_en;
    } else {
      descEl.textContent =
        state.lang === "fr"
          ? "Configuration personnalisée active via les réglages experts."
          : "Custom configuration active via expert settings.";
    }

    row.innerHTML = opts.executive_presets
      .map((preset) => {
        const title = state.lang === "fr" ? preset.title_fr : preset.title_en;
        const tag = state.lang === "fr" ? preset.tag_fr : preset.tag_en;
        const isActive = state.activePresetId === preset.id;
        return `
          <button type="button" class="preset-card${isActive ? " active" : ""}" data-preset-id="${escapeHtml(
            preset.id
          )}">
            <span class="preset-card-title">${escapeHtml(title)}</span>
            <span class="preset-card-tag">${escapeHtml(tag)}</span>
          </button>
        `;
      })
      .join("");

    row.querySelectorAll(".preset-card").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const pid = btn.getAttribute("data-preset-id");
        const chosen = opts.executive_presets.find((p) => p.id === pid);
        if (!chosen) return;
        stopPlayback();
        showError("");
        state.activePresetId = pid;
        try {
          const snap = await apiPost("/api/configure", chosen.config);
          syncFormWithConfig(snap.config);
          renderPresets();
          renderSnapshot(snap);
        } catch (err) {
          showError(err.message);
        }
      });
    });
  }

  function renderOptions() {
    const opts = state.options;
    if (!opts) return;

    const blueSelect = document.getElementById("blueAgentSelect");
    blueSelect.innerHTML = opts.blue_agents
      .map(
        (item) =>
          `<option value="${escapeHtml(item.id)}"${item.available ? "" : " disabled"}>${escapeHtml(
            item.label
          )}${item.available ? "" : " (N/A)"}</option>`
      )
      .join("");

    const blueCkptSelect = document.getElementById("blueCheckpointSelect");
    if (opts.blue_checkpoints.length === 0) {
      blueCkptSelect.innerHTML = `<option value="">Aucun checkpoint (.zip)</option>`;
    } else {
      blueCkptSelect.innerHTML = opts.blue_checkpoints
        .map(
          (ckpt) =>
            `<option value="${escapeHtml(ckpt.path)}" data-cost="${ckpt.recommended_restore_cost}">${escapeHtml(
              ckpt.label
            )}</option>`
        )
        .join("");
    }

    const redSelect = document.getElementById("redAgentSelect");
    redSelect.innerHTML = opts.red_agents
      .map(
        (item) =>
          `<option value="${escapeHtml(item.id)}"${item.available ? "" : " disabled"}>${escapeHtml(
            item.label
          )}${item.available ? "" : " (N/A)"}</option>`
      )
      .join("");

    const redCkptSelect = document.getElementById("redCheckpointSelect");
    if (opts.red_checkpoints.length === 0) {
      redCkptSelect.innerHTML = `<option value="">Aucun checkpoint Red</option>`;
    } else {
      redCkptSelect.innerHTML = opts.red_checkpoints
        .map((ckpt) => `<option value="${escapeHtml(ckpt.path)}">${escapeHtml(ckpt.label)}</option>`)
        .join("");
    }

    const presetsEl = document.getElementById("costPresets");
    presetsEl.innerHTML = opts.restore_cost_presets
      .map(
        (val) =>
          `<button type="button" class="chip-btn" data-cost="${val}">${val.toFixed(2)}</button>`
      )
      .join("");

    presetsEl.querySelectorAll(".chip-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("restoreCostInput").value = btn.getAttribute("data-cost");
        syncPresetHighlight();
      });
    });

    syncFormWithConfig(opts.active_config);
    state.activePresetId = detectMatchingPreset(opts.active_config);
    renderPresets();
  }

  function syncFormWithConfig(cfg) {
    if (!cfg) return;
    document.getElementById("blueAgentSelect").value = cfg.blue_agent;
    if (cfg.checkpoint_path) {
      document.getElementById("blueCheckpointSelect").value = cfg.checkpoint_path;
    }
    document.getElementById("redAgentSelect").value = cfg.red_agent;
    if (cfg.attacker_checkpoint) {
      document.getElementById("redCheckpointSelect").value = cfg.attacker_checkpoint;
    }
    document.getElementById("restoreCostInput").value = cfg.restore_cost;
    document.getElementById("horizonInput").value = String(cfg.episode_length);
    document.getElementById("seedInput").value = String(cfg.seed);
    document.getElementById("removeBugsCheck").checked = Boolean(cfg.remove_bugs);
    document.getElementById("deterministicCheck").checked = Boolean(cfg.deterministic);
    toggleConditionalGroups();
    syncPresetHighlight();
  }

  function syncPresetHighlight() {
    const val = parseFloat(document.getElementById("restoreCostInput").value);
    document.querySelectorAll("#costPresets .chip-btn").forEach((chip) => {
      const chipVal = parseFloat(chip.getAttribute("data-cost"));
      chip.classList.toggle("active", Math.abs(chipVal - val) < 1e-6);
    });
  }

  function toggleConditionalGroups() {
    const blueMode = document.getElementById("blueAgentSelect").value;
    const redMode = document.getElementById("redAgentSelect").value;
    document.getElementById("blueCheckpointGroup").classList.toggle("hidden", blueMode !== "ppo");
    document
      .getElementById("redCheckpointGroup")
      .classList.toggle("hidden", redMode !== "ppo_attacker");
    updateCheckpointHint();
  }

  function updateCheckpointHint() {
    const blueMode = document.getElementById("blueAgentSelect").value;
    const select = document.getElementById("blueCheckpointSelect");
    const hintEl = document.getElementById("blueCheckpointHint");
    if (blueMode !== "ppo" || select.selectedIndex < 0) {
      hintEl.textContent = "";
      return;
    }
    const opt = select.options[select.selectedIndex];
    const recCost = opt ? opt.getAttribute("data-cost") : null;
    if (recCost !== null) {
      hintEl.textContent =
        state.lang === "fr"
          ? `Modèle entraîné avec restore_cost = ${Number(recCost).toFixed(2)}`
          : `Model trained at restore_cost = ${Number(recCost).toFixed(2)}`;
    } else {
      hintEl.textContent = "";
    }
  }

  function renderVerdictAndControls(snap) {
    const k = snap.kpis;
    const cfg = snap.config;
    const posturePill = document.getElementById("posturePill");
    const verdictBadge = document.getElementById("verdictBadge");
    const headline = document.getElementById("verdictHeadline");
    const narrative = document.getElementById("verdictNarrative");
    const modelTag = document.getElementById("activeModelTag");

    const ckptShort = cfg.checkpoint_path ? cfg.checkpoint_path.split("/").pop() : cfg.blue_agent;
    modelTag.textContent = `${ckptShort} vs ${cfg.red_agent} | cost=${Number(
      cfg.restore_cost
    ).toFixed(2)} | seed=${cfg.seed}`;

    document.getElementById("verdictMeta").textContent =
      state.lang === "fr"
        ? `Session : ${cfg.blue_agent.toUpperCase()} vs ${cfg.red_agent}`
        : `Session: ${cfg.blue_agent.toUpperCase()} vs ${cfg.red_agent}`;
    document.getElementById("stepCounterText").textContent =
      state.lang === "fr"
        ? `Pas ${snap.step} / ${snap.episode_length}`
        : `Step ${snap.step} / ${snap.episode_length}`;
    const pct = snap.episode_length > 0 ? (100 * snap.step) / snap.episode_length : 0;
    document.getElementById("stepProgressBar").style.width = `${Math.min(100, pct)}%`;

    posturePill.className = "posture-pill";
    verdictBadge.className = "verdict-badge";

    if (k.opserver_impacted) {
      posturePill.classList.add("posture-danger");
      posturePill.textContent = state.lang === "fr" ? "ALERTE CRITIQUE" : "CRITICAL ALERT";
      verdictBadge.classList.add("badge-critical");
      verdictBadge.textContent = state.lang === "fr" ? "RUPTURE DE SERVICE" : "SERVICE DISRUPTED";
      headline.textContent =
        state.lang === "fr"
          ? "Alerte : interruption de service sur le serveur de production OpServ"
          : "Alert: production service disruption detected on OpServ";
    } else if (snap.step === 0) {
      posturePill.classList.add("posture-ready");
      posturePill.textContent = state.lang === "fr" ? "PRÊT" : "READY";
      verdictBadge.classList.add("badge-healthy");
      verdictBadge.textContent = state.lang === "fr" ? "EN ATTENTE" : "STANDBY";
      headline.textContent =
        state.lang === "fr"
          ? "Infrastructure prête — Production OpServ sous surveillance"
          : "Infrastructure Ready — Critical OpServ Under Protection";
    } else if (k.compromised_hosts >= 3) {
      posturePill.classList.add("posture-warn");
      posturePill.textContent = state.lang === "fr" ? "MENACE CONTENUE" : "UNDER PRESSURE";
      verdictBadge.classList.add("badge-warn");
      verdictBadge.textContent = state.lang === "fr" ? "PROPAGATION LATÉRALE" : "LATERAL ACTIVITY";
      headline.textContent =
        state.lang === "fr"
          ? `Activité latérale sur ${k.compromised_hosts} machines — OpServ maintenu en ligne`
          : `Lateral activity across ${k.compromised_hosts} hosts — OpServ kept online`;
    } else {
      posturePill.classList.add("posture-safe");
      posturePill.textContent =
        state.lang === "fr" ? "INFRASTRUCTURE PROTÉGÉE" : "INFRASTRUCTURE SAFE";
      verdictBadge.classList.add("badge-healthy");
      verdictBadge.textContent = state.lang === "fr" ? "CONTRÔLE MAÎTRISÉ" : "CONTAINED";
      headline.textContent =
        k.compromised_hosts === 0
          ? state.lang === "fr"
            ? "Production critique préservée — aucune compromission active"
            : "Critical production preserved — zero active compromises"
          : state.lang === "fr"
          ? "Production critique maintenue — attaque contenue en périphérie"
          : "Critical production maintained — intrusion contained at perimeter";
    }

    const ev = snap.latest_event;
    if (!ev) {
      narrative.textContent =
        cfg.blue_agent === "manual"
          ? state.lang === "fr"
            ? "Mode Contrôle Humain : sélectionnez une machine sur la carte puis déclenchez votre première action à droite."
            : "Manual Control Mode: select any host on the map and trigger your first action on the right."
          : state.lang === "fr"
          ? "Cliquez sur Démarrer ou Pas +1 pour lancer la cyberattaque et observer la riposte autonome en direct."
          : "Click Start or Step +1 to launch the scenario and observe autonomous defense live.";
    } else {
      const redSentence = translateRedEvent(ev, snap.hosts);
      const blueSentence = translateBlueEvent(ev, snap.hosts);
      narrative.textContent =
        state.lang === "fr"
          ? `Dernier tour : Attaquant = ${redSentence}. Défenseur = ${blueSentence}.`
          : `Latest turn: Attacker = ${redSentence}. Defender = ${blueSentence}.`;
    }

    const isManual = cfg.blue_agent === "manual";
    const done = Boolean(snap.terminated);
    document.getElementById("playPauseLabel").textContent = state.playing
      ? t("btnPause")
      : t("btnPlay");
    document.getElementById("playPauseBtn").disabled = done || isManual;
    document.getElementById("stepBtn").disabled = done || isManual;
    document.getElementById("finishBtn").disabled = done || isManual;
  }

  function renderKpis(snap) {
    const k = snap.kpis;
    const ref = snap.reference_baseline;
    const refCur = ref ? ref.current : null;
    const refSum = ref ? ref.summary : null;

    document.getElementById("kpiAvailability").textContent = `${k.availability_pct.toFixed(1)}%`;
    const opPill = document.getElementById("kpiOpServerPill");
    opPill.textContent = k.opserver_impacted
      ? state.lang === "fr"
        ? "Impacté"
        : "Impacted"
      : state.lang === "fr"
      ? "Opérationnel"
      : "Operational";
    opPill.className = k.opserver_impacted ? "mini-pill mini-pill-danger" : "mini-pill mini-pill-ok";

    if (refCur && refSum) {
      const delta = k.availability_pct - refCur.availability_pct;
      const sign = delta >= 0 ? "+" : "";
      document.getElementById("kpiAvailCompare").textContent =
        state.lang === "fr"
          ? `Sans IA (t=${refCur.step}) : ${refCur.availability_pct.toFixed(1)}% (${sign}${delta.toFixed(
              1
            )} pts) | 100p : ${refSum.availability_pct.toFixed(1)}%`
          : `No-AI (t=${refCur.step}): ${refCur.availability_pct.toFixed(1)}% (${sign}${delta.toFixed(
              1
            )} pts) | Full: ${refSum.availability_pct.toFixed(1)}%`;
    }

    document.getElementById("kpiCompromised").textContent = `${k.compromised_hosts} / ${snap.max_compromisable_hosts}`;
    document.getElementById("kpiFirstCompPill").textContent =
      k.first_compromise_step !== null && k.first_compromise_step !== undefined
        ? `${state.lang === "fr" ? "1er accès" : "1st breach"} : t=${k.first_compromise_step}`
        : `${state.lang === "fr" ? "1er accès" : "1st breach"} : -`;
    const refCompText = refCur
      ? ` | ${state.lang === "fr" ? "Sans IA" : "No-AI"} : ${refCur.compromised_hosts}`
      : "";
    document.getElementById("kpiCompCompare").textContent =
      state.lang === "fr"
        ? `Moyenne : ${k.mean_compromised_hosts.toFixed(2)} | Max : ${k.max_compromised_hosts}${refCompText}`
        : `Mean: ${k.mean_compromised_hosts.toFixed(2)} | Peak: ${k.max_compromised_hosts}${refCompText}`;

    document.getElementById("kpiRestores").textContent = String(k.restore_count);
    document.getElementById("kpiCostPill").textContent =
      state.lang === "fr"
        ? `Coût : ${Number(snap.config.restore_cost).toFixed(2)}`
        : `Cost: ${Number(snap.config.restore_cost).toFixed(2)}`;
    const decoyCount = snap.action_counts.decoy || 0;
    document.getElementById("kpiDecoySummary").textContent =
      state.lang === "fr"
        ? `Leurres déployés : ${decoyCount} | Nettoyages : ${snap.action_counts.remove || 0}`
        : `Decoys deployed: ${decoyCount} | Removals: ${snap.action_counts.remove || 0}`;

    document.getElementById("kpiCumReward").textContent = k.cumulative_reward.toFixed(2);
    const roiPill = document.getElementById("kpiRoiPill");
    if (refCur && refCur.cumulative_reward < -1e-3 && snap.config.blue_agent !== "sleep") {
      const savedPct = Math.round(
        (1 - Math.abs(k.cumulative_reward) / Math.max(1e-6, Math.abs(refCur.cumulative_reward))) * 100
      );
      roiPill.textContent =
        savedPct >= 0
          ? `${state.lang === "fr" ? "Pertes -" : "Loss -"}${savedPct}%`
          : `${state.lang === "fr" ? "Écart" : "Delta"} ${savedPct}%`;
      roiPill.className = savedPct >= 0 ? "mini-pill mini-pill-ok" : "mini-pill mini-pill-danger";
      document.getElementById("kpiScoreCompare").textContent =
        state.lang === "fr"
          ? `0 = idéal | Sans IA (t=${refCur.step}) : ${refCur.cumulative_reward.toFixed(1)}`
          : `0 = ideal | No-AI (t=${refCur.step}): ${refCur.cumulative_reward.toFixed(1)}`;
    } else {
      roiPill.textContent = state.lang === "fr" ? "Témoin Sans IA" : "No-AI Reference";
      roiPill.className = "mini-pill mini-pill-muted";
      document.getElementById("kpiScoreCompare").textContent =
        state.lang === "fr"
          ? "0 = aucune pénalité opérationnelle"
          : "0 = zero operational disruption penalty";
    }
  }

  function renderTopology(snap) {
    const svg = document.getElementById("topologySvg");
    const tagsEl = document.getElementById("lastStepTags");
    const ev = snap.latest_event;

    if (ev) {
      tagsEl.innerHTML = `
        <span class="step-badge step-badge-red">Red: ${escapeHtml(ev.red_action)} (${
        ev.red_success ? "OK" : "FAIL"
      })</span>
        <span class="step-badge step-badge-blue">Blue: ${escapeHtml(ev.blue_action)} (${
        ev.blue_success ? "OK" : "FAIL"
      })</span>
      `;
    } else {
      tagsEl.innerHTML = "";
    }

    const isDark = state.theme === "dark";
    const zoneBg = isDark ? "rgba(15, 23, 42, 0.72)" : "#f8fafc";
    const zoneStroke = isDark ? "#1e293b" : "#cbd5e1";
    const zoneTitleFill = isDark ? "#94a3b8" : "#475569";
    const nodeTextMain = isDark ? "#f8fafc" : "#0f172a";
    const nodeTextSub = isDark ? "#94a3b8" : "#64748b";
    const edgeBase = isDark ? "#334155" : "#94a3b8";
    const edgeIntra = isDark ? "#1e293b" : "#cbd5e1";

    const nodePalette = isDark
      ? {
          clean: { fill: "#0f241f", stroke: "#10b981", badge: "#34d399" },
          known: { fill: "#131c2e", stroke: "#64748b", badge: "#94a3b8" },
          scanned: { fill: "#281f0d", stroke: "#f59e0b", badge: "#fbbf24" },
          compromised: { fill: "#2d190e", stroke: "#f97316", badge: "#fb923c" },
          privileged: { fill: "#2d1216", stroke: "#ef4444", badge: "#f87171" },
          impacted: { fill: "#450a0a", stroke: "#f87171", badge: "#fecaca" },
        }
      : {
          clean: { fill: "#ecfdf5", stroke: "#059669", badge: "#047857" },
          known: { fill: "#f8fafc", stroke: "#64748b", badge: "#475569" },
          scanned: { fill: "#fffbeb", stroke: "#d97706", badge: "#b45309" },
          compromised: { fill: "#fff7ed", stroke: "#ea580c", badge: "#c2410c" },
          privileged: { fill: "#fef2f2", stroke: "#dc2626", badge: "#b91c1c" },
          impacted: { fill: "#fee2e2", stroke: "#991b1b", badge: "#7f1d1d" },
        };

    const hostsByName = {};
    snap.hosts.forEach((h) => {
      hostsByName[h.name] = h;
    });

    const parts = [];
    const zones = [
      {
        x: 16,
        y: 16,
        w: 258,
        h: 374,
        title: state.lang === "fr" ? "ZONE BUREAUTIQUE (UTILISATEURS)" : "USER WORKSTATIONS",
      },
      {
        x: 300,
        y: 16,
        w: 274,
        h: 374,
        title: state.lang === "fr" ? "ZONE ENTERPRISE (APPLICATIF)" : "ENTERPRISE SERVERS",
      },
      {
        x: 600,
        y: 16,
        w: 264,
        h: 374,
        title: state.lang === "fr" ? "ZONE PRODUCTION CRITIQUE" : "CRITICAL OPERATIONS",
      },
    ];

    zones.forEach((z) => {
      parts.push(
        `<rect x="${z.x}" y="${z.y}" width="${z.w}" height="${z.h}" rx="12" fill="${zoneBg}" stroke="${zoneStroke}" stroke-width="1.3"/>`
      );
      parts.push(
        `<text x="${z.x + 14}" y="${z.y + 24}" font-size="10.5" font-weight="700" letter-spacing="0.6" fill="${zoneTitleFill}">${escapeHtml(
          z.title
        )}</text>`
      );
    });

    INTRA_LINKS.forEach(([a, b]) => {
      const p1 = HOST_COORDS[a];
      const p2 = HOST_COORDS[b];
      parts.push(
        `<line x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}" stroke="${edgeIntra}" stroke-width="1.5" stroke-dasharray="4 4"/>`
      );
    });

    snap.links.forEach((lnk) => {
      const p1 = HOST_COORDS[lnk.source];
      const p2 = HOST_COORDS[lnk.target];
      const src = hostsByName[lnk.source];
      const dst = hostsByName[lnk.target];
      const activeAttack =
        (src && src.targeted_by_red) || (dst && dst.targeted_by_red) || (dst && dst.priv_access);
      const midX = (p1.x + p2.x) / 2;
      const d = `M ${p1.x} ${p1.y} C ${midX} ${p1.y}, ${midX} ${p2.y}, ${p2.x} ${p2.y}`;
      parts.push(
        `<path d="${d}" fill="none" stroke="${
          activeAttack ? "#ef4444" : edgeBase
        }" stroke-width="${activeAttack ? "2.6" : "1.8"}"/>`
      );
    });

    snap.hosts.forEach((h) => {
      const pos = HOST_COORDS[h.name];
      if (!pos) return;
      const pal = nodePalette[h.status] || nodePalette.clean;
      const w = 112;
      const hBox = 60;
      const x = pos.x - w / 2;
      const y = pos.y - hBox / 2;
      const isSelected = state.selectedHost === h.name;

      let rings = "";
      if (h.targeted_by_red) {
        rings += `<rect x="${x - 5}" y="${y - 5}" width="${w + 10}" height="${
          hBox + 10
        }" rx="11" fill="none" stroke="#ef4444" stroke-width="2.2"/>`;
      }
      if (h.targeted_by_blue) {
        rings += `<rect x="${x - 8}" y="${y - 8}" width="${w + 16}" height="${
          hBox + 16
        }" rx="13" fill="none" stroke="#3b82f6" stroke-width="2" stroke-dasharray="4 3"/>`;
      }
      if (isSelected) {
        rings += `<rect x="${x - 2.5}" y="${y - 2.5}" width="${w + 5}" height="${
          hBox + 5
        }" rx="9.5" fill="none" stroke="${nodeTextMain}" stroke-width="1.8"/>`;
      }

      const roleShort = hostRole(h)
        .replace("Poste Employé", "Employé")
        .replace("Poste Compromis Initial", "Entrée Red")
        .replace("Serveur Production Critique", "Prod Critique")
        .replace("Serveur Applicatif", "Serveur App.")
        .replace("Station Opérationnelle", "Station Op.")
        .replace("Contrôleur Défense", "Défense")
        .replace("Passerelle Production", "Passerelle");

      const decoyBadge =
        h.active_decoys > 0
          ? `<rect x="${x + w - 34}" y="${y + 6}" width="28" height="16" rx="4" fill="#2563eb"/>
             <text x="${x + w - 20}" y="${y + 17}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#ffffff">L:${h.active_decoys}</text>`
          : "";

      parts.push(`
        <g class="host-node" data-host="${escapeHtml(h.name)}" style="cursor:pointer;">
          ${rings}
          <rect x="${x}" y="${y}" width="${w}" height="${hBox}" rx="8" fill="${pal.fill}" stroke="${pal.stroke}" stroke-width="1.7"/>
          <circle cx="${x + 12}" cy="${y + 15}" r="4.2" fill="${pal.badge}"/>
          <text x="${x + 21}" y="${y + 18}" font-size="11.5" font-weight="700" fill="${nodeTextMain}">${escapeHtml(
            h.name
          )}</text>
          ${decoyBadge}
          <text x="${x + 10}" y="${y + 34}" font-size="10" fill="${nodeTextSub}">${escapeHtml(
            roleShort
          )}</text>
          <text x="${x + 10}" y="${y + 50}" font-size="9.5" font-weight="700" fill="${pal.badge}">${escapeHtml(
            statusText(h.status).toUpperCase()
          )}</text>
        </g>
      `);
    });

    svg.innerHTML = parts.join("");
    svg.querySelectorAll(".host-node").forEach((node) => {
      node.addEventListener("click", () => {
        state.selectedHost = node.getAttribute("data-host");
        renderTopology(state.snapshot);
        renderHostInspector(state.snapshot);
      });
    });
  }

  function renderHostInspector(snap) {
    const host = snap.hosts.find((h) => h.name === state.selectedHost) || snap.hosts[0];
    if (!host) return;
    state.selectedHost = host.name;

    const strip = document.getElementById("hostDetailStrip");
    const isManual = snap.config.blue_agent === "manual";
    const hostActions = snap.manual_actions.filter(
      (a) => a.target === host.name || a.category === "sleep"
    );
    const crit = criticalityBadge(host.criticality);

    const knownText =
      host.known_or_scanned > 0
        ? state.lang === "fr"
          ? "Scanné (1)"
          : "Scanned (1)"
        : host.known_or_scanned === 0
        ? state.lang === "fr"
          ? "Connu (0)"
          : "Known (0)"
        : state.lang === "fr"
        ? "Inconnu (-1)"
        : "Unknown (-1)";

    const yesStr = state.lang === "fr" ? "Oui" : "Yes";
    const noStr = state.lang === "fr" ? "Non" : "No";
    const accessSummary = `${host.user_access ? yesStr : noStr} / ${host.priv_access ? yesStr : noStr} / ${
      host.impacted ? yesStr : noStr
    }`;

    const actionButtonsHtml = hostActions
      .map(
        (act) => `
          <button
            type="button"
            class="btn ${isManual ? "btn-primary" : "btn-secondary"} btn-xs manual-act-btn"
            data-action-id="${act.id}"
            ${!act.enabled || snap.terminated ? "disabled" : ""}
          >${escapeHtml(act.label)}</button>
        `
      )
      .join("");

    strip.innerHTML = `
      <div class="inspector-header-row">
        <div>
          <div class="micro-label">${escapeHtml(
            state.lang === "fr" ? "INSPECTEUR MACHINE SÉLECTIONNÉE" : "SELECTED HOST INSPECTOR"
          )}</div>
          <div class="host-detail-title">${escapeHtml(hostRole(host))} <code>${escapeHtml(
      host.name
    )}</code></div>
        </div>
        <span class="mini-pill ${crit.cls}">${escapeHtml(crit.text)}</span>
      </div>

      <div class="inspector-section">
        <div class="micro-label">${escapeHtml(
          state.lang === "fr" ? "VÉRITÉ TERRAIN (SIMULATEUR)" : "GROUND TRUTH (SIMULATOR)"
        )}</div>
        <div class="host-detail-kv">
          <span>${state.lang === "fr" ? "Statut sécurité" : "Security Status"}</span>
          <strong>${escapeHtml(statusText(host.status))}</strong>
          <span>${state.lang === "fr" ? "Reconnaissance Red" : "Red Recon"}</span>
          <strong>${escapeHtml(knownText)}</strong>
          <span>${state.lang === "fr" ? "Accès (User / Root / Impact)" : "Access (User / Root / Impact)"}</span>
          <strong>${escapeHtml(accessSummary)}</strong>
        </div>
      </div>

      <div class="inspector-section">
        <div class="micro-label">${escapeHtml(
          state.lang === "fr" ? "TÉLÉMÉTRIE PERÇUE PAR L'IA" : "BLUE PARTIAL TELEMETRY"
        )}</div>
        <div class="host-detail-kv">
          <span>${state.lang === "fr" ? "Activité détectée" : "Activity Alert"}</span>
          <strong>[${host.blue_obs.activity.join(", ")}]</strong>
          <span>${state.lang === "fr" ? "Signal compromis" : "Safety Signal"}</span>
          <strong>[${host.blue_obs.safety.join(", ")}]</strong>
          <span>${state.lang === "fr" ? "Leurres (Actifs / Dispo)" : "Decoys (Active / Free)"}</span>
          <strong>${host.active_decoys} / ${host.remaining_decoys}</strong>
        </div>
      </div>

      <div class="inspector-section">
        <div class="micro-label">${escapeHtml(
          isManual
            ? state.lang === "fr"
              ? "CONTRÔLE MANUEL : CHOISIR UNE ACTION"
              : "MANUAL CONTROL: PICK ACTION"
            : state.lang === "fr"
            ? "INTERVENTION DIRECTE (PAS +1)"
            : "DIRECT OVERRIDE (STEP +1)"
        )}</div>
        <div class="manual-btn-grid">${actionButtonsHtml}</div>
      </div>
    `;

    strip.querySelectorAll(".manual-act-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const actionId = Number(btn.getAttribute("data-action-id"));
        await executeManualStep(actionId);
      });
    });
  }

  function renderMiniFeed(snap) {
    const wrap = document.getElementById("liveMiniFeed");
    const badge = document.getElementById("feedTabBadge");
    const events = snap.events || [];
    badge.textContent = String(snap.step);

    if (events.length === 0) {
      wrap.innerHTML = `<div class="incident-empty" style="padding:18px 10px; font-size:12px;">${escapeHtml(
        state.lang === "fr"
          ? "En attente du premier pas de simulation."
          : "Waiting for first simulation step."
      )}</div>`;
      return;
    }

    wrap.innerHTML = events
      .slice(0, 4)
      .map((ev) => {
        const opText = ev.opserver_impacted
          ? state.lang === "fr"
            ? "OpServ IMPACTÉ"
            : "OpServ DOWN"
          : "OpServ OK";
        return `
          <div class="mini-feed-row${ev.opserver_impacted ? " is-critical" : ""}">
            <div class="mini-feed-top">
              <span class="incident-step-pill">#${ev.step}</span>
              <span class="incident-meta">Reward ${ev.step_reward.toFixed(2)} | ${opText}</span>
            </div>
            <div class="mini-feed-actions">
              <span class="incident-actor-red">Red: ${escapeHtml(ev.red_action)}</span>
              <span class="incident-actor-blue">Blue: ${escapeHtml(ev.blue_action)}</span>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function computeNiceTicks(rawMin, rawMax, fixedMin, fixedMax) {
    if (fixedMin !== null && fixedMax !== null) {
      const count = 4;
      const ticks = [];
      for (let i = 0; i <= count; i += 1) {
        ticks.push(fixedMin + (i * (fixedMax - fixedMin)) / count);
      }
      return { minY: fixedMin, maxY: fixedMax, ticks };
    }

    const span = Math.max(1, rawMax - rawMin);
    const roughStep = span / 4;
    const pow10 = Math.pow(10, Math.floor(Math.log10(roughStep)));
    const bases = [1, 2, 2.5, 5, 10];
    let step = 10 * pow10;
    for (const b of bases) {
      if (b * pow10 >= roughStep) {
        step = b * pow10;
        break;
      }
    }
    const minY = fixedMin !== null ? fixedMin : Math.floor(rawMin / step) * step;
    const maxY = fixedMax !== null ? fixedMax : Math.ceil(rawMax / step) * step;
    const ticks = [];
    for (let v = minY; v <= maxY + step * 0.001; v += step) {
      ticks.push(Math.round(v * 1000) / 1000);
    }
    return { minY, maxY, ticks };
  }

  function renderAreaChart({
    svgId,
    tooltipId,
    history,
    refHistory,
    valueKey,
    yFixedMin,
    yFixedMax,
    color,
    fillId,
    showImpactBands,
    valueFormatter,
  }) {
    const svg = document.getElementById(svgId);
    const tooltip = document.getElementById(tooltipId);
    const w = 480;
    const h = 230;
    const pad = { l: 50, r: 16, t: 16, b: 30 };
    const iw = w - pad.l - pad.r;
    const ih = h - pad.t - pad.b;

    const gridColor = cssVar("--chart-grid") || "#1e293b";
    const labelColor = cssVar("--text-muted") || "#94a3b8";

    const maxStep = Math.max(1, history[history.length - 1].step);
    const mainVals = history.map((d) => Number(d[valueKey]));
    const refSlice =
      state.showReference && refHistory ? refHistory.slice(0, history.length) : [];
    const refVals = refSlice.map((d) => Number(d[valueKey]));

    let rawMin = yFixedMin !== null ? yFixedMin : Math.min(0, ...mainVals, ...refVals);
    let rawMax = yFixedMax !== null ? yFixedMax : Math.max(0, ...mainVals, ...refVals);
    if (Math.abs(rawMax - rawMin) < 1e-6) {
      rawMin -= 10;
    }

    const { minY, maxY, ticks } = computeNiceTicks(rawMin, rawMax, yFixedMin, yFixedMax);
    const sx = (stepVal) => pad.l + (stepVal / maxStep) * iw;
    const sy = (val) => pad.t + ((maxY - val) / Math.max(1e-6, maxY - minY)) * ih;

    const gridLines = ticks
      .map((val) => {
        const gy = sy(val);
        return `
          <line x1="${pad.l}" y1="${gy.toFixed(1)}" x2="${w - pad.r}" y2="${gy.toFixed(
          1
        )}" stroke="${gridColor}" stroke-dasharray="3 3"/>
          <text x="${pad.l - 7}" y="${(gy + 3.5).toFixed(
          1
        )}" text-anchor="end" font-size="10" fill="${labelColor}">${Number(val).toFixed(0)}</text>
        `;
      })
      .join("");

    let impactMarkup = "";
    if (showImpactBands) {
      impactMarkup = history
        .filter((d) => d.opserver_impacted)
        .map((d) => {
          const x0 = sx(Math.max(0, d.step - 0.5));
          const bw = Math.max(2.5, iw / maxStep);
          return `<rect x="${x0.toFixed(1)}" y="${pad.t}" width="${bw.toFixed(
            1
          )}" height="${ih}" fill="rgba(239, 68, 68, 0.22)"/>`;
        })
        .join("");
    }

    let refLineMarkup = "";
    if (refSlice.length > 1) {
      const refPts = refSlice
        .map((d) => `${sx(d.step).toFixed(1)},${sy(Number(d[valueKey])).toFixed(1)}`)
        .join(" ");
      refLineMarkup = `<polyline fill="none" stroke="#94a3b8" stroke-width="1.7" stroke-dasharray="5 4" points="${refPts}"/>`;
    }

    const mainPts = history.map((d) => [sx(d.step), sy(Number(d[valueKey]))]);
    const polylinePts = mainPts.map(([px, py]) => `${px.toFixed(1)},${py.toFixed(1)}`).join(" ");
    const baseY = sy(minY);
    const areaPts = `${pad.l},${baseY.toFixed(1)} ${polylinePts} ${mainPts[
      mainPts.length - 1
    ][0].toFixed(1)},${baseY.toFixed(1)}`;
    const lastPt = mainPts[mainPts.length - 1];

    svg.innerHTML = `
      <defs>
        <linearGradient id="${fillId}" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="${color}" stop-opacity="0.32"/>
          <stop offset="100%" stop-color="${color}" stop-opacity="0.02"/>
        </linearGradient>
      </defs>
      ${gridLines}
      ${impactMarkup}
      ${refLineMarkup}
      <polygon points="${areaPts}" fill="url(#${fillId})"/>
      <polyline fill="none" stroke="${color}" stroke-width="2.3" points="${polylinePts}"/>
      <circle cx="${lastPt[0].toFixed(1)}" cy="${lastPt[1].toFixed(1)}" r="3.6" fill="${color}"/>
      <line id="${svgId}-cross" x1="0" y1="${pad.t}" x2="0" y2="${
      pad.t + ih
    }" stroke="${labelColor}" stroke-width="1" stroke-dasharray="3 3" visibility="hidden"/>
      <circle id="${svgId}-hover-dot" cx="0" cy="0" r="4.5" fill="${color}" stroke="#ffffff" stroke-width="1.5" visibility="hidden"/>
      <text x="${pad.l}" y="${h - 8}" font-size="10" fill="${labelColor}">t = 0</text>
      <text x="${w - pad.r}" y="${h - 8}" text-anchor="end" font-size="10" fill="${labelColor}">t = ${maxStep}</text>
      <rect x="${pad.l}" y="${pad.t}" width="${iw}" height="${ih}" fill="transparent" class="chart-hitbox"/>
    `;

    const hitbox = svg.querySelector(".chart-hitbox");
    const cross = svg.querySelector(`#${svgId}-cross`);
    const hoverDot = svg.querySelector(`#${svgId}-hover-dot`);
    hitbox.addEventListener("mousemove", (evt) => {
      const rect = svg.getBoundingClientRect();
      const relX = ((evt.clientX - rect.left) / rect.width) * w;
      const frac = Math.max(0, Math.min(1, (relX - pad.l) / iw));
      const idx = Math.min(history.length - 1, Math.max(0, Math.round(frac * (history.length - 1))));
      const pt = history[idx];
      const refPt = refSlice[idx];
      const cx = sx(pt.step);
      const cy = sy(Number(pt[valueKey]));
      cross.setAttribute("x1", cx.toFixed(1));
      cross.setAttribute("x2", cx.toFixed(1));
      cross.setAttribute("visibility", "visible");
      hoverDot.setAttribute("cx", cx.toFixed(1));
      hoverDot.setAttribute("cy", cy.toFixed(1));
      hoverDot.setAttribute("visibility", "visible");

      const refHtml = refPt
        ? `<div>${state.lang === "fr" ? "Sans IA" : "No-AI"} : <strong>${valueFormatter(
            refPt[valueKey]
          )}</strong></div>`
        : "";
      tooltip.innerHTML = `
        <div><strong>${state.lang === "fr" ? "Pas" : "Step"} ${pt.step}</strong></div>
        <div>${state.lang === "fr" ? "Actif" : "Active"} : <strong>${valueFormatter(
        pt[valueKey]
      )}</strong></div>
        ${refHtml}
      `;
      tooltip.style.left = `${Math.min(rect.width - 135, Math.max(8, evt.clientX - rect.left + 12))}px`;
      tooltip.style.top = `${Math.max(8, evt.clientY - rect.top - 48)}px`;
      tooltip.classList.remove("hidden");
    });

    hitbox.addEventListener("mouseleave", () => {
      cross.setAttribute("visibility", "hidden");
      hoverDot.setAttribute("visibility", "hidden");
      tooltip.classList.add("hidden");
    });
  }

  function renderStrategyBars(snap) {
    const wrap = document.getElementById("actionDistBars");
    const order = ["decoy", "restore", "remove", "analyse", "sleep"];
    wrap.innerHTML = order
      .map((cat) => {
        const meta = ACTION_META[cat];
        const pct = (snap.action_distribution[cat] || 0) * 100;
        const cnt = snap.action_counts[cat] || 0;
        const label = state.lang === "fr" ? meta.fr : meta.en;
        const desc = state.lang === "fr" ? meta.desc_fr : meta.desc_en;
        return `
          <div class="strategy-bar-card">
            <div class="strategy-bar-head">
              <span class="strategy-bar-name">${escapeHtml(label)}</span>
              <span class="strategy-bar-pct">${pct.toFixed(1)}%</span>
            </div>
            <div class="strategy-bar-track">
              <div class="strategy-bar-fill" style="width:${pct.toFixed(1)}%; background:${meta.color};"></div>
            </div>
            <div class="strategy-bar-desc">${escapeHtml(desc)} (${cnt})</div>
          </div>
        `;
      })
      .join("");
  }

  function renderIncidentFeed(snap) {
    const list = document.getElementById("incidentFeedList");
    const countMeta = document.getElementById("feedCountMeta");
    const allEvents = snap.events || [];

    const filtered = allEvents.filter((ev) => {
      if (state.feedFilter === "critical") return Boolean(ev.opserver_impacted);
      if (state.feedFilter === "actions") {
        return ev.blue_category === "restore" || ev.blue_category === "decoy";
      }
      return true;
    });

    countMeta.textContent =
      state.lang === "fr"
        ? `${filtered.length} événement(s) affiché(s) sur ${snap.step} pas simulés`
        : `${filtered.length} event(s) shown across ${snap.step} simulated steps`;

    if (filtered.length === 0) {
      list.innerHTML = `<div class="incident-empty">${escapeHtml(
        allEvents.length === 0
          ? state.lang === "fr"
            ? "Aucun événement pour l'instant. Lancez la simulation pour suivre l'attaque et la riposte en direct."
            : "No events yet. Start the simulation to track attacks and defense live."
          : state.lang === "fr"
          ? "Aucun événement ne correspond au filtre sélectionné."
          : "No events match the selected filter."
      )}</div>`;
      return;
    }

    list.innerHTML = filtered
      .map((ev) => {
        const redText = translateRedEvent(ev, snap.hosts);
        const blueText = translateBlueEvent(ev, snap.hosts);
        const opPill = ev.opserver_impacted
          ? `<span class="mini-pill mini-pill-danger">${
              state.lang === "fr" ? "OpServ IMPACTÉ" : "OpServ DOWN"
            }</span>`
          : `<span class="mini-pill mini-pill-ok">OpServ OK</span>`;
        return `
          <article class="incident-item${ev.opserver_impacted ? " incident-critical" : ""}">
            <div class="incident-head">
              <span class="incident-step-pill">#${ev.step}</span>
              <div class="incident-meta">
                <span>Reward ${ev.step_reward.toFixed(2)}</span>
                <span>Comp. ${ev.compromised_hosts}</span>
                ${opPill}
              </div>
            </div>
            <div class="incident-line">
              <span><strong class="incident-actor-red">Red</strong> ${escapeHtml(redText)}</span>
              <code>${escapeHtml(ev.red_action)}</code>
            </div>
            <div class="incident-line">
              <span><strong class="incident-actor-blue">Blue</strong> ${escapeHtml(blueText)}</span>
              <code>${escapeHtml(ev.blue_action)}</code>
            </div>
          </article>
        `;
      })
      .join("");
  }

  function renderSnapshot(snap) {
    state.snapshot = snap;
    renderVerdictAndControls(snap);
    renderKpis(snap);
    renderTopology(snap);
    renderHostInspector(snap);
    renderMiniFeed(snap);

    const refHist = snap.reference_baseline ? snap.reference_baseline.history : null;
    renderAreaChart({
      svgId: "rewardChartSvg",
      tooltipId: "rewardTooltip",
      history: snap.history,
      refHistory: refHist,
      valueKey: "cumulative_reward",
      yFixedMin: null,
      yFixedMax: 0,
      color: "#3b82f6",
      fillId: "gradRewardBlue",
      showImpactBands: false,
      valueFormatter: (v) => Number(v).toFixed(2),
    });

    renderAreaChart({
      svgId: "securityChartSvg",
      tooltipId: "securityTooltip",
      history: snap.history,
      refHistory: refHist,
      valueKey: "compromised_hosts",
      yFixedMin: 0,
      yFixedMax: snap.max_compromisable_hosts,
      color: "#f97316",
      fillId: "gradCompOrange",
      showImpactBands: true,
      valueFormatter: (v) => `${Number(v)} / ${snap.max_compromisable_hosts}`,
    });

    renderStrategyBars(snap);
    renderIncidentFeed(snap);
  }

  async function executeSingleStep() {
    if (state.busy || !state.snapshot || state.snapshot.terminated) {
      return false;
    }
    state.busy = true;
    try {
      const snap = await apiPost("/api/step", {});
      renderSnapshot(snap);
      if (snap.terminated) {
        stopPlayback();
        renderVerdictAndControls(snap);
      }
      return !snap.terminated;
    } catch (err) {
      stopPlayback();
      showError(err.message);
      return false;
    } finally {
      state.busy = false;
    }
  }

  async function executeManualStep(actionId) {
    stopPlayback();
    if (state.busy) return;
    state.busy = true;
    showError("");
    try {
      const snap = await apiPost("/api/step", { manual_action: actionId });
      renderSnapshot(snap);
    } catch (err) {
      showError(err.message);
    } finally {
      state.busy = false;
    }
  }

  async function playbackTick() {
    if (!state.playing) return;
    const keepGoing = await executeSingleStep();
    if (keepGoing && state.playing) {
      const delayMs = Number(document.getElementById("speedSelect").value) || 350;
      state.timerId = setTimeout(playbackTick, delayMs);
    }
  }

  function renderExecutiveInsights(res) {
    const grid = document.getElementById("executiveInsightsGrid");
    const findTable = (id) => (res.tables || []).find((tb) => tb.id === id);

    const ppoBase = findTable("ppo_bline_summary.csv");
    const baselines = findTable("baselines_summary.csv");
    const sweep = findTable("cost_sweep_summary.csv");
    const gen = findTable("generalization_summary.csv");

    const ppoRow = ppoBase && ppoBase.rows ? ppoBase.rows[0] : null;
    const sleepRow =
      baselines && baselines.rows
        ? baselines.rows.find((r) => r.red_agent === "bline" && r.agent === "sleep")
        : null;
    const reactRestoreRow =
      baselines && baselines.rows
        ? baselines.rows.find((r) => r.red_agent === "bline" && r.agent === "rule_react_restore")
        : null;
    const sweep0 =
      sweep && sweep.rows
        ? sweep.rows.find((r) => Number(r.restore_cost) === 0 && r.agent === "ppo")
        : null;
    const sweep4 =
      sweep && sweep.rows
        ? sweep.rows.find((r) => Number(r.restore_cost) === 4 && r.agent === "ppo")
        : null;
    const genMeander =
      gen && gen.rows
        ? gen.rows.find((r) => r.red_agent === "meander" && r.agent === "ppo")
        : null;

    const availPpo = ppoRow ? (Number(ppoRow.service_availability_mean) * 100).toFixed(1) : "99.8";
    const availSleep = sleepRow
      ? (Number(sleepRow.service_availability_mean) * 100).toFixed(1)
      : "14.4";
    const restPpo = ppoRow ? Number(ppoRow.restore_count_mean).toFixed(1) : "22.6";
    const restRule = reactRestoreRow
      ? Number(reactRestoreRow.restore_count_mean).toFixed(1)
      : "43.1";
    const restC0 = sweep0 ? (Number(sweep0.action_restore_frac_mean) * 100).toFixed(1) : "53.2";
    const restC4 = sweep4 ? (Number(sweep4.action_restore_frac_mean) * 100).toFixed(1) : "8.0";
    const decoyC4 = sweep4 ? (Number(sweep4.action_decoy_frac_mean) * 100).toFixed(1) : "65.6";
    const availMeander = genMeander
      ? (Number(genMeander.service_availability_mean) * 100).toFixed(1)
      : "90.1";

    const cards =
      state.lang === "fr"
        ? [
            {
              value: `${availPpo}%`,
              title: "Disponibilité OpServ (PPO)",
              sub: `Contre seulement ${availSleep}% sans défense face à B-Line (500 épisodes).`,
            },
            {
              value: `${restPpo} vs ${restRule}`,
              title: "Restaurations divisées par ~2",
              sub: "PPO intervient moins brutalement qu'une règle fixe à disponibilité équivalente.",
            },
            {
              value: `${restC0}% -> ${restC4}%`,
              title: "Adaptation économique (Coût x4)",
              sub: `Moins de restaurations, remplacées par ${decoyC4}% de leurres défensifs.`,
            },
            {
              value: `${availMeander}%`,
              title: "Généralisation zero-shot (Meander)",
              sub: "Identifie les limites de transfert face à une attaque jamais vue en entraînement.",
            },
          ]
        : [
            {
              value: `${availPpo}%`,
              title: "Critical Server Uptime (PPO)",
              sub: `Compared to ${availSleep}% without defense against B-Line (500 episodes).`,
            },
            {
              value: `${restPpo} vs ${restRule}`,
              title: "Nearly 2x Fewer Restores",
              sub: "PPO avoids unnecessary service resets relative to reactive rules.",
            },
            {
              value: `${restC0}% -> ${restC4}%`,
              title: "Cost-Aware Strategy Shift (x4)",
              sub: `Replaces costly restores with ${decoyC4}% proactive decoys.`,
            },
            {
              value: `${availMeander}%`,
              title: "Zero-Shot Unseen Attack (Meander)",
              sub: "Reveals robustness gap when tested out-of-distribution.",
            },
          ];

    grid.innerHTML = cards
      .map(
        (c) => `
          <article class="surface insight-card">
            <div class="insight-value">${escapeHtml(c.value)}</div>
            <div class="insight-title">${escapeHtml(c.title)}</div>
            <div class="insight-sub">${escapeHtml(c.sub)}</div>
          </article>
        `
      )
      .join("");
  }

  function formatCuratedCell(row, key) {
    const val = row[key];
    if (val === undefined || val === null || val === "") return "-";
    if (key.includes("availability")) {
      return `${(Number(val) * 100).toFixed(1)}%`;
    }
    if (key.includes("_frac_") || (key.endsWith("_mean") && key.includes("restore_mean"))) {
      return Number(val).toFixed(2);
    }
    const num = Number(val);
    if (!Number.isNaN(num) && (key.includes("mean") || key.includes("reward") || key.includes("cost"))) {
      return num.toFixed(2);
    }
    return String(val);
  }

  function cellSemanticClass(row, key) {
    if (!key.includes("availability")) return "";
    const pct = Number(row[key]) * 100;
    if (Number.isNaN(pct)) return "";
    if (pct >= 98) return "cell-good";
    if (pct >= 80) return "cell-warn";
    return "cell-bad";
  }

  function renderBenchmarkResults() {
    const res = state.results;
    if (!res) return;

    renderExecutiveInsights(res);

    const figGrid = document.getElementById("figuresGrid");
    if (!res.figures || res.figures.length === 0) {
      figGrid.innerHTML = `<div style="padding:16px;">Aucune figure trouvée dans results/figures/.</div>`;
    } else {
      figGrid.innerHTML = res.figures
        .map(
          (fig, idx) => `
            <article class="figure-card" data-fig-idx="${idx}" tabindex="0" role="button">
              <div class="figure-head">
                <div>
                  <h4>${escapeHtml(fig.title)}</h4>
                  <p class="block-sub">${escapeHtml(fig.caption)}</p>
                </div>
                <span class="mini-pill mini-pill-muted">${
                  state.lang === "fr" ? "Agrandir" : "Zoom"
                }</span>
              </div>
              <img src="${escapeHtml(fig.url)}" alt="${escapeHtml(fig.title)}" loading="lazy">
            </article>
          `
        )
        .join("");

      figGrid.querySelectorAll(".figure-card").forEach((card) => {
        const open = () => {
          const idx = Number(card.getAttribute("data-fig-idx"));
          if (res.figures[idx]) openFigureModal(res.figures[idx]);
        };
        card.addEventListener("click", open);
        card.addEventListener("keydown", (evt) => {
          if (evt.key === "Enter" || evt.key === " ") {
            evt.preventDefault();
            open();
          }
        });
      });
    }

    const selectorRow = document.getElementById("tableSelectorRow");
    const tableWrap = document.getElementById("benchmarkTableWrap");
    if (!res.tables || res.tables.length === 0) {
      selectorRow.innerHTML = "";
      tableWrap.innerHTML = `<div style="padding:16px;">Aucun tableau trouvé dans results/tables/.</div>`;
      return;
    }

    if (!state.activeTableId || !res.tables.some((tb) => tb.id === state.activeTableId)) {
      state.activeTableId = res.tables[0].id;
    }

    selectorRow.innerHTML = res.tables
      .map(
        (tb) => `
          <button
            type="button"
            class="chip-btn${tb.id === state.activeTableId ? " active" : ""}"
            data-table-id="${escapeHtml(tb.id)}"
          >${escapeHtml(tb.title)}</button>
        `
      )
      .join("");

    selectorRow.querySelectorAll(".chip-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeTableId = btn.getAttribute("data-table-id");
        renderBenchmarkResults();
      });
    });

    const activeTable = res.tables.find((tb) => tb.id === state.activeTableId);
    if (!activeTable) return;

    const curatedColumns = [
      { key: "red_agent", label: state.lang === "fr" ? "Attaquant" : "Attacker" },
      { key: "agent", label: state.lang === "fr" ? "Défenseur" : "Defender" },
      { key: "restore_cost", label: state.lang === "fr" ? "Coût Restore" : "Restore Cost" },
      { key: "n_episodes", label: state.lang === "fr" ? "Épisodes" : "Episodes" },
      {
        key: "service_availability_mean",
        label: state.lang === "fr" ? "Disponibilité OpServ" : "OpServ Uptime",
      },
      {
        key: "mean_compromised_hosts_mean",
        label: state.lang === "fr" ? "Hôtes compromis" : "Compromised Hosts",
      },
      { key: "restore_count_mean", label: state.lang === "fr" ? "Restores / ép." : "Restores / ep" },
      { key: "cumulative_reward_mean", label: state.lang === "fr" ? "Score moyen" : "Mean Score" },
    ];

    let colsToShow;
    if (state.showRawStats) {
      colsToShow = activeTable.columns.map((c) => ({ key: c, label: c }));
    } else {
      const presentCurated = curatedColumns.filter((c) => activeTable.columns.includes(c.key));
      colsToShow =
        presentCurated.length >= 3
          ? presentCurated
          : activeTable.columns.map((c) => ({ key: c, label: c }));
    }

    const thead = colsToShow.map((c) => `<th>${escapeHtml(c.label)}</th>`).join("");
    const tbody = activeTable.rows
      .map(
        (row) =>
          `<tr>${colsToShow
            .map((col) => {
              const cls = state.showRawStats ? "" : cellSemanticClass(row, col.key);
              const val = state.showRawStats ? row[col.key] ?? "" : formatCuratedCell(row, col.key);
              return `<td class="${cls}">${escapeHtml(val)}</td>`;
            })
            .join("")}</tr>`
      )
      .join("");

    tableWrap.innerHTML = `<table class="data-table"><thead><tr>${thead}</tr></thead><tbody>${tbody}</tbody></table>`;
  }

  function wireEvents() {
    document.querySelectorAll(".nav-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        switchMainTab(btn.getAttribute("data-tab"));
      });
    });

    document.querySelectorAll(".sub-pill").forEach((btn) => {
      btn.addEventListener("click", () => {
        switchSubTab(btn.getAttribute("data-subtab"));
      });
    });

    document.getElementById("openFullFeedBtn").addEventListener("click", () => {
      switchSubTab("feed");
    });

    document.querySelectorAll("#feedFilterRow .chip-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.feedFilter = btn.getAttribute("data-feed-filter") || "all";
        document.querySelectorAll("#feedFilterRow .chip-btn").forEach((b) => {
          b.classList.toggle("active", b === btn);
        });
        if (state.snapshot) renderIncidentFeed(state.snapshot);
      });
    });

    document.getElementById("themeToggle").addEventListener("click", () => {
      applyTheme(state.theme === "dark" ? "light" : "dark");
    });

    document.getElementById("langToggle").addEventListener("click", () => {
      state.lang = state.lang === "fr" ? "en" : "fr";
      applyTranslations();
    });

    document.getElementById("openDrawerBtn").addEventListener("click", openDrawer);
    document.getElementById("closeDrawerBtn").addEventListener("click", closeDrawer);
    document.getElementById("drawerBackdrop").addEventListener("click", closeDrawer);
    document.getElementById("closeFigureModalBtn").addEventListener("click", closeFigureModal);
    document.getElementById("figureModalBackdrop").addEventListener("click", closeFigureModal);
    document.addEventListener("keydown", (evt) => {
      if (evt.key === "Escape") {
        closeDrawer();
        closeFigureModal();
      }
    });

    document.getElementById("showRefToggle").addEventListener("change", (evt) => {
      state.showReference = Boolean(evt.target.checked);
      if (state.snapshot) renderSnapshot(state.snapshot);
    });

    document.getElementById("rawStatsToggle").addEventListener("change", (evt) => {
      state.showRawStats = Boolean(evt.target.checked);
      renderBenchmarkResults();
    });

    document.getElementById("blueAgentSelect").addEventListener("change", toggleConditionalGroups);
    document.getElementById("blueCheckpointSelect").addEventListener("change", updateCheckpointHint);
    document.getElementById("redAgentSelect").addEventListener("change", toggleConditionalGroups);
    document.getElementById("restoreCostInput").addEventListener("input", syncPresetHighlight);

    document.getElementById("randomSeedBtn").addEventListener("click", () => {
      document.getElementById("seedInput").value = String(Math.floor(Math.random() * 10000));
    });

    document.getElementById("configForm").addEventListener("submit", async (evt) => {
      evt.preventDefault();
      stopPlayback();
      showError("");
      const applyBtn = document.getElementById("applyConfigBtn");
      applyBtn.disabled = true;
      try {
        const blueAgent = document.getElementById("blueAgentSelect").value;
        const redAgent = document.getElementById("redAgentSelect").value;
        const payload = {
          blue_agent: blueAgent,
          checkpoint_path:
            blueAgent === "ppo" ? document.getElementById("blueCheckpointSelect").value : null,
          red_agent: redAgent,
          attacker_checkpoint:
            redAgent === "ppo_attacker"
              ? document.getElementById("redCheckpointSelect").value
              : null,
          restore_cost: Number(document.getElementById("restoreCostInput").value),
          episode_length: Number(document.getElementById("horizonInput").value),
          remove_bugs: document.getElementById("removeBugsCheck").checked,
          seed: Number(document.getElementById("seedInput").value),
          deterministic: document.getElementById("deterministicCheck").checked,
        };
        const snap = await apiPost("/api/configure", payload);
        state.activePresetId = detectMatchingPreset(snap.config);
        renderPresets();
        renderSnapshot(snap);
        closeDrawer();
      } catch (err) {
        showError(err.message);
      } finally {
        applyBtn.disabled = false;
      }
    });

    document.getElementById("playPauseBtn").addEventListener("click", () => {
      if (!state.snapshot || state.snapshot.terminated) return;
      if (state.playing) {
        stopPlayback();
        renderVerdictAndControls(state.snapshot);
      } else {
        showError("");
        state.playing = true;
        renderVerdictAndControls(state.snapshot);
        playbackTick();
      }
    });

    document.getElementById("stepBtn").addEventListener("click", async () => {
      stopPlayback();
      showError("");
      await executeSingleStep();
    });

    document.getElementById("finishBtn").addEventListener("click", async () => {
      stopPlayback();
      if (!state.snapshot || state.snapshot.terminated || state.busy) return;
      state.busy = true;
      showError("");
      try {
        const remaining = Math.max(1, state.snapshot.episode_length - state.snapshot.step);
        const snap = await apiPost("/api/step", { steps: remaining });
        renderSnapshot(snap);
      } catch (err) {
        showError(err.message);
      } finally {
        state.busy = false;
      }
    });

    document.getElementById("resetBtn").addEventListener("click", async () => {
      stopPlayback();
      showError("");
      try {
        const seedVal = Number(document.getElementById("seedInput").value);
        const snap = await apiPost("/api/reset", { seed: seedVal });
        renderSnapshot(snap);
      } catch (err) {
        showError(err.message);
      }
    });
  }

  async function init() {
    const params = new URLSearchParams(window.location.search);
    const paramLang = params.get("lang");
    const paramTheme = params.get("theme");
    const savedLang = safeReadStorage("cybershield_lang");
    const savedTheme = safeReadStorage("cybershield_theme");

    state.lang = paramLang === "en" || paramLang === "fr" ? paramLang : savedLang === "en" ? "en" : "fr";
    const initialTheme =
      paramTheme === "light" || paramTheme === "dark"
        ? paramTheme
        : savedTheme === "light"
        ? "light"
        : "dark";

    wireEvents();
    applyTheme(initialTheme);

    try {
      const [options, snapshot] = await Promise.all([apiGet("/api/options"), apiGet("/api/state")]);
      state.options = options;
      renderOptions();
      renderSnapshot(snapshot);
      applyTranslations();

      const paramSub = params.get("subtab");
      if (paramSub && ["network", "charts", "feed"].includes(paramSub)) {
        switchSubTab(paramSub);
      }
      const paramTab = params.get("tab");
      if (paramTab && ["live", "results", "reference"].includes(paramTab)) {
        await switchMainTab(paramTab);
      }
    } catch (err) {
      showError(`Erreur d'initialisation : ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
