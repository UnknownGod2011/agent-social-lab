const root = document.getElementById("root");
root.innerHTML = `
  <header>Print studio · Saturday</header>
  <h1>Linocut workshop</h1>
  <p><strong id="seats"></strong> of 3 seats available</p>
  <form>
    <label for="name">Guest name</label>
    <input id="name" required maxlength="80">
    <button id="reserve">Reserve</button>
    <button id="cancel" type="button">Cancel</button>
  </form>
  <p role="status"></p>
  <section>
    <h2>Bookings</h2>
    <ul id="bookings" aria-label="Bookings"></ul>
  </section>`;
const input = document.getElementById("name");
const notice = root.querySelector("[role=status]");

function showNames(id, names) {
  document.getElementById(id).replaceChildren(...names.map(name => {
    const row = document.createElement("li");
    row.textContent = name;
    return row;
  }));
}

function render() {
  document.getElementById("seats").textContent = seatsLeft();
  showNames("bookings", [...guests.keys()].filter(name => guests.get(name) === "booked"));
  root.dispatchEvent(new Event("rendered"));
}

function submit(action, success, failure) {
  const name = input.value.trim();
  const ok = action(name);
  notice.textContent = ok ? `${success} ${name}.` : failure;
  if (ok) input.value = "";
  input.focus();
  render();
}

root.querySelector("form").onsubmit = event => {
  event.preventDefault();
  submit(reserve, "Booked", "Check availability and enter a new name.");
};
document.getElementById("cancel").onclick = () =>
  submit(cancel, "Cancelled the booking for", "Enter the name on the booking.");
render();
