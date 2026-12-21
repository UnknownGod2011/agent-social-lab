notice.id = "status";
for (const id of Object.keys(sessions)) {
  document.querySelector(`#${id} h2`).insertAdjacentHTML(
    "beforeend", '<small>Seats left <strong class="seats"></strong></small>'
  );
}

root.addEventListener("rendered", () => {
  delete notice.dataset.result;
  for (const from of Object.keys(sessions)) {
    const to = from === "am" ? "pm" : "am";
    const section = document.getElementById(from);
    section.querySelector(".seats").textContent = capacity - bookings[from].length;
    for (const row of section.querySelectorAll(".roster > li")) {
      const name = row.querySelector(".guest").textContent;
      const button = document.createElement("button");
      button.className = "move";
      button.textContent = `Move to ${to.toUpperCase()}`;
      button.setAttribute("aria-label", `Move ${name} to the ${sessions[to].toLowerCase()}`);
      button.onclick = () => {
        const error = move(from, to, name);
        render();
        notice.dataset.result = error ? "rejected" : "moved";
        notice.textContent = error ? `Rejected — ${error}` : `Moved ${name} to the ${sessions[to].toLowerCase()}.`;
        document.querySelector(`#${error ? from : to} .name`).focus();
      };
      row.append(button);
    }
  }
});
render();
