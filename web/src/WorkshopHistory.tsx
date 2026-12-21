import { useState } from "react";
import record from "../../research/validation/workshop-history.json";
import { departments, roles, briefs } from "../../research/protocol/website-v1.json";
import Icon from "./Icon";
import "./website-study.css";

const stages = [
  ["prepare", "Break"], ["build", "First build"], ["change", "Waitlist"],
];
const roleName = (id: string) => roles.find(r => r.id === id)?.name;
const checks = [
  ["First build", "3 / 3", "Reservation, cancellation and seat limits."],
  ["After the change", "8 / 8", "The original three, plus queuing, promotion, refresh, duplicate names and empty input."],
  ["Planted defects", "5 / 5", "Wrong promotion order, lost queue, duplicate names, lost booking and a missing empty state."],
];

export default function WorkshopHistory({ onBack }: { onBack: () => void }) {
  const [team, setTeam] = useState("B");
  const [mode, setMode] = useState("split");
  const [phase, setPhase] = useState("prepare");
  const slot = record.slots.find(s => s.mode === mode && s.team === team)!;
  const turns = record.conversations[slot.conversation];
  const messages = turns.map((row, i) => ({ ...row, turn: i + 1 })).filter(r => r.phase === phase);
  const selected = departments.find(d => d.id === team)!;

  return <section className="ws ws-log" aria-label="Workshop project history">
    <header className="ws-title ws-row">
      <div>
        <div className="ws-tag"><i /> Project history · 21 Dec 2026 · Scripted rehearsal</div>
        <h1>Workshop waitlist</h1>
        <p>Build a one-seat booking page. Add a waiting list without breaking existing bookings.</p>
      </div>
      <button className="ws-reset" onClick={onBack}>Back</button>
    </header>
    <div className="ws-card">
      <strong>{record.slots.length} saved builds · 0 model calls · No AI scores</strong>
      <p>The controller replayed authored files. Messages are exact script markers. No DeepSeek conversation has been recorded.</p>
    </div>
    <div className="ws-teams" aria-label="Recorded department" role="group">
      {departments.map(d => <button key={d.id} aria-pressed={d.id === team} onClick={() => setTeam(d.id)}>
        <span className="ws-letter">{d.id}</span>
        <span><strong>{d.name}</strong><small>2 saved builds</small></span>
      </button>)}
    </div>
    <div className="ws-row ws-options">
      <p>{selected.question}</p>
      <div className="ws-switch" role="group" aria-label="Recorded information access">
        {["split", "shared"].map(m => <button key={m} aria-pressed={m === mode}
          onClick={() => setMode(m)}>{m === "split" ? "Split" : "Shared"}</button>)}
      </div>
    </div>
    <div className="ws-panels">
      <section className="ws-panel ws-board">
        <div className="ws-row"><h2>Transcript</h2><span className="ws-tag">{slot.id} · {turns.length} turns</span></div>
        <div className="ws-switch" role="group" aria-label="Recorded stage">
          {stages.map(([id, name]) => <button key={id} aria-pressed={phase === id}
            onClick={() => setPhase(id)}>{name}</button>)}
        </div>
        <p>{phase === "prepare" ? !selected.style ? "This team started work immediately."
          : selected.topic ?? "No assigned topic. Each speaker could pass."
          : phase === "build" ? briefs[0].brief : mode === "split"
            ? "Each role received one part of the change." : "Everyone received the complete change."}</p>
        <ol aria-label="Public turns">
          {messages.map(m => <li key={m.turn}>
            <div className="ws-row">
              <strong>{m.turn} · {roleName(m.role)}{m.to && " → " + roleName(m.to)}</strong>
              {m.edited && <small>Edited {m.edited}</small>}
            </div>
            {m.text !== null ? <p dir="auto">{m.text}</p>
              : <small>{m.status === "pass" ? "Passed" : "Invalid reply"} · No message sent</small>}
          </li>)}
        </ol>
      </section>
      <aside className="ws-panel ws-board">
        <div className="ws-tag">Reference app only · 21 Dec 2026</div>
        <h2>Browser checks</h2>
        <p>These results belong to the authored reference app. Team performance remains unmeasured.</p>
        <ol>{checks.map(([name, count, detail]) => <li key={name}>
          <div className="ws-row"><strong>{name}</strong><b>{count}</b></div>
          <p>{detail}</p>
        </li>)}</ol>
        <a href="https://github.com/UnknownGod2011/agent-social-lab/actions/runs/50722849184/job/156518952036"
          target="_blank" rel="noreferrer">Inspect the test log ↗</a>
        <details>
          <summary>Build history · {slot.id}</summary>
          <p>{record.protocol} · Seed {record.seed}</p>
          {Object.entries(slot.commits).map(([label, id]) =>
            <p key={label}>{label} <code>{id}</code></p>)}
          <p>Record <code>{record.digest}</code></p>
        </details>
        <a className="ws-reset" download="workshop-rehearsal.json"
          href={"data:application/json;charset=utf-8," + encodeURIComponent(JSON.stringify(record))}>
          <Icon name="download" size={15} /> Export rehearsal</a>
      </aside>
    </div>
  </section>;
}
