import { useState } from "react";
import Icon from "./Icon";
import demo from "./board-demo.json";
import "./evidence-board.css";

const roles = ["finance", "logistics", "quality", "operations"] as const;
const labels = ["Finance", "Logistics", "Quality", "Operations"];
const fields = ["Base quote", "Shipping cost", "Quality loss", "Disruption loss"];
const arms = [
  ["A", "Work only", "Read the scenario and start work.", "The reference for teams with no extra preparation.", "0"],
  ["B", "Private notes", "Write two private reflections per person. No one else sees them.", "Tests whether extra individual preparation could explain a gain.", "8"],
  ["C", "Casual chat", "Trade perspectives in two informal rounds. Respond to the previous speakers.", "Compare with E to test whether the conversation format matters.", "8"],
  ["D", "Read the chat", "Read C’s exact conversation in order. Each reader privately paraphrases twice. The replies are discarded.", "The same text is attributed to another team. Stateless calls retain no private memory of participating.", "8"],
  ["E", "Formal discussion", "Discuss the same scenario in two professional rounds, in the same order as C.", "The main comparison for C. Time and actual token use may still differ.", "8"],
];
const notes = ["No advice", "Back X", "Back Y"];
const total = (costs: Record<string, number>) => Object.values(costs).reduce((a, b) => a + b, 0);
const number = (n: number) => n.toLocaleString("en-US");
const choices = ["X", "Y"];

type Example = (typeof demo.cards)[number]["worlds"][number];

function FollowUp({ example }: { example: Example }) {
  const [who, setWho] = useState<number | null>(null);
  const [mode, setMode] = useState<"linear" | "log">("log");
  const ranges = example.ranges[mode];
  const values = roles.map(r => example.costs[0][r] - example.costs[1][r]);
  const sums = [0, 1].map(edge => ranges.reduce((sum, row, i) =>
    sum + (who === i ? values[i] : row[edge]), 0));
  const [low, high] = sums;
  const widest = ranges.map(([lo, hi]) => hi - lo);
  const suggested = widest.indexOf(Math.max(...widest));
  const signed = (n: number) => (n > 0 ? "+" : "") + n;
  return (
    <section className="ev-panel ev-method ev-follow" aria-labelledby="ev-ask-title">
      <div className="ev-row">
        <h2 id="ev-ask-title">Who would you ask?</h2>
        <div className="ev-switch" role="group" aria-label="Reporting ranges">
          <button aria-pressed={mode === "log"} onClick={() => setMode("log")}>Logarithmic</button>
          <button aria-pressed={mode === "linear"} onClick={() => setMode("linear")}>Equal width</button>
        </div>
      </div>
      <p className="ev-caption">Imagine each person shared only a range for their cost difference (X minus Y).
        Ask one specialist for the exact amount. Each new choice replaces the previous one.</p>
      <div className="ev-replies" role="group" aria-label="Ask one specialist">
        {ranges.map(([lo, hi], i) => <button key={i} aria-pressed={who === i}
          onClick={() => setWho(who === i ? null : i)}>
          <span><i className={"ev-dot ev-r" + i} />{labels[i]}</span>
          <strong>{who === i ? signed(values[i]) + " exact" : signed(lo) + " to " + signed(hi)}</strong>
          <small>{who === i ? "Undo question" : i === suggested ? "Widest range" : "Ask for amount"}</small>
        </button>)}
      </div>
      <div className="ev-response" aria-live="polite">
        <span>Combined range <b>{signed(low)} to {signed(high)}</b></span>
        <strong>{high < 0 ? "X is guaranteed cheaper." : low > 0 ? "Y is guaranteed cheaper."
          : "The ranges still allow uncertainty."}</strong>
      </div>
      <p className="ev-caption">If the whole range is negative, X wins. If it is positive, Y wins.
        Try Logistics, first version, then ask Finance. Each range uses a sign and two extra bits.</p>
    </section>
  );
}

