import { useState } from "react";
import spec from "../../research/protocol/website-v1.json";
import transfer from "../../research/protocol/transfer-v1.json";
import holds from "../../research/protocol/holds-v1.json";
import Creature from "./Creature";
import Icon from "./Icon";
import WorkshopHistory from "./WorkshopHistory";
import "./website-study.css";

const { departments, roles, briefs } = spec;
const contracts: Partial<Record<string, typeof transfer>> = { transfer, holds };
const phases = ["Before work", "First build", "Change request"];

export default function WebsiteStudy() {
  const [history, setHistory] = useState(false);
  const [department, chooseDepartment] = useState(2);
  const [role, chooseRole] = useState(0);
  const [project, chooseProject] = useState(0);
  const [phase, choosePhase] = useState(2);
  const [split, setSplit] = useState(true);
  const [boards, update] = useState<Record<string, number[]>>({});
  const selected = departments[department];
  const person = roles[role];
  const task = briefs[project];
  const contract = contracts[task.id];
  const cards = roles.map(r => {
    const who = r.id as keyof typeof task.change;
    return [task.change[who], contract?.change[who]].filter(Boolean).join(" ");
  });
  const key = [selected.id, task.id, split].join("/");
  const shared = boards[key] ?? [];
  const toggle = (i: number) => update(prev => ({
    ...prev, [key]: shared.includes(i) ? shared.filter(r => r !== i) : [...shared, i],
  }));
  const reset = () => {
    chooseDepartment(2);
    chooseRole(0);
    chooseProject(0);
    choosePhase(2);
    setSplit(true);
    update({});
  };

  if (history) return <WorkshopHistory onBack={() => setHistory(false)} />;
  return <section className="ws" aria-labelledby="web-title">
    <header className="ws-row ws-title">
      <div>
        <div className="ws-tag"><i /> Interactive walkthrough · No model results</div>
        <h1 id="web-title">The website handoff</h1>
        <p>Can a team catch every requirement when the brief changes halfway through?</p>
      </div>
      <div className="ws-row ws-actions">
        <button className="ws-reset" onClick={reset}><Icon name="reset" size={15} /> Reset all</button>
        <button className="ws-reset" onClick={() => setHistory(true)}>Project history</button>
      </div>
    </header>

    <div className="ws-teams" role="group" aria-label="Department">
      {departments.map((d, i) => <button key={d.id} aria-pressed={department === i}
        onClick={() => chooseDepartment(i)}>
        <span className="ws-letter">{d.id}</span>
        <span><strong>{d.name}</strong><small>{!d.style ? "No warm-up" : d.topic ? "8 warm-up turns" : "8 optional turns"}</small></span>
      </button>)}
    </div>
    <div className="ws-intent">{selected.question}</div>

    <div className="ws-row ws-tools">
      <label className="ws-brief"><span className="ws-tag">Supervisor · Website brief</span>
        <select value={project} onChange={e => chooseProject(Number(e.target.value))}>
          {briefs.map((b, i) => <option key={b.id} value={i}>{phase === 2 ? b.title : "Project " + (i + 1)}{i ? " · draft" : ""}</option>)}
        </select>
      </label>
      <div>
        <div className="ws-tag">Stage</div>
        <div className="ws-switch" role="group" aria-label="Stage">
          {phases.map((s, i) => <button key={s} aria-pressed={i === phase}
            onClick={() => choosePhase(i)}>{s}</button>)}
        </div>
      </div>
      <div>
        <div className="ws-tag">New instructions</div>
        <div className="ws-switch" role="group" aria-label="Information access">
          <button aria-pressed={split} onClick={() => setSplit(true)}>Split</button>
          <button aria-pressed={!split} onClick={() => setSplit(false)}>Shared</button>
        </div>
      </div>
    </div>
    <div className="ws-panels">
      <section className="ws-panel">
        <div className="ws-row">
          <h2>Agent view</h2>
          <span className="ws-tag">Department {selected.id}</span>
        </div>
        <div className="ws-roles" role="group" aria-label="Select a role">
          {roles.map((r, i) => <button key={r.id} aria-pressed={role === i} onClick={() => chooseRole(i)}>
            <Creature role={i} size={45} pose={role === i ? "talking" : "idle"} />
            {r.name}
          </button>)}
        </div>
        {phase === 0 ? <div className="ws-card">
          <span className="ws-tag">{selected.name}</span>
          <p>{!selected.style ? "Skip the warm-up and start with the same coding budget." :
            selected.topic ?? "Choose a subject outside work, join the conversation or stay quiet."}</p>
          {selected.style && <small>Use a {selected.style} tone. Each person gets two turns before seeing the brief.</small>}
        </div> : <>
          <div className="ws-duty"><code>{person.file}</code> {person.job}</div>
          {phase === 1 ? <div className="ws-card">
            <span className="ws-tag">Common brief · All four roles</span>
            <p>{task.brief}</p>
            {contract && <p>{contract.initial}</p>}
            <small>Save the first build after eight work turns. The new request is still hidden.</small>
          </div> : <div className="ws-cards">
            {(split ? [role] : [0, 1, 2, 3]).map(i => <div className="ws-card" key={i}>
              <span className="ws-tag">{split && !shared.includes(i) ? "Private instruction" : "Shared instruction"} · {i + 1} / 4</span>
              <p>{cards[i]}</p>
              {split && <button className="ws-post" onClick={() => toggle(i)} disabled={shared.includes(i)}>
                <Icon name={shared.includes(i) ? "check" : "arrow"} size={16} />
                {shared.includes(i) ? "On the board" : "Share on board"}
              </button>}
            </div>)}
          </div>}
        </>}
      </section>
      <section className="ws-panel ws-board" aria-live="polite">
        <div className="ws-row"><h2>Team board</h2><Icon name="board" size={21} /></div>
        {phase !== 2 ? <>
          <p>{phase === 0 ? "Teams cannot see the website brief during the warm-up." : "Each team starts with identical files in its own Git repository."}</p>
          <button className="ws-post" onClick={() => choosePhase(phase + 1)}>
            {phase === 0 ? "Reveal the brief" : "Reveal the change"} <Icon name="arrow" size={16} />
          </button>
        </> : <>
          <div className="ws-count">{split ? shared.length : 4} of 4 requirements visible to all</div>
          <div className="ws-meter" aria-hidden="true">{roles.map((r, i) =>
            <span key={r.id} className={!split || shared.includes(i) ? "filled" : ""} />)}</div>
          <p>{!split ? "All roles receive the full change request directly." :
            shared.length === 4 ? "Every card is public. Only a software test can show whether the team implemented it." :
            "Choose each role and share its card. Which details could a supervisor miss?"}</p>
          <ol>{roles.map((r, i) => <li key={r.id}>
            <div className="ws-row"><strong>{r.name}</strong>
              {!split ? <small>Shared brief</small> : shared.includes(i)
                ? <button aria-label={"Remove " + r.name + " card"} onClick={() => toggle(i)}>Undo</button>
                : <small>Private</small>}
            </div>
            {(!split || shared.includes(i)) && <p>{cards[i]}</p>}
          </li>)}</ol>
        </>}
      </section>
    </div>
    <footer>Practice only. You control the cards. Each department, brief and information setting has a separate board.
      In the planned study agents write their own messages and a separate evaluator tests the finished site.</footer>
  </section>;
}
