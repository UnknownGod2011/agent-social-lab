const root = document.getElementById("root");
const sessions = { am: "Morning", pm: "Afternoon" };
root.innerHTML = `
  <header>Studio classes</header>
  <h1>Saturday schedule</h1>
  <p>Two seats per session. Book a place by name.</p>
  <div role="status"></div>`;
const notice = root.querySelector("[role=status]");

for (const [id, title] of Object.entries(sessions)) {
  const section = document.createElement("section");
  section.id = id;
  section.setAttribute("aria-labelledby", id + "-title");
  section.innerHTML = `
    <h2 id="${id}-title">${title}</h2>
    <form>
      <label for="${id}-guest">Guest name</label>
      <input class="name" id="${id}-guest" required maxlength="80">
      <button class="book">Book</button>
    </form>
    <ul class="roster" aria-label="${title} bookings"></ul>`;
  const input = section.querySelector(".name");
  section.querySelector("form").onsubmit = event => {
    event.preventDefault();
    const name = input.value.trim();
    const ok = book(id, name);
    notice.textContent = ok ? `Booked ${name} for the ${title.toLowerCase()}.` : "Unable to book this name.";
    if (ok) input.value = "";
    input.focus();
    render();
  };
  root.append(section);
}

function render() {
  for (const id of Object.keys(sessions)) {
    const section = document.getElementById(id);
    const rows = bookings[id].map(name => {
      const row = document.createElement("li");
      row.innerHTML = '<span class="guest"></span><button class="cancel">Cancel</button>';
      row.querySelector(".guest").textContent = name;
      const button = row.querySelector(".cancel");
      button.setAttribute("aria-label", `Cancel ${name} in the ${sessions[id].toLowerCase()}`);
      button.onclick = () => {
        cancel(id, name);
        notice.textContent = `Cancelled ${name} in the ${sessions[id].toLowerCase()}.`;
        section.querySelector(".name").focus();
        render();
      };
      return row;
    });
    section.querySelector(".roster").replaceChildren(...rows);
  }
  root.dispatchEvent(new Event("rendered"));
}
render();