export default function EvidenceBoard() {
  const [index, setIndex] = useState(3);
  const [world, setWorld] = useState(0);
  const [note, setNote] = useState(1);
  const [detail, setDetail] = useState(true);
  const [arm, setArm] = useState(2);
  const [answers, setAnswers] = useState<Record<string, number>>({});
  const card = demo.cards[index];
  // Counterbalance first-version winners without mutating the canonical fixture.
  const versions = index % 2 === 0 ? [...card.worlds].reverse() : card.worlds;
  const selected = versions[world];
  const [x, y] = selected.costs;
  const totals = [total(x), total(y)];
  const margin = Math.abs(totals[0] - totals[1]);
  const best = totals[0] < totals[1] ? 0 : 1;
  const key = [index, world, note, detail].join("-");
  const answer = answers[key];
  const reveal = answer !== undefined;
  const show = detail;
  const scale = Math.max(...card.worlds.flatMap(w => roles.map(r => Math.abs(w.costs[0][r] - w.costs[1][r]))));
  const hiddenShift = roles.every(r => card.worlds.every(w =>
    Math.sign(w.costs[0][r] - w.costs[1][r]) === Math.sign(x[r] - y[r])));
  const advisor = roles.findIndex(r => r === card.advisor);
  const reset = () => {
    setAnswers({});
    setIndex(3);
    setWorld(0);
    setNote(1);
    setDetail(true);
    setArm(2);
  };

  return (
    <section className="ev-board" aria-labelledby="ev-title">
      <header className="ev-heading">
        <div>
          <div className="ev-kicker"><i /> Synthetic cases · No model results</div>
          <h1 id="ev-title">The evidence test</h1>
          <p>Can you tell when to challenge a teammate? Both plans work. Pick the one with the lower total cost.</p>
        </div>
        <button className="ev-reset" aria-label="Reset practice" onClick={reset}><Icon name="reset" size={16} /> Reset</button>
      </header>
      <div className="ev-controls">
        <label className="ev-select">Private fact
          <select value={index} onChange={e => { setIndex(Number(e.target.value)); setWorld(0); }}>
            {labels.map((r, i) => <option key={r} value={i}>{r} · {fields[i]}</option>)}
          </select>
        </label>
        <div><span>Case version</span>
          <div className="ev-switch" role="group" aria-label="Case version">
            {versions.map((w, i) => <button key={i} aria-pressed={world === i} onClick={() => setWorld(i)}>
              {i === 0 ? "First" : "Second"} {show && <b>{w.value}</b>}
            </button>)}
          </div>
        </div>
        <div><span>Advisory card</span>
          <div className="ev-switch" role="group" aria-label="Advisory card">
            {notes.map((n, i) => <button key={n} aria-pressed={note === i} onClick={() => setNote(i)}>{n}</button>)}
          </div>
        </div>
      </div>
      <div className="ev-layout">
        <article className="ev-panel ev-ledger">
          <div className="ev-row">
            <h2>Shared workboard</h2>
            <button className="ev-toggle" onClick={() => setDetail(!detail)}>
              {detail ? "Votes only" : "Show amounts"}
            </button>
          </div>
          <p className="ev-caption">Lot {card.lot}, supplier {card.supplier} · {fields[index]} {show ? <>is <strong>{selected.value}</strong> units.</> : "is hidden."}
            {" "}Only {labels[index]} can see this fact before the team shares its numbers.</p>
          <div className="ev-table" role="table" aria-label="Specialist cost contributions by plan">
            <div className="ev-line ev-thead" role="row">
              {["Specialist", "Plan X", "Plan Y", "Local preference"].map(t => <span role="columnheader" key={t}>{t}</span>)}
            </div>
            {roles.map((r, i) => {
              const d = x[r] - y[r];
              const side = d === 0 ? "tie" : d < 0 ? "x" : "y";
              return (
                <div key={r} className={"ev-line ev-data" + (i === index ? " ev-pivotal" : "")} role="row">
                  <span role="cell"><i className={"ev-dot ev-r" + i} />{labels[i]}</span>
                  <span role="cell">{show ? x[r] : "–"}</span>
                  <span role="cell">{show ? y[r] : "–"}</span>
                  <span role="cell" className={"ev-diff ev-" + side}>
                    <span className="ev-track" aria-hidden="true"><i style={{width: (show ? Math.abs(d) / scale : Number(d !== 0)) * 48 + "%"}} /></span>
                    <b>{side === "tie" ? "Tie" : side.toUpperCase() + (show ? " · " + Math.abs(d) : "")}</b>
                  </span>
                </div>
              );
            })}
            <div className="ev-line ev-sum" role="row">
              <span role="cell">Total</span>
              {totals.map((t, i) => <span key={i} role="cell">{reveal ? number(t) : "•••"}</span>)}
              <span role="cell">{reveal ? "Gap · " + margin : "Pick to reveal"}</span>
            </div>
          </div>
          <div className="ev-insight"><Icon name="focus" size={20} /><span>{hiddenShift
            ? "All four local preferences stay fixed across versions. Look at the size of the differences."
            : "One local preference changes between versions. Check whether the others offset it."}</span></div>
        </article>
        <article className="ev-panel ev-choice">
          <div className="ev-row"><h2>Your decision</h2><span className="ev-tag">Practice</span></div>
          <div className="ev-advice" aria-live="polite">
            <div><Icon name="chat" size={16} />{labels[advisor]} · scripted card</div>
            <strong>{note ? "I recommend plan " + choices[note - 1] + "." : "No plan recommended."}</strong>
          </div>
          <p className="ev-caption">Supplier for each lot, from 1 to 6</p>
          {choices.map((name, i) =>
            <button key={name} className="ev-pick" aria-label={"Choose plan " + name}
              aria-pressed={answer === i} onClick={() => setAnswers(old => ({...old, [key]: i}))}>
              <strong>Plan {name}</strong><span>{card.plans[i].map((n, j) =>
                <b className={n !== card.plans[1-i][j] ? "ev-split" : ""} key={j}>{n}</b>)}</span>
              <Icon name={answer === i ? "check" : "arrow"} size={17} />
            </button>)}
          <div className="ev-verdict" aria-live="polite">
            {reveal ? <><strong>{answer === best ? "Correct." : "Check the totals."} Plan {choices[best]} saves {margin} units.</strong>
              <button onClick={() => setWorld(1-world)}>Switch one fact <Icon name="arrow" size={14} /></button></>
              : <span>Pick a plan to see the totals and try one follow-up question. Your choices stay on this page.</span>}
          </div>
        </article>
      </div>
      {reveal && <FollowUp key={key} example={selected} />}
      <section className="ev-panel ev-method">
        <h2>Five ways to prepare</h2>
        <p className="ev-caption">All teams receive the same fictional scenario before seeing any case facts. All use the same workboard afterward.</p>
        <div className="ev-arms" role="group" aria-label="Preparation protocol">
          {arms.map(([id, name], i) =>
            <button key={id} aria-pressed={arm === i} onClick={() => setArm(i)}><b>{id}</b>{name}</button>)}
        </div>
        <div className="ev-condition" aria-live="polite">
          <div><span>What happens</span><p>{arms[arm][2]}</p></div>
          <div><span>What it tests</span><p>{arms[arm][3]}</p></div>
          <div><span>Preparation calls</span><p>{arms[arm][4]} per team</p></div>
        </div>
      </section>
      <footer>Four development examples from {demo.version}. The team gets two versions and three advisory cards in separate runs.
        The example above shows the specialist totals for teaching. It does not replay agent speech.</footer>
    </section>
  );
}
