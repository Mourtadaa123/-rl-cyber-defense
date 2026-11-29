(function () {
  "use strict";

  const HOST_COORDS = {
    user0: { x: 135, y: 74 },
    user1: { x: 75, y: 170 },
    user2: { x: 195, y: 170 },
    user3: { x: 75, y: 280 },
    user4: { x: 195, y: 280 },
    def: { x: 410, y: 74 },
    ent0: { x: 350, y: 170 },
    ent1: { x: 350, y: 280 },
    ent2: { x: 472, y: 224 },
    ophost0: { x: 632, y: 92 },
    ophost1: { x: 632, y: 186 },
    ophost2: { x: 632, y: 280 },
    opserv: { x: 746, y: 224 },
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

  const STATUS_COLORS = {
    clean: { fill: "#f0fdf4", stroke: "#16a34a", badge: "#15803d" },
    known: { fill: "#f8fafc", stroke: "#64748b", badge: "#475569" },
    scanned: { fill: "#fffbeb", stroke: "#d97706", badge: "#b45309" },
    compromised: { fill: "#fff7ed", stroke: "#ea580c", badge: "#c2410c" },
    privileged: { fill: "#fef2f2", stroke: "#dc2626", badge: "#b91c1c" },
    impacted: { fill: "#fee2e2", stroke: "#7f1d1d", badge: "#7f1d1d" },
  };

  const ACTION_COLORS = {
    restore: "#dc2626",
    decoy: "#2563eb",
    remove: "#d97706",
    analyse: "#0891b2",
    sleep: "#64748b",
  };

  const I18N = {
    fr: {
      brandSubtitle: "Simulation autonome CAGE 2 en temps réel",
      tabLive: "Simulation temps réel",
      tabResults: "Résultats Benchmark",
      tabReference: "Modèle & Règles",
      statusReady: "Prêt",
      statusRunning: "Lecture",
      statusPaused: "En pause",
      statusDone: "Terminé",
      statusAlert: "OpServer impacté",
      cfgTitle: "Paramètres de simulation",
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
      btnApply: "Appliquer & Réinitialiser",
      lblActiveConfig: "Configuration active",
      btnPlay: "Lecture",
      btnPause: "Pause",
      btnStep: "Pas +1",
      btnFinish: "Finir épisode",
      btnReset: "Réinitialiser",
      lblSpeed: "Vitesse",
      lblStep: "Pas",
      kpiReward: "Reward cumulé Blue",
      kpiAvail: "Disponibilité OpServer",
      kpiCompromised: "Hôtes compromis",
      kpiRestores: "Restaurations",
      kpiFirstComp: "1er compromis",
      topoTitle: "Topologie réseau CAGE 2 (13 hôtes / 3 sous-réseaux)",
      topoCaption: "Cliquez sur un hôte pour inspecter son état réel vs l'observation Blue.",
      stClean: "Sain",
      stScanned: "Scanné",
      stCompromised: "Accès User",
      stPrivileged: "Privilégié (Root)",
      stImpacted: "Impacté",
      stDecoy: "Leurre actif",
      stRedTarget: "Cible Red",
      stBlueTarget: "Cible Blue",
      inspTitle: "Inspecteur d'hôte",
      chartRewardTitle: "Reward cumulé & pas courant",
      chartSecTitle: "Hôtes compromis & disponibilité",
      chartActionTitle: "Distribution des actions Blue",
      logTitle: "Journal des actions temps réel",
      colStep: "Pas",
      colRed: "Action Red",
      colBlue: "Action Blue",
      colStepRew: "Reward pas",
      colCumRew: "Cumul",
      colComp: "Compromis",
      colOpServ: "OpServer",
      resHeading: "Résultats expérimentaux reproductibles (Multi-Seeds)",
      resSubheading:
        "Figures et tableaux générés par le pipeline d'évaluation (5 seeds PPO, sweep restore_cost, généralisation RQ2).",
      tablesHeading: "Tableaux récapitulatifs (CSV)",
      operational: "Opérationnel",
      impacted: "Impacté",
      none: "Aucun",
      waiting: "En attente",
      manualHint: "Mode manuel actif : cliquez une action pour avancer d'un pas.",
      autoHint: "Action manuelle directe (remplace la politique sur 1 pas) :",
      realStateTitle: "État réel du simulateur",
      blueObsTitle: "Observation partielle Blue",
      actionsTitle: "Actions sur l'hôte",
    },
    en: {
      brandSubtitle: "Real-time autonomous CAGE 2 simulation",
      tabLive: "Live Simulation",
      tabResults: "Benchmark Results",
      tabReference: "Model & Rules",
      statusReady: "Ready",
      statusRunning: "Running",
      statusPaused: "Paused",
      statusDone: "Completed",
      statusAlert: "OpServer Impacted",
      cfgTitle: "Simulation Parameters",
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
      btnApply: "Apply & Reset",
      lblActiveConfig: "Active Configuration",
      btnPlay: "Play",
      btnPause: "Pause",
      btnStep: "Step +1",
      btnFinish: "Finish Episode",
      btnReset: "Reset",
      lblSpeed: "Speed",
      lblStep: "Step",
      kpiReward: "Cumulative Blue Reward",
      kpiAvail: "OpServer Availability",
      kpiCompromised: "Compromised Hosts",
      kpiRestores: "Restores Executed",
      kpiFirstComp: "1st Compromise",
      topoTitle: "CAGE 2 Network Topology (13 hosts / 3 subnets)",
      topoCaption: "Click any host to inspect ground-truth state vs. partial Blue observation.",
      stClean: "Clean",
      stScanned: "Scanned",
      stCompromised: "User Access",
      stPrivileged: "Privileged (Root)",
      stImpacted: "Impacted",
      stDecoy: "Active Decoy",
      stRedTarget: "Red Target",
      stBlueTarget: "Blue Target",
      inspTitle: "Host Inspector",
      chartRewardTitle: "Cumulative & Per-Step Reward",
      chartSecTitle: "Compromised Hosts & Availability",
      chartActionTitle: "Blue Action Distribution",
      logTitle: "Real-Time Action Timeline",
      colStep: "Step",
      colRed: "Red Action",
      colBlue: "Blue Action",
      colStepRew: "Step Reward",
      colCumRew: "Cumulative",
      colComp: "Compromised",
      colOpServ: "OpServer",
      resHeading: "Reproducible Benchmark Results (Multi-Seed)",
      resSubheading:
        "Figures and tables exported by the evaluation pipeline (5 PPO seeds, restore_cost sweep, RQ2 generalization).",
      tablesHeading: "Summary Tables (CSV)",
      operational: "Operational",
      impacted: "Impacted",
      none: "None",
      waiting: "Waiting",
      manualHint: "Manual mode active: click an action below to advance 1 step.",
      autoHint: "Manual override (executes 1 step on this host):",
      realStateTitle: "Simulator Ground Truth",
      blueObsTitle: "Partial Blue Observation",
      actionsTitle: "Host Actions",
    },
  };

  const state = {
    lang: "fr",
    options: null,
    snapshot: null,
    results: null,
    activeTableId: null,
    selectedHost: "opserv",
    playing: false,
    busy: false,
    timerId: null,
  };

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
    const box = document.getElementById("configErrorBox");
    if (!msg) {
      box.classList.add("hidden");
      box.textContent = "";
      return;
    }
    box.textContent = msg;
    box.classList.remove("hidden");
  }

  function stopPlayback() {
    state.playing = false;
    if (state.timerId !== null) {
      clearTimeout(state.timerId);
      state.timerId = null;
    }
  }

  function applyTranslations() {
    document.documentElement.lang = state.lang;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (key && I18N[state.lang][key]) {
        el.textContent = I18N[state.lang][key];
      }
    });
    document.getElementById("langToggle").textContent = state.lang === "fr" ? "EN" : "FR";
    if (state.snapshot) {
      renderSnapshot(state.snapshot);
    }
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
          `<button type="button" class="preset-chip" data-cost="${val}">${val.toFixed(2)}</button>`
      )
      .join("");

    presetsEl.querySelectorAll(".preset-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.getElementById("restoreCostInput").value = btn.getAttribute("data-cost");
        syncPresetHighlight();
      });
    });

    syncFormWithConfig(opts.active_config);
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
    document.querySelectorAll("#costPresets .preset-chip").forEach((chip) => {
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
          ? `Entraîné avec restore_cost = ${Number(recCost).toFixed(2)}`
          : `Trained at restore_cost = ${Number(recCost).toFixed(2)}`;
    } else {
      hintEl.textContent = "";
    }
  }

  function updateStatusAndControls(snap) {
    const pill = document.getElementById("statusPill");
    const playBtn = document.getElementById("playPauseBtn");
    const playLabel = document.getElementById("playPauseLabel");
    const stepBtn = document.getElementById("stepBtn");
    const finishBtn = document.getElementById("finishBtn");

    const isManual = snap.config.blue_agent === "manual";
    const done = Boolean(snap.terminated);

    pill.className = "status-pill";
    if (snap.kpis.opserver_impacted) {
      pill.classList.add("status-alert");
      pill.textContent = t("statusAlert");
    } else if (done) {
      pill.classList.add("status-done");
      pill.textContent = t("statusDone");
    } else if (state.playing) {
      pill.classList.add("status-running");
      pill.textContent = t("statusRunning");
    } else if (snap.step > 0) {
      pill.classList.add("status-paused");
      pill.textContent = t("statusPaused");
    } else {
      pill.classList.add("status-ready");
      pill.textContent = t("statusReady");
    }

    playLabel.textContent = state.playing ? t("btnPause") : t("btnPlay");
    playBtn.disabled = done || isManual;
    stepBtn.disabled = done || isManual;
    finishBtn.disabled = done || isManual;
  }

  function renderActiveSummary(cfg) {
    const dl = document.getElementById("activeConfigSummary");
    const ckptShort = cfg.checkpoint_path ? cfg.checkpoint_path.split("/").pop() : "-";
    const rows = [
      ["Blue", cfg.blue_agent],
      ["Checkpoint", ckptShort],
      ["Red", cfg.red_agent],
      ["restore_cost", Number(cfg.restore_cost).toFixed(2)],
      ["Seed / Horizon", `${cfg.seed} / ${cfg.episode_length}`],
      ["remove_bugs", cfg.remove_bugs ? "True" : "False"],
    ];
    dl.innerHTML = rows
      .map(([k, v]) => `<dt>${escapeHtml(k)}</dt><dd>${escapeHtml(v)}</dd>`)
      .join("");
  }

  function renderKpis(snap) {
    const k = snap.kpis;
    document.getElementById("stepCounterText").textContent = `${snap.step} / ${snap.episode_length}`;
    const pct = snap.episode_length > 0 ? (100 * snap.step) / snap.episode_length : 0;
    document.getElementById("stepProgressBar").style.width = `${Math.min(100, pct)}%`;

    document.getElementById("kpiCumReward").textContent = k.cumulative_reward.toFixed(2);
    const lastPrefix = state.lang === "fr" ? "Dernier pas" : "Last step";
    document.getElementById("kpiLastReward").textContent = `${lastPrefix} : ${k.last_step_reward.toFixed(2)}`;

    document.getElementById("kpiAvailability").textContent = `${k.availability_pct.toFixed(1)}%`;
    const opEl = document.getElementById("kpiOpServerState");
    opEl.textContent = k.opserver_impacted ? t("impacted") : t("operational");
    opEl.className = k.opserver_impacted ? "kpi-sub pill-alert" : "kpi-sub pill-ok";

    document.getElementById("kpiCompromised").textContent = `${k.compromised_hosts} / ${snap.max_compromisable_hosts}`;
    const avgLabel = state.lang === "fr" ? "Moyenne" : "Mean";
    document.getElementById("kpiCompromisedSub").textContent = `${avgLabel} : ${k.mean_compromised_hosts.toFixed(
      2
    )} | Max : ${k.max_compromised_hosts}`;

    document.getElementById("kpiRestores").textContent = String(k.restore_count);
    const unitLabel = state.lang === "fr" ? "Coût unitaire" : "Unit cost";
    document.getElementById("kpiRestoreCostSub").textContent = `${unitLabel} : ${Number(
      snap.config.restore_cost
    ).toFixed(2)}`;

    document.getElementById("kpiFirstComp").textContent =
      k.first_compromise_step !== null && k.first_compromise_step !== undefined
        ? `t = ${k.first_compromise_step}`
        : t("none");

    const ev = snap.latest_event;
    document.getElementById("kpiLastActions").textContent = ev
      ? `R: ${ev.red_action} | B: ${ev.blue_action}`
      : t("waiting");
  }

  function renderTopology(snap) {
    const svg = document.getElementById("topologySvg");
    const badgesEl = document.getElementById("lastStepBadges");
    const ev = snap.latest_event;

    if (ev) {
      badgesEl.innerHTML = `
        <span class="step-badge step-badge-red">Red: ${escapeHtml(ev.red_action)} (${ev.red_success ? "OK" : "FAIL"})</span>
        <span class="step-badge step-badge-blue">Blue: ${escapeHtml(ev.blue_action)} (${ev.blue_success ? "OK" : "FAIL"})</span>
      `;
    } else {
      badgesEl.innerHTML = "";
    }

    const hostsByName = {};
    snap.hosts.forEach((h) => {
      hostsByName[h.name] = h;
    });

    const parts = [];
    // Subnet background zones
    const zones = [
      { x: 14, y: 18, w: 242, h: 354, title: "USER SUBNET (user0..4)", fill: "#f8fafc" },
      { x: 280, y: 18, w: 262, h: 354, title: "ENTERPRISE SUBNET (def, ent0..2)", fill: "#f8fafc" },
      { x: 566, y: 18, w: 240, h: 354, title: "OPERATIONAL SUBNET (ophost0..2, opserv)", fill: "#f8fafc" },
    ];
    zones.forEach((z) => {
      parts.push(
        `<rect x="${z.x}" y="${z.y}" width="${z.w}" height="${z.h}" rx="10" fill="${z.fill}" stroke="#cbd5e1" stroke-width="1.2"/>`
      );
      parts.push(
        `<text x="${z.x + 12}" y="${z.y + 20}" font-size="10.5" font-weight="700" fill="#475569">${z.title}</text>`
      );
    });

    // Intra-subnet backbone edges
    INTRA_LINKS.forEach(([a, b]) => {
      const p1 = HOST_COORDS[a];
      const p2 = HOST_COORDS[b];
      parts.push(
        `<line x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}" stroke="#cbd5e1" stroke-width="1.4" stroke-dasharray="4 4"/>`
      );
    });

    // Inter-subnet uplinks from CONNECTED_HOSTS
    snap.links.forEach((lnk) => {
      const p1 = HOST_COORDS[lnk.source];
      const p2 = HOST_COORDS[lnk.target];
      const srcHost = hostsByName[lnk.source];
      const dstHost = hostsByName[lnk.target];
      const hot =
        srcHost && dstHost && (srcHost.targeted_by_red || dstHost.targeted_by_red || dstHost.priv_access);
      parts.push(
        `<line x1="${p1.x}" y1="${p1.y}" x2="${p2.x}" y2="${p2.y}" stroke="${
          hot ? "#f87171" : "#94a3b8"
        }" stroke-width="${hot ? "2.4" : "1.8"}"/>`
      );
    });

    // Host nodes
    snap.hosts.forEach((h) => {
      const pos = HOST_COORDS[h.name];
      if (!pos) return;
      const palette = STATUS_COLORS[h.status] || STATUS_COLORS.clean;
      const w = 96;
      const hBox = 52;
      const x = pos.x - w / 2;
      const y = pos.y - hBox / 2;
      const isSelected = state.selectedHost === h.name;

      let outerRing = "";
      if (h.targeted_by_red) {
        outerRing += `<rect x="${x - 5}" y="${y - 5}" width="${w + 10}" height="${hBox + 10}" rx="10" fill="none" stroke="#dc2626" stroke-width="2.2"/>`;
      }
      if (h.targeted_by_blue) {
        outerRing += `<rect x="${x - 8}" y="${y - 8}" width="${w + 16}" height="${hBox + 16}" rx="12" fill="none" stroke="#1d4ed8" stroke-width="2" stroke-dasharray="4 3"/>`;
      }
      if (isSelected) {
        outerRing += `<rect x="${x - 2.5}" y="${y - 2.5}" width="${w + 5}" height="${hBox + 5}" rx="8.5" fill="none" stroke="#0f172a" stroke-width="2"/>`;
      }

      const tagText =
        h.is_opserver && (h.status === "clean" || h.status === "known")
          ? "CRIT (CLEAN)"
          : h.is_foothold
          ? "FOOTHOLD"
          : h.status.toUpperCase();
      const decoyBadge =
        h.active_decoys > 0
          ? `<rect x="${x + w - 30}" y="${y + 5}" width="25" height="15" rx="4" fill="#1d4ed8"/>
             <text x="${x + w - 17.5}" y="${y + 15.5}" text-anchor="middle" font-size="9.5" font-weight="700" fill="#ffffff">D:${h.active_decoys}</text>`
          : "";

      parts.push(`
        <g class="host-node" data-host="${escapeHtml(h.name)}" style="cursor:pointer;">
          ${outerRing}
          <rect x="${x}" y="${y}" width="${w}" height="${hBox}" rx="7" fill="${palette.fill}" stroke="${palette.stroke}" stroke-width="1.8"/>
          <circle cx="${x + 12}" cy="${y + 15}" r="4.5" fill="${palette.badge}"/>
          <text x="${x + 21}" y="${y + 18}" font-size="12" font-weight="700" fill="#0f172a">${escapeHtml(h.name)}</text>
          ${decoyBadge}
          <text x="${x + 10}" y="${y + 39}" font-size="10" font-weight="700" fill="${palette.badge}">${tagText}</text>
        </g>
      `);
    });

    svg.innerHTML = parts.join("");
    svg.querySelectorAll(".host-node").forEach((node) => {
      node.addEventListener("click", () => {
        state.selectedHost = node.getAttribute("data-host");
        renderTopology(state.snapshot);
        renderInspector(state.snapshot);
      });
    });
  }

  function renderInspector(snap) {
    const host = snap.hosts.find((h) => h.name === state.selectedHost) || snap.hosts[0];
    if (!host) return;
    state.selectedHost = host.name;

    document.getElementById("inspectorTitle").textContent = `${t("inspTitle")} : ${host.name}`;
    const body = document.getElementById("inspectorBody");

    const hostActions = snap.manual_actions.filter(
      (a) => a.target === host.name || a.category === "sleep"
    );
    const isManual = snap.config.blue_agent === "manual";
    const actionHint = isManual ? t("manualHint") : t("autoHint");

    const knownText =
      host.known_or_scanned > 0
        ? "Scanned (1)"
        : host.known_or_scanned === 0
        ? "Known (0)"
        : "Unknown (-1)";

    const actionButtonsHtml = hostActions
      .map(
        (act) => `
          <button
            type="button"
            class="btn btn-secondary btn-sm manual-action-btn"
            data-action-id="${act.id}"
            ${!act.enabled || snap.terminated ? "disabled" : ""}
          >${escapeHtml(act.label)}</button>
        `
      )
      .join("");

    body.innerHTML = `
      <div>
        <div class="insp-section-title">${escapeHtml(t("realStateTitle"))}</div>
        <div class="insp-meta-grid">
          <div class="insp-box">
            <div class="insp-box-label">Subnet / Status</div>
            <div class="insp-box-value">${escapeHtml(host.subnet)} / ${escapeHtml(host.status)}</div>
          </div>
          <div class="insp-box">
            <div class="insp-box-label">Scan / Access</div>
            <div class="insp-box-value">${escapeHtml(knownText)}</div>
          </div>
          <div class="insp-box">
            <div class="insp-box-label">User / Priv / Impact</div>
            <div class="insp-box-value">${host.user_access ? 1 : 0} / ${host.priv_access ? 1 : 0} / ${
      host.impacted ? 1 : 0
    }</div>
          </div>
          <div class="insp-box">
            <div class="insp-box-label">Decoys (Actifs / Dispo)</div>
            <div class="insp-box-value">${host.active_decoys} / ${host.remaining_decoys}</div>
          </div>
        </div>
      </div>

      <div>
        <div class="insp-section-title">${escapeHtml(t("blueObsTitle"))}</div>
        <div class="insp-meta-grid">
          <div class="insp-box">
            <div class="insp-box-label">Activity [Scan, Exploit]</div>
            <div class="insp-box-value">[${host.blue_obs.activity.join(", ")}]</div>
          </div>
          <div class="insp-box">
            <div class="insp-box-label">Safety &amp; Scan Mem</div>
            <div class="insp-box-value">[${host.blue_obs.safety.join(", ")}] | ${
      host.blue_obs.scan_memory
    }</div>
          </div>
        </div>
      </div>

      <div>
        <div class="insp-section-title">${escapeHtml(t("actionsTitle"))}</div>
        <div class="field-hint" style="margin-bottom:8px;">${escapeHtml(actionHint)}</div>
        <div class="manual-grid">${actionButtonsHtml}</div>
      </div>
    `;

    body.querySelectorAll(".manual-action-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const actionId = Number(btn.getAttribute("data-action-id"));
        await executeManualStep(actionId);
      });
    });
  }

  function renderRewardChart(history) {
    const svg = document.getElementById("rewardChartSvg");
    const w = 420;
    const h = 190;
    const pad = { l: 46, r: 14, t: 16, b: 26 };
    const iw = w - pad.l - pad.r;
    const ih = h - pad.t - pad.b;

    const vals = history.map((d) => d.cumulative_reward);
    let minV = Math.min(0, ...vals);
    let maxV = Math.max(0, ...vals);
    if (Math.abs(maxV - minV) < 1e-6) {
      minV -= 10;
      maxV += 1;
    }

    const maxStep = Math.max(1, history[history.length - 1].step);
    const sx = (s) => pad.l + (s / maxStep) * iw;
    const sy = (v) => pad.t + ((maxV - v) / (maxV - minV)) * ih;

    const pts = history.map((d) => `${sx(d.step).toFixed(1)},${sy(d.cumulative_reward).toFixed(1)}`).join(" ");
    const zeroY = sy(0).toFixed(1);
    const lastPt = history[history.length - 1];

    svg.innerHTML = `
      <rect x="${pad.l}" y="${pad.t}" width="${iw}" height="${ih}" fill="#f8fafc" stroke="#e2e8f0"/>
      <line x1="${pad.l}" y1="${zeroY}" x2="${w - pad.r}" y2="${zeroY}" stroke="#cbd5e1" stroke-dasharray="3 3"/>
      <polyline fill="none" stroke="#1d4ed8" stroke-width="2.2" points="${pts}"/>
      <circle cx="${sx(lastPt.step).toFixed(1)}" cy="${sy(lastPt.cumulative_reward).toFixed(1)}" r="3.8" fill="#1d4ed8"/>
      <text x="${pad.l - 6}" y="${pad.t + 10}" text-anchor="end" font-size="10" fill="#64748b">${maxV.toFixed(0)}</text>
      <text x="${pad.l - 6}" y="${h - pad.b}" text-anchor="end" font-size="10" fill="#64748b">${minV.toFixed(0)}</text>
      <text x="${pad.l}" y="${h - 8}" font-size="10" fill="#64748b">t=0</text>
      <text x="${w - pad.r}" y="${h - 8}" text-anchor="end" font-size="10" fill="#64748b">t=${maxStep}</text>
    `;
  }

  function renderSecurityChart(history, maxComp) {
    const svg = document.getElementById("securityChartSvg");
    const w = 420;
    const h = 190;
    const pad = { l: 34, r: 14, t: 16, b: 26 };
    const iw = w - pad.l - pad.r;
    const ih = h - pad.t - pad.b;

    const maxStep = Math.max(1, history[history.length - 1].step);
    const sx = (s) => pad.l + (s / maxStep) * iw;
    const sy = (c) => pad.t + (1 - c / Math.max(1, maxComp)) * ih;

    const impactStrips = history
      .filter((d) => d.opserver_impacted)
      .map((d) => {
        const x0 = sx(Math.max(0, d.step - 0.5));
        const bw = Math.max(2.5, iw / maxStep);
        return `<rect x="${x0.toFixed(1)}" y="${pad.t}" width="${bw.toFixed(1)}" height="${ih}" fill="#fecaca" opacity="0.65"/>`;
      })
      .join("");

    const pts = history
      .map((d) => `${sx(d.step).toFixed(1)},${sy(d.compromised_hosts).toFixed(1)}`)
      .join(" ");
    const lastPt = history[history.length - 1];

    svg.innerHTML = `
      <rect x="${pad.l}" y="${pad.t}" width="${iw}" height="${ih}" fill="#f8fafc" stroke="#e2e8f0"/>
      ${impactStrips}
      <polyline fill="none" stroke="#c2410c" stroke-width="2.2" points="${pts}"/>
      <circle cx="${sx(lastPt.step).toFixed(1)}" cy="${sy(lastPt.compromised_hosts).toFixed(1)}" r="3.8" fill="#c2410c"/>
      <text x="${pad.l - 6}" y="${pad.t + 10}" text-anchor="end" font-size="10" fill="#64748b">${maxComp}</text>
      <text x="${pad.l - 6}" y="${h - pad.b}" text-anchor="end" font-size="10" fill="#64748b">0</text>
      <text x="${pad.l}" y="${h - 8}" font-size="10" fill="#64748b">t=0</text>
      <text x="${w - pad.r}" y="${h - 8}" text-anchor="end" font-size="10" fill="#64748b">t=${maxStep}</text>
    `;
  }

  function renderActionDistribution(snap) {
    const wrap = document.getElementById("actionDistBars");
    const order = ["restore", "decoy", "remove", "analyse", "sleep"];
    wrap.innerHTML = order
      .map((cat) => {
        const pct = (snap.action_distribution[cat] || 0) * 100;
        const cnt = snap.action_counts[cat] || 0;
        const color = ACTION_COLORS[cat] || "#475569";
        return `
          <div class="action-bar-row">
            <div class="action-bar-head">
              <span>${escapeHtml(cat)}</span>
              <span>${pct.toFixed(1)}% (${cnt})</span>
            </div>
            <div class="action-bar-track">
              <div class="action-bar-fill" style="width:${pct.toFixed(1)}%; background:${color};"></div>
            </div>
          </div>
        `;
      })
      .join("");
  }

  function renderEventLog(snap) {
    const tbody = document.getElementById("eventLogBody");
    const countEl = document.getElementById("logCountText");
    countEl.textContent = `${snap.step} / ${snap.episode_length}`;

    tbody.innerHTML = snap.events
      .map((ev) => {
        const redCls = ev.red_success ? "pill-alert" : "pill-fail";
        const blueCls = ev.blue_success ? "pill-ok" : "pill-fail";
        const opText = ev.opserver_impacted ? t("impacted") : "OK";
        const opCls = ev.opserver_impacted ? "pill-alert" : "pill-ok";
        return `
          <tr>
            <td><strong>${ev.step}</strong></td>
            <td class="${redCls}">${escapeHtml(ev.red_action)} (${ev.red_success ? "OK" : "FAIL"})</td>
            <td class="${blueCls}">${escapeHtml(ev.blue_action)} (${ev.blue_success ? "OK" : "FAIL"})</td>
            <td>${ev.step_reward.toFixed(2)}</td>
            <td>${ev.cumulative_reward.toFixed(2)}</td>
            <td>${ev.compromised_hosts}</td>
            <td class="${opCls}">${opText}</td>
          </tr>
        `;
      })
      .join("");
  }

  function renderSnapshot(snap) {
    state.snapshot = snap;
    updateStatusAndControls(snap);
    renderActiveSummary(snap.config);
    renderKpis(snap);
    renderTopology(snap);
    renderInspector(snap);
    renderRewardChart(snap.history);
    renderSecurityChart(snap.history, snap.max_compromisable_hosts);
    renderActionDistribution(snap);
    renderEventLog(snap);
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
        updateStatusAndControls(snap);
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

  function renderBenchmarkResults() {
    const res = state.results;
    if (!res) return;

    const figGrid = document.getElementById("figuresGrid");
    if (res.figures.length === 0) {
      figGrid.innerHTML = `<div class="panel" style="padding:16px;">Aucune figure PNG trouvée dans results/figures/.</div>`;
    } else {
      figGrid.innerHTML = res.figures
        .map(
          (fig) => `
            <article class="figure-card">
              <div class="figure-card-head">
                <h3>${escapeHtml(fig.title)}</h3>
                <p class="panel-caption">${escapeHtml(fig.caption)}</p>
              </div>
              <img src="${escapeHtml(fig.url)}" alt="${escapeHtml(fig.title)}" loading="lazy">
            </article>
          `
        )
        .join("");
    }

    const selectorRow = document.getElementById("tableSelectorRow");
    const tableWrap = document.getElementById("benchmarkTableWrap");
    if (res.tables.length === 0) {
      selectorRow.innerHTML = "";
      tableWrap.innerHTML = `<div style="padding:16px;">Aucun tableau CSV trouvé dans results/tables/.</div>`;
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
            class="preset-chip${tb.id === state.activeTableId ? " active" : ""}"
            data-table-id="${escapeHtml(tb.id)}"
          >${escapeHtml(tb.title)}</button>
        `
      )
      .join("");

    selectorRow.querySelectorAll(".preset-chip").forEach((btn) => {
      btn.addEventListener("click", () => {
        state.activeTableId = btn.getAttribute("data-table-id");
        renderBenchmarkResults();
      });
    });

    const activeTable = res.tables.find((tb) => tb.id === state.activeTableId);
    if (!activeTable) return;

    const thead = activeTable.columns.map((c) => `<th>${escapeHtml(c)}</th>`).join("");
    const tbody = activeTable.rows
      .map(
        (row) =>
          `<tr>${activeTable.columns
            .map((col) => `<td>${escapeHtml(row[col] !== undefined ? row[col] : "")}</td>`)
            .join("")}</tr>`
      )
      .join("");

    tableWrap.innerHTML = `<table class="data-table"><thead><tr>${thead}</tr></thead><tbody>${tbody}</tbody></table>`;
  }

  function wireEvents() {
    document.querySelectorAll(".nav-tab").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const target = btn.getAttribute("data-tab");
        document.querySelectorAll(".nav-tab").forEach((b) => b.classList.toggle("active", b === btn));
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
      });
    });

    document.getElementById("langToggle").addEventListener("click", () => {
      state.lang = state.lang === "fr" ? "en" : "fr";
      applyTranslations();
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
        renderSnapshot(snap);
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
        updateStatusAndControls(state.snapshot);
      } else {
        showError("");
        state.playing = true;
        updateStatusAndControls(state.snapshot);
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
    wireEvents();
    try {
      const [options, snapshot] = await Promise.all([apiGet("/api/options"), apiGet("/api/state")]);
      state.options = options;
      renderOptions();
      renderSnapshot(snapshot);
      applyTranslations();
    } catch (err) {
      showError(`Erreur d'initialisation : ${err.message}`);
    }
  }

  document.addEventListener("DOMContentLoaded", init);
})();
