const el = id => document.getElementById(id);
el("root").innerHTML = `
  <header>STUDIO 01 &nbsp; / &nbsp; WORKSHOP</header>
  <h1>Saturday ceramics</h1>
  <p>Seats left &nbsp; <b id="seats"></b></p>
  <form><label for="name">Your name</label><input id="name" required maxlength="80">
    <button id="reserve">Reserve</button></form>
  <div role="status" id="message"></div>
  <section><p>Confirmed &nbsp; <strong id="confirmed"></strong></p>
    <button id="cancel">Cancel reservation</button></section>
  <section><p>Waiting list</p><ol id="waiting"></ol><span id="empty">Nobody waiting</span></section>`;

function render() {
  el("seats").textContent = state.confirmed ? "0" : "1";
  el("confirmed").textContent = state.confirmed;
  el("waiting").replaceChildren(...state.waiting.map(name => {
    const item = document.createElement("li");
    item.textContent = name;
    return item;
  }));
  el("empty").hidden = state.waiting.length > 0;
  el("cancel").disabled = !state.confirmed;
}

document.querySelector("form").onsubmit = event => {
  event.preventDefault();
  const ok = reserve(el("name").value);
  el("message").textContent = ok ? "" : "Unable to reserve this name.";
  if (ok) el("name").value = "";
  render();
};
el("cancel").onclick = () => {
  cancelSeat();
  el("message").textContent = "";
  render();
};
render();
