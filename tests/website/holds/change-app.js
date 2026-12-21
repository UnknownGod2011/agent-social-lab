root.querySelector("form").insertAdjacentHTML("beforeend", `
  <button id="hold" type="button">Hold</button>
  <button id="confirm" type="button">Confirm</button>`);
root.insertAdjacentHTML("beforeend", `
  <section>
    <h2>Pending</h2>
    <p>Confirm within three simulated minutes.</p>
    <ul id="pending" aria-label="Pending guests"></ul>
  </section>
  <section>
    <p>Simulated minute <strong id="minute"></strong></p>
    <button id="advance">Advance one minute</button>
  </section>`);

document.getElementById("hold").onclick = () =>
  submit(hold, "Holding a seat for", "Check availability and enter a new name.");
document.getElementById("confirm").onclick = () =>
  submit(confirmSeat, "Confirmed", "No active hold for this guest.");
document.getElementById("advance").onclick = () => {
  advance();
  notice.textContent = `Advanced to minute ${minute}.`;
  render();
};

root.addEventListener("rendered", () => {
  document.getElementById("minute").textContent = minute;
  showNames("pending", [...guests.keys()].filter(name => Number.isInteger(guests.get(name))));
});
render();
